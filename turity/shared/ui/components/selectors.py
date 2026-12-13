"""Permission rows, theme previews, option lists, settings, and tabs."""

from __future__ import annotations

from rich import box
from rich.console import Group
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from turity.shared.constants import THEMES
from turity.shared.ui.components.containers import card
from turity.shared.ui.components.controls import choice_row
from turity.shared.ui.components.feedback import badge, empty_state
from turity.shared.ui.components.text import scroll_window, section_header
from turity.shared.ui.layout import BLANK
from turity.shared.ui.theme import DEFAULT_THEME, get_palette, resolve_theme_key


def checkbox_item(heading, description, tag="REQUIRED", checked=True):
    """Permission row with checkbox mark."""
    grid = Table.grid(padding=(0, 2))
    grid.add_column(width=3)
    grid.add_column(width=10)
    grid.add_column(ratio=1)
    mark = Text("[x]" if checked else "[ ]", style="t.accent" if checked else "t.faint")
    body = Text(heading, style="t.title")
    body.append(f"\n{description}", style="t.muted")
    grid.add_row(mark, badge(tag), body)
    return grid

def permission_row(
    heading,
    description,
    tag="REQUIRED",
    ok=None,
    *,
    compact: bool = False,
    show_description: bool = True,
):
    """Figma 00e permission row: flat badge left, bold heading + muted desc right."""
    head = Text(heading, style="t.title")
    if ok is True:
        head.append("  ✓", style="t.info")
    elif ok is False:
        head.append("  ✗", style="t.sev.crit.text")

    body = Group(head, Text(description, style="t.muted")) if show_description else head
    grid = Table.grid(expand=True, padding=(0, 1))
    grid.add_column(width=11, no_wrap=True, vertical="middle")
    grid.add_column(ratio=1)
    grid.add_row(badge(tag), body)
    if compact:
        return grid
    return Panel(
        grid,
        box=box.SQUARE,
        style="t.tile",
        border_style="t.border.subtle",
        padding=(0, 1),
    )

def theme_preview(theme_key, selected=False, outer_bg=None):
    """Mini preview card for one theme, drawn in that theme's own colors."""
    resolved = resolve_theme_key(theme_key)
    p = get_palette(resolved)
    name, tag = THEMES[resolved]

    preview_bg = str(p.get("preview_bg", p["bg"]))
    preview_text = str(p.get("preview_text", p["text_primary"]))
    preview_input_bg = str(p.get("preview_input_bg", p["input_bg"]))
    preview_muted = str(p["text_muted"])
    preview_border = str(p["border_subtle"])
    accent_color = str(p["accent"])
    blend_bg = outer_bg or str(p["raised"] if selected else p["canvas"])

    inner = Table.grid(expand=True, padding=(0, 1))
    inner.add_column(ratio=1, no_wrap=True)
    inner.add_column(justify="right", no_wrap=True)
    inner.add_row(
        Text("TURITY", style=f"bold {preview_text}"),
        Text("━━", style=f"bold {accent_color} on {preview_bg}"),
    )
    inner.add_row(
        Text("> /workspace/app", style=f"{preview_text} on {preview_input_bg}"),
        Text("", style=f"on {preview_input_bg}"),
    )
    inner.add_row(Text("[OK] Ready · 0 issues", style=preview_muted), Text(""))

    preview = Panel(
        inner,
        box=box.SQUARE,
        style=f"on {preview_bg}",
        border_style=f"{preview_border} on {blend_bg}",
        padding=(0, 0),
    )
    caption = section_header(
        Text(
            ("▸ " if selected else "  ") + name,
            style="t.title" if selected else "t.text.secondary",
        ),
        Text(tag, style="t.info" if selected else "t.muted"),
    )
    return Panel(
        Group(preview, caption),
        box=box.SQUARE,
        style="t.selected" if selected else "t.tile",
        border_style="t.border.strong" if selected else "t.border.subtle",
        padding=(0, 1),
    )

def theme_grid(selected_key=DEFAULT_THEME, compact=False):
    """2x2 grid of theme previews (or compact choice rows on tight viewports)."""
    keys = list(THEMES)
    resolved = resolve_theme_key(selected_key)

    if compact:
        selected_index = keys.index(resolved)
        first_sel = selected_index if selected_index < 2 else -1
        second_sel = selected_index - 2 if selected_index >= 2 else -1
        return Group(
            choice_row(list(THEMES.values())[:2], first_sel),
            choice_row(list(THEMES.values())[2:], second_sel),
        )

    active_palette = get_palette(resolved)
    grid = Table.grid(expand=True, padding=(0, 1))
    grid.add_column(ratio=1)
    grid.add_column(ratio=1)
    for row in range(0, len(keys), 2):
        pair = keys[row : row + 2]
        cells = []
        for key in pair:
            is_selected = key == resolved
            outer_bg = str(
                active_palette["raised"] if is_selected else active_palette["canvas"]
            )
            cells.append(theme_preview(key, is_selected, outer_bg=outer_bg))
        grid.add_row(*cells)
    return grid

def option_row(option, selected=False):
    """One selectable row for model/provider lists."""
    name = option.get("name", "")
    description = option.get("description", "")
    meta = option.get("meta", "")
    tag = option.get("tag", "")
    body = Text(str(name), style="t.title")
    if description:
        body.append(f"\n{description}", style="t.muted")
    right = Text(justify="right")
    if meta:
        right.append(str(meta), style="t.muted")
    if tag:
        if meta:
            right.append("   ")
        tag_style = (
            "t.info"
            if str(tag).upper() in {"RECOMMENDED", "ACTIVE", "READY"}
            else "t.key"
        )
        right.append(f" {str(tag).upper()} ", style=tag_style)
    grid = Table.grid(expand=True, padding=(0, 1))
    grid.add_column(width=2)
    grid.add_column(ratio=1)
    grid.add_column(justify="right", no_wrap=True)
    marker = Text("▸", style="t.accent") if selected else Text("")
    grid.add_row(marker, body, right)
    if selected:
        return Panel(grid, box=BLANK, style="t.selected", padding=(0, 0))
    return grid

def option_list(options, selected_index=0, max_rows=None, heading=None, hint=None):
    """Vertical list of option_row items, scrolled to keep the selection visible."""
    start, end = scroll_window(selected_index, len(options), max_rows)
    visible = options[start:end]
    rows = []
    for offset, option in enumerate(visible):
        rows.append(option_row(option, start + offset == selected_index))
        rows.append(Text(""))
    if not options:
        rows.append(empty_state("No options available."))
    group = Group(*rows)
    if heading:
        return card(group, heading=heading, hint=hint)
    return group

def setting_row(label_text, control, description=None, selected=False, hint=None):
    """One Settings line: bold label on the left, current control on the right."""
    left = Text(str(label_text).upper(), style="t.title" if selected else "t.label")
    if description:
        left.append(f"\n{description}", style="t.muted")
    if isinstance(control, str):
        control = Text(control, style="t.text")
    grid = Table.grid(expand=True, padding=(0, 1))
    grid.add_column(ratio=1)
    grid.add_column(justify="right")
    grid.add_row(left, control)
    content = Group(grid, Text(hint, style="t.faint")) if hint else grid
    if selected:
        return Panel(content, box=BLANK, style="t.selected", padding=(0, 1))
    return content

def provider_tabs(providers, selected_index=0):
    """Horizontal provider chooser: Claude / ChatGPT / DeepSeek / Gemini."""
    entries = []
    for item in providers:
        if isinstance(item, dict):
            entries.append((item.get("name", ""), item.get("hint", "")))
        else:
            entries.append((item[0], item[1] if len(item) > 1 else ""))
    grid = Table.grid(expand=True, padding=(0, 2))
    for _ in entries:
        grid.add_column(ratio=1)
    names = []
    hints = []
    for index, (name, hint) in enumerate(entries):
        if index == selected_index:
            names.append(Text(f"▸ {name}", style="t.title"))
            hints.append(Text(hint, style="t.info"))
        else:
            names.append(Text(f"  {name}", style="t.muted"))
            hints.append(Text(hint, style="t.faint"))
    grid.add_row(*names)
    grid.add_row(*hints)
    return grid
