"""Homepage screen and keyboard controller."""

from __future__ import annotations

from rich.align import Align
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
    directory_heading = c.section_header(
        "DIRECTORY PATH TO SCAN",
        None if input_state else "VALIDATED",
    )
    directory_field = c.input_field(
        value=directory_path or "",
        hint="↵ Enter" if input_state else "",
        placeholder="Type directory path",
        focused=input_state,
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


def run_homepage() -> None:
    """Run Homepage input, validation, and READY-state shortcut handling."""
    console = theme.make_console(theme.DEFAULT_THEME)
    system_status = get_system_status()
    notice = None

    while True:
        _show_homepage(console, system_status, STATE_INPUT, notice=notice)
        notice = None
        try:
            directory_input = keys.ask_text(console, prompt="> ")
        except KeyboardInterrupt:
            interrupt_action = get_interrupt_action(STATE_INPUT)
            if interrupt_action == ACTION_EXIT_APPLICATION:
                console.clear()
                return
            raise

        is_valid, validated_path, message = validate_directory_path(directory_input)
        if is_valid and validated_path is not None:
            directory_path = str(validated_path)
            break
        notice = (message, "error", "Directory")

    while True:
        _show_homepage(
            console,
            system_status,
            STATE_READY,
            directory_path=directory_path,
            notice=notice,
        )
        notice = None
        try:
            key = keys.read_key()
        except KeyboardInterrupt:
            interrupt_action = get_interrupt_action(STATE_READY)
            if interrupt_action == ACTION_EXIT_APPLICATION:
                console.clear()
                return
            raise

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
