"""Top-bar headers for main, wizard, and generic screens."""

from __future__ import annotations

from rich.cells import cell_len
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from turity.shared.ui.layout.chrome import TOP_BAR_BOX, brand, key_chip, step_dots


def header(left=None, center=None, right=None):
    """Top bar with edge-to-edge bottom rule. Pass strings or Rich renderables."""
    grid = Table.grid(expand=True, padding=(0, 1))
    grid.add_column(justify="left", no_wrap=True)
    grid.add_column(justify="center", ratio=1, no_wrap=True)
    grid.add_column(justify="right", no_wrap=True)
    grid.add_row(left or "", center or brand(), right or "")
    return Panel(
        grid,
        box=TOP_BAR_BOX,
        style="t.bar",
        border_style="t.border.subtle",
        padding=(0, 0),
    )

def main_header(
    *details,
    history_disabled: bool = False,
    include_version: bool = True,
    compact: bool = False,
    width: int | None = None,
):
    """Header of the main app screens (01 Input, 02 Scanning, 03 Result, [H], [?])."""
    left = key_chip("H", "History", disabled=history_disabled)
    if history_disabled and not compact:
        left.append("  disabled while scanning", style="t.faint")
    right = key_chip("?", "Settings", key_first=False)
    center_max = (
        max(8, width - cell_len(left.plain) - cell_len(right.plain) - 6)
        if width is not None
        else None
    )
    return header(
        left,
        brand(*details, include_version=include_version, max_width=center_max),
        right,
    )

def wizard_header(step, total, *, compact=False):
    """Header of the first-time setup wizard."""
    caption = (
        f"STEP {step} / {total}"
        if compact
        else f"FIRST-TIME SETUP  ·  STEP {step} / {total}"
    )
    left = Text(caption, style="t.muted")
    return header(left, brand(), step_dots(step, total))
