"""History screen — browse past scans and open a completed result."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from rich.align import Align
from rich.console import Console
from rich.text import Text

from turity.features.history.logic.history_manager import (
    get_all_records,
    get_comparison,
    summary_from_history,
)
from turity.features.scan_result import run_summary_screen
from turity.shared.ui import components as c
from turity.shared.ui import keys, layout, theme

ACTION_OPEN = "open"
ACTION_BACK = "back"

PAGE_STEP = 5


@dataclass
class HistoryState:
    """Navigable history list."""

    records: list[dict]
    cursor: int = 0


def handle_history(state: HistoryState, key: str) -> str | None:
    """Update the cursor for one key and return a navigation action."""
    if key == keys.ESC:
        return ACTION_BACK

    count = len(state.records)
    if count == 0:
        return None

    if key == keys.UP:
        state.cursor = max(0, state.cursor - 1)
    elif key == keys.DOWN:
        state.cursor = min(count - 1, state.cursor + 1)
    elif key == keys.PAGE_UP:
        state.cursor = max(0, state.cursor - PAGE_STEP)
    elif key == keys.PAGE_DOWN:
        state.cursor = min(count - 1, state.cursor + PAGE_STEP)
    elif key == keys.ENTER:
        return ACTION_OPEN

    return None


def history_frame(console: Console, records: list[dict], selected_index: int = 0) -> layout.Layout:
    """Build the full History screen for the current selection."""
    width = console.width
    compact = width < 110
    card_width = max(1, min(120, width - 6))

    if records:
        selected_index = max(0, min(selected_index, len(records) - 1))
        max_rows = max(3, console.height - 18)
        table = c.history_table(
            records,
            selected_index=selected_index,
            max_rows=max_rows,
            compact=compact,
            show_date=width >= 76,
        )
        selected = records[selected_index]
        comparison = get_comparison(records, selected_index)
        if selected.get("status") == "DONE":
            change = comparison or "First scan"
        else:
            change = selected.get("note") or "Scan failed"
        selected_text = c.middle_truncate(
            f"{selected.get('scan_id', '')} · {selected.get('directory', '')}",
            max(20, card_width - 34),
        )
        body = c.card(
            table,
            Text(""),
            c.summary_bar(
                [("Selected", selected_text), ("Change", change)],
                boxed=False,
            ),
            heading="SCAN HISTORY",
            hint=f"{len(records)} RECORDS",
            width=card_width,
            padding=(0, 1),
        )
        hints = [
            ("↑/↓", "Select"),
            ("PgUp/PgDn", "Jump"),
            ("Enter", "Open Result"),
            ("Esc", "Back"),
        ]
    else:
        body = c.card(
            c.empty_state("No scans yet.", hint="Run a scan to populate history."),
            heading="SCAN HISTORY",
            hint="0 RECORDS",
            width=card_width,
            padding=(1, 2),
        )
        hints = [("Esc", "Back")]

    return layout.main_screen(
        Align.center(body),
        "History",
        f"{len(records)} scans",
        hints=hints,
        center_body=True,
        width=width,
        height=console.height,
    )


def run_history(
    console: Console | None = None,
    *,
    key_reader: Callable[[], str] | None = None,
    records: list[dict] | None = None,
    summary_runner: Callable[..., None] = run_summary_screen,
) -> None:
    """Run the History screen until the user goes back.

    Enter opens the scan-result summary for a DONE row; Esc returns to the
    caller. Failed rows stay in the list but have no result to open.
    """
    if console is None:
        console = theme.make_console(theme.load_saved_theme_key())
    if records is None:
        records = get_all_records()

    state = HistoryState(records)
    while True:
        layout.show(console, history_frame(console, state.records, state.cursor))
        try:
            pressed = keys.read_key(key_reader)
        except (KeyboardInterrupt, EOFError):
            return

        action = handle_history(state, pressed)
        if action == ACTION_BACK:
            return
        if action != ACTION_OPEN:
            continue

        selected = state.records[state.cursor]
        if selected.get("status") != "DONE":
            continue

        try:
            summary_runner(
                console,
                summary_from_history(selected),
                str(selected.get("directory") or ""),
                scan_id=selected.get("scan_id") or None,
                duration=selected.get("duration_seconds"),
                key_reader=key_reader,
            )
        except (KeyboardInterrupt, EOFError):
            return
