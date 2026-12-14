"""Homepage screen and keyboard controller."""

from __future__ import annotations

import contextlib
import os
from collections.abc import Callable
from pathlib import Path

from rich.align import Align
from rich.cells import cell_len
from rich.console import Console, Group
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from turity.features.history import run_history
from turity.features.homepage.logic.directory_validation import (
    validate_directory_path,
)
from turity.features.homepage.logic.navigation_shortcut import (
    ACTION_EXIT_APPLICATION,
    ACTION_OPEN_HISTORY,
    ACTION_OPEN_SETTINGS,
    STATE_INPUT,
    STATE_READY,
    STATE_SCANNING,
    get_interrupt_action,
    get_shortcut_action,
)
from turity.features.homepage.logic.system_status import get_system_status
from turity.features.scanner import ScanResult, run_scanner
from turity.features.scanner.logic.models import (
    STATUS_CANCELLED,
    STATUS_DONE,
    STATUS_ERR,
)
from turity.features.settings import run_settings
from turity.shared.ui import components as c
from turity.shared.ui import keys, layout, theme


def _status_value(value: object) -> str:
    if value is None or value == "":
        return "N/A"
    return str(value)


def _status_pair(label: str, value: str) -> Text:
    item = Text()
    item.append(f"{label.upper()}: ", style="t.label")
    item.append(value, style="t.text")
    return item


def _homepage_body(
    system_status: dict[str, object],
    state: str,
    directory_path: str | None,
    notice: tuple[str, str, str] | None,
    card_width: int,
    compact: bool,
) -> Group:
    config_valid = system_status.get("is_config_valid")
    if config_valid is True:
        config_status = "Valid"
    elif config_valid is False:
        config_status = "Needs attention"
    else:
        config_status = "Not available"

    timeout = system_status.get("timeout_seconds")
    timeout_status = f"{timeout} seconds" if timeout is not None else "N/A"
    status_items = [
        ("User", _status_value(system_status.get("username"))),
        (
            "Languages",
            _status_value(system_status.get("active_language_count")),
        ),
        ("Max files", "All"),
        ("Timeout", timeout_status),
        ("Config", config_status),
    ]

    input_state = state == STATE_INPUT
    input_hint = "↵ Enter" if input_state else ""
    directory_heading = c.section_header(
        "DIRECTORY PATH TO SCAN",
        None if input_state else "VALIDATED",
    )
    directory_field = c.input_field(
        value=directory_path or "",
        hint=input_hint,
        placeholder="Type directory path",
        focused=input_state,
        max_width=max(8, card_width - 16 - cell_len(input_hint)),
    )

    if compact:
        status_grid = Table.grid(expand=True, padding=(0, 2))
        status_grid.add_column(ratio=1)
        status_grid.add_column(ratio=1)
        status_grid.add_row(
            _status_pair(*status_items[0]),
            _status_pair(*status_items[1]),
        )
        status_grid.add_row(
            _status_pair(*status_items[2]),
            _status_pair(*status_items[3]),
        )
        status_content = [status_grid, _status_pair(*status_items[4])]
    else:
        status_content = [c.kv_grid(status_items, columns=2)]

    card_items = [directory_heading, directory_field]
    if not compact:
        card_items.append(Text(""))
    card_items.extend([c.section_header("SYSTEM STATUS"), *status_content])
    if notice is not None:
        message, tone, notice_title = notice
        if not compact:
            card_items.append(Text(""))
        card_items.append(c.banner(message, tone=tone, title=notice_title))

    title = Group(
        Align.center(Text("T U R I T Y", style="t.title")),
        Align.center(
            Text(
                "Open-Source Code Vulnerability Checker",
                style="t.muted",
            )
        ),
    )
    card = c.card(*card_items, width=card_width)
    if compact:
        card.padding = (0, 2)
    return Group(title, Align.center(card))


def _homepage_header(
    console: Console,
    state: str,
    *,
    shortcuts_enabled: bool | None = None,
) -> Panel:
    side_width = max(12, min(18, (console.width - 22) // 2))
    if shortcuts_enabled is None:
        shortcuts_enabled = state == STATE_READY
    left = Align(
        layout.key_chip("H", "History", disabled=not shortcuts_enabled),
        align="left",
        width=side_width,
        pad=False,
    )
    right = Align(
        layout.key_chip(
            "?", "Settings", disabled=not shortcuts_enabled, key_first=False
        ),
        align="right",
        width=side_width,
        pad=False,
    )
    return layout.header(left=left, center=layout.brand(), right=right)


def _show_homepage(
    console: Console,
    system_status: dict[str, object],
    state: str,
    directory_path: str | None = None,
    notice: tuple[str, str, str] | None = None,
) -> None:
    card_width = max(1, min(70, console.width - 8, int(console.width * 0.62)))
    body = _homepage_body(
        system_status,
        state,
        directory_path,
        notice,
        card_width,
        compact=console.height <= 24,
    )
    if state == STATE_INPUT and directory_path:
        hints = [("Enter", "Start scanning"), ("Ctrl+C", "Exit")]
    else:
        hints = [
            ("Enter", "Start scanning"),
            ("H", "History"),
            ("?", "Settings"),
            ("Ctrl+C", "Exit"),
        ]

    frame = layout.screen(
        body,
        _homepage_header(
            console,
            state,
            shortcuts_enabled=not directory_path,
        ),
        layout.footer(hints),
        center_body=True,
    )
    layout.show(console, frame)


def _show_error_popup(
    active_console: Console,
    heading: str,
    message: str,
    detail: str | None = None,
    *,
    key_reader: Callable[[], str] | None = None,
) -> None:
    """Display a centered ``c.alert_modal`` pop-up and wait until dismissed."""
    width = active_console.width
    height = active_console.height
    compact_w = width < 70
    card_width = (
        max(1, min(70, width - 4))
        if compact_w
        else max(1, min(70, width - 6, max(54, int(width * 0.72))))
    )
    compact = (height <= 24) or compact_w
    alert = c.alert_modal(
        heading,
        c.middle_truncate(message, max(12, card_width - 10)),
        tone="error",
        detail=c.middle_truncate(f"Path: {detail}", max(12, card_width - 8))
        if detail
        else None,
        buttons=[c.button("Enter / Esc  Back to Homepage", primary=True, compact=compact)],
        width=card_width,
    )
    frame = layout.main_screen(
        Align.center(alert),
        detail or "",
        history_disabled=False,
        hints=[("Enter / Esc", "Back to Homepage"), ("Ctrl+C", "Back")],
        center_body=True,
        width=width,
        height=height,
        include_version=False,
    )
    layout.show(active_console, frame)
    while True:
        try:
            pressed = keys.read_key(key_reader)
        except KeyboardInterrupt:
            return
        if pressed in (keys.ENTER, keys.ESC, keys.CTRL_C):
            return


def run_homepage(
    console: Console | None = None,
    key_reader: Callable[[], str] | None = None,
    scan_runner: Callable[..., ScanResult | None] = run_scanner,
    history_runner: Callable[..., None] = run_history,
    settings_runner: Callable[..., dict | None] = run_settings,
) -> None:
    """Run Homepage input and immediately launch scanning on Enter."""
    if console is None:
        theme_key = theme.load_saved_theme_key()
        active_console = theme.make_console(theme_key)
    else:
        theme_key = theme.DEFAULT_THEME
        active_console = console
    theme.ensure_console_theme(active_console, theme_key)
    system_status = get_system_status()
    key_mode = key_reader is not None or keys.is_tty()
    terminal_ctx = (
        keys.raw_terminal() if key_reader is None else contextlib.nullcontext()
    )

    directory_value = ""
    notice: tuple[str, str, str] | None = None
    current_state = STATE_INPUT
    dirty = True

    def _run_directory_submission(raw_path: str) -> tuple[str, str, str] | None:
        nonlocal current_state
        is_valid, target_path, message = validate_directory_path(raw_path)
        if not is_valid or target_path is None:
            _show_error_popup(
                active_console,
                "INVALID DIRECTORY",
                message,
                raw_path.strip() or None,
                key_reader=key_reader,
            )
            return None

        if not os.access(target_path, os.R_OK | os.X_OK):
            _show_error_popup(
                active_console,
                "ACCESS DENIED",
                "Directory is no longer accessible or lacks read permissions.",
                str(target_path),
                key_reader=key_reader,
            )
            return None

        current_state = STATE_SCANNING
        try:
            result = scan_runner(
                Path(target_path),
                console=active_console,
                key_reader=key_reader,
            )
        except KeyboardInterrupt:
            return ("Scan cancelled by user.", "warning", "Scan cancelled")
        finally:
            current_state = STATE_INPUT

        if result is None:
            return None
        if result.status == STATUS_CANCELLED:
            return ("Scan cancelled by user.", "warning", "Scan cancelled")
        if result.status == STATUS_DONE:
            scan_ref = f"#{result.scan_id} " if result.scan_id else ""
            return (
                f"Scan {scan_ref}complete — {result.total_files} files analyzed.",
                "success",
                "Scan complete",
            )
        if result.status == STATUS_ERR:
            return None
        return None

    try:
        with terminal_ctx:
            while True:
                if dirty and (key_reader is not None or not keys.has_pending_input()):
                    _show_homepage(
                        active_console,
                        system_status,
                        STATE_INPUT,
                        directory_path=directory_value,
                        notice=notice,
                    )
                    dirty = False

                if key_mode:
                    pressed = keys.read_key(key_reader, lowercase=False)

                    if pressed == keys.ENTER:
                        notice = _run_directory_submission(directory_value)
                        dirty = True
                        continue

                    if not directory_value:
                        shortcut = get_shortcut_action(
                            pressed.lower() if len(pressed) == 1 else pressed,
                            STATE_READY,
                        )
                        if shortcut == ACTION_OPEN_HISTORY:
                            history_runner(
                                active_console,
                                key_reader=key_reader,
                            )
                            dirty = True
                            continue
                        if shortcut == ACTION_OPEN_SETTINGS:
                            saved = settings_runner(
                                console=active_console,
                                key_reader=key_reader,
                            )
                            if saved is not None:
                                system_status = get_system_status()
                                saved_theme = theme.resolve_theme_key(
                                    saved.get("theme")
                                )
                                theme.apply_console_theme(
                                    active_console, saved_theme
                                )
                                active_console.clear()
                                notice = (
                                    "Settings saved.",
                                    "success",
                                    "Settings",
                                )
                            dirty = True
                            continue

                    if pressed == keys.BACKSPACE:
                        directory_value = directory_value[:-1]
                        notice = None
                        dirty = True
                        continue

                    if pressed == keys.CTRL_U:
                        directory_value = ""
                        notice = None
                        dirty = True
                        continue

                    if len(pressed) == 1:
                        directory_value += pressed
                        notice = None
                        dirty = True
                    continue

                directory_value = keys.read_line()
                notice = _run_directory_submission(directory_value)
                dirty = True
    except KeyboardInterrupt:
        if get_interrupt_action(current_state) == ACTION_EXIT_APPLICATION:
            active_console.clear()
            return
        raise
    except EOFError:
        active_console.clear()
        return
