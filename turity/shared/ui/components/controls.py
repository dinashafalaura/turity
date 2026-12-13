"""Input fields, buttons, and inline choice controls."""

from __future__ import annotations

from rich import box
from rich.cells import cell_len
from rich.console import Group
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from turity.shared.ui.components.text import label
from turity.shared.ui.layout import BLANK


def _truncate_left(text: str, max_cells: int) -> str:
    """Keep the right tail of ``text`` within ``max_cells`` terminal columns."""
    if max_cells <= 0:
        return ""
    if cell_len(text) <= max_cells:
        return text
    if max_cells == 1:
        return "…"

    budget = max_cells - cell_len("…")
    kept: list[str] = []
    used = 0
    for ch in reversed(text):
        ch_cells = cell_len(ch)
        if used + ch_cells > budget:
            break
        kept.append(ch)
        used += ch_cells
    return "…" + "".join(reversed(kept))

def input_field(
    value="",
    heading=None,
    hint="↵ Enter",
    masked=False,
    placeholder="",
    focused=True,
    disabled=False,
    error=False,
    state=None,
    max_width=None,
):
    """Terminal prompt box supporting default, focused, disabled, and error states."""
    if state is not None:
        normalized_state = str(state).lower()
        is_disabled = normalized_state == "disabled"
        is_focused = normalized_state == "focused"
        is_error = normalized_state == "error"
    else:
        is_disabled = bool(disabled)
        is_focused = bool(focused) and not is_disabled
        is_error = bool(error) and not is_disabled

    shown = value
    if masked and value:
        if len(value) <= 8:
            shown = "•" * len(value)
        else:
            shown = value[:4] + "•" * max(len(value) - 8, 4) + value[-4:]

    if max_width is not None and shown:
        shown = _truncate_left(shown, max_width)

    text = Text()
    text.append("> ", style="t.muted" if is_disabled else "t.accent")
    if shown:
        text.append(shown, style="t.muted" if is_disabled else "t.input")
    elif placeholder:
        text.append(placeholder, style="t.muted" if is_disabled else "t.faint")

    if is_focused:
        if shown or placeholder:
            text.append(" ")
        text.append("█", style="t.text")

    hint_style = "t.hint.error" if is_error else "t.muted"
    grid = Table.grid(expand=True)
    grid.add_column(justify="left", ratio=1, no_wrap=True)
    grid.add_column(justify="right", no_wrap=True)
    grid.add_row(text, Text(hint, style=hint_style))

    if is_disabled:
        border_style = "t.border.subtle"
    elif is_focused and not is_error:
        border_style = "t.border.strong"
    else:
        border_style = "t.border"

    box_panel = Panel(
        grid,
        box=box.SQUARE,
        style="t.input",
        border_style=border_style,
        padding=(0, 1),
    )
    if heading:
        return Group(label(heading), box_panel)
    return box_panel

def button(text, key=None, primary=False, disabled=False, variant=None, compact=False):
    """Action button (`Primary` solid accent or `Secondary` bordered surface)."""
    if variant is not None:
        is_primary = str(variant).lower() == "primary"
    else:
        is_primary = bool(primary)

    if disabled:
        style = "t.button.disabled"
    elif is_primary:
        style = "t.button.primary"
    else:
        style = "t.button.secondary"

    if compact:
        caption = f"  {text}  [{key}]  " if key else f"  {text}  "
        return Text(caption, style=style)

    caption = f" {text}  [{key}] " if key else f" {text} "
    return Panel(
        Text(caption),
        box=BLANK if is_primary else box.SQUARE,
        style=style,
        border_style="t.border.subtle" if disabled else "t.border.strong",
        padding=(0, 1),
    )

def button_row(buttons, note=None):
    """Buttons aligned right, optional muted note on the left."""
    row = Table.grid(padding=(0, 0))
    cells = []
    for index, item in enumerate(buttons):
        if index > 0:
            row.add_column(width=2)
            cells.append("")
        row.add_column(no_wrap=True, vertical="middle")
        cells.append(item)
    if cells:
        row.add_row(*cells)

    grid = Table.grid(expand=True, padding=(0, 1), pad_edge=False)
    grid.add_column(justify="left", ratio=1, vertical="middle")
    grid.add_column(justify="right", no_wrap=True, vertical="middle")
    grid.add_row(Text(note or "", style="t.muted"), row)
    return grid

def choice_row(options, selected, hint=None):
    """Horizontal single choice, as in Settings > Terminal Theme."""
    grid = Table.grid(expand=True, padding=(0, 2))
    for _ in options:
        grid.add_column(ratio=1)
    names = []
    subs = []
    for index, (name, sub) in enumerate(options):
        if index == selected:
            names.append(Text(f"▸ {name}", style="t.title"))
        else:
            names.append(Text(f"  {name}", style="t.muted"))
        subs.append(Text(f"  {sub}", style="t.faint"))
    grid.add_row(*names)
    grid.add_row(*subs)
    return grid

def numbered_choice(options, selected):
    """'1: LOW   2: MEDIUM ✓   3: HIGH   4: CRITICAL' (min severity setting)."""
    text = Text()
    for index, name in enumerate(options):
        if index > 0:
            text.append("     ")
        if index == selected:
            text.append(f"{index + 1}: {name} ✓", style="t.title")
        else:
            text.append(f"{index + 1}: {name}", style="t.muted")
    return text

def radio(text, active, sub=None):
    """'(●) Local scan' / '( ) Off'."""
    result = Text()
    result.append(
        "(●) " if active else "( ) ", style="t.accent" if active else "t.faint"
    )
    result.append(text, style="t.title" if active else "t.muted")
    if sub:
        result.append(f"\n    {sub}", style="t.faint")
    return result
