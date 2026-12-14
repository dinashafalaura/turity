"""Homepage screen and keyboard controller."""

from __future__ import annotations

import contextlib
from collections.abc import Callable

from rich.align import Align
from rich.cells import cell_len
from rich.console import Console, Group
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from turity.features.homepage.logic.directory_validation import (
    validate_directory_path,
)
from turity.features.homepage.logic.navigation_shortcut import (
    ACTION_EXIT_APPLICATION,
    ACTION_OPEN_HISTORY,
    ACTION_OPEN_SETTINGS,
    ACTION_START_SCAN,
    STATE_INPUT,
    STATE_READY,
    get_interrupt_action,
    get_shortcut_action,
)
from turity.features.homepage.logic.system_status import get_system_status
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
        ("Max files", _status_value(system_status.get("max_files"))),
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


def _homepage_header(console: Console, state: str) -> Panel:
    side_width = max(12, min(18, (console.width - 22) // 2))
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
    if state == STATE_INPUT:
        hints = [("Enter", "Validate directory"), ("Ctrl+C", "Exit")]
    else:
        hints = [
            ("Enter", "Start scanning"),
            ("H", "History"),
            ("?", "Settings"),
            ("Ctrl+C", "Exit"),
        ]

    frame = layout.screen(
        body,
        _homepage_header(console, state),
        layout.footer(hints),
        center_body=True,
    )
    layout.show(console, frame)


def run_homepage(
    console: Console | None = None,
    key_reader: Callable[[], str] | None = None,
) -> None:
    """Run Homepage input, validation, and READY-state shortcut handling."""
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
    directory_path: str | None = None
    notice: tuple[str, str, str] | None = None
    current_state = STATE_INPUT
    dirty = True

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
                        is_valid, validated_path, message = validate_directory_path(
                            directory_value
                        )
                        if is_valid and validated_path is not None:
                            directory_path = str(validated_path)
                            notice = None
                            break
                        notice = (message, "error", "Directory")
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
                is_valid, validated_path, message = validate_directory_path(
                    directory_value
                )
                if is_valid and validated_path is not None:
                    directory_path = str(validated_path)
                    notice = None
                    break
                notice = (message, "error", "Directory")
                dirty = True

            current_state = STATE_READY
            while True:
                _show_homepage(
                    active_console,
                    system_status,
                    STATE_READY,
                    directory_path=directory_path,
                    notice=notice,
                )
                notice = None
                key = keys.read_key(key_reader)

                action = get_shortcut_action(key, STATE_READY)
                if action == ACTION_START_SCAN:
                    notice = (
                        "Scanning is unavailable because the Scanner feature "
                        "is not integrated yet.",
                        "warning",
                        "Scanner unavailable",
                    )
                elif action == ACTION_OPEN_HISTORY:
                    notice = (
                        "History is unavailable because its screen is not integrated yet.",
                        "warning",
                        "History unavailable",
                    )
                elif action == ACTION_OPEN_SETTINGS:
                    notice = (
                        "Settings is unavailable because its screen is not integrated yet.",
                        "warning",
                        "Settings unavailable",
                    )
    except KeyboardInterrupt:
        if get_interrupt_action(current_state) == ACTION_EXIT_APPLICATION:
            active_console.clear()
            return
        raise
    except EOFError:
        active_console.clear()
        return
