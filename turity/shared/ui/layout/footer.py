"""Bottom-bar footers with narrow-terminal wrapping."""

from __future__ import annotations

from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from turity.shared.ui.layout.chrome import BOTTOM_BAR_BOX, FOOTER_RIGHT


def _join_hints(hints, sep="   ·   "):
    """Join key/action pairs with a muted separator."""
    text = Text()
    for index, (key, action) in enumerate(hints):
        if index > 0:
            text.append(sep, style="t.muted")
        if key and action:
            text.append(key, style="t.muted")
            text.append(f" {action}", style="t.muted")
        elif key:
            text.append(key, style="t.muted")
        elif action:
            text.append(action, style="t.muted")
    return text

def _footer_needs_wrap(left_plain, right, width):
    """True when the single-row footer does not fit in ``width`` columns."""
    if width is None:
        return False
    if right and len(left_plain) + len(right) + 6 > width:
        return True
    return len(left_plain) + 2 > width

def _footer_size(hints, right=FOOTER_RIGHT, width=None):
    """Return the Layout row count needed by footer() at ``width``."""
    if width is None:
        return 3
    left = _join_hints(hints, sep="   ·   ")
    if not _footer_needs_wrap(left.plain, right, width):
        return 3
    compact_left = _join_hints(hints, sep=" · ")
    inner_width = max(1, width - 2)
    hint_rows = max(1, (len(compact_left.plain) + inner_width - 1) // inner_width)
    right_rows = 1 if right else 0
    return max(3, 1 + hint_rows + right_rows)

def footer(hints, right=FOOTER_RIGHT, *, width=None):
    """Bottom bar with edge-to-edge top rule and optional narrow-terminal wrapping."""
    left = _join_hints(hints, sep="   ·   ")

    if _footer_needs_wrap(left.plain, right, width):
        compact_left = _join_hints(hints, sep=" · ")
        divider = Text("─" * max(1, width), style="t.border.subtle")
        rows = Table.grid(expand=True, padding=(0, 1), pad_edge=True)
        rows.add_column(justify="left", ratio=1, no_wrap=False)
        rows.add_row(compact_left)
        if right:
            rows.add_row(Text(right, style="t.muted", justify="right"))

        wrapper = Table.grid(expand=True, padding=0)
        wrapper.style = "t.footer"
        wrapper.add_column(ratio=1)
        wrapper.add_row(divider)
        wrapper.add_row(rows)
        return wrapper

    grid = Table.grid(expand=True, padding=(0, 1))
    grid.add_column(justify="left", ratio=1, no_wrap=True)
    grid.add_column(justify="right", no_wrap=True)
    grid.add_row(left, Text(right or "", style="t.muted"))
    return Panel(
        grid,
        box=BOTTOM_BAR_BOX,
        style="t.footer",
        border_style="t.border.subtle",
        padding=(0, 0),
    )
