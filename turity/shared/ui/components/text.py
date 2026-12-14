"""Text, heading, formatting, and layout-helper widgets."""

from __future__ import annotations

from rich.align import Align
from rich.cells import cell_len
from rich.console import Group
from rich.table import Table
from rich.text import Text

from turity.shared.ui.doto import doto_lines


def title(text, subtitle=None, *, spaced=False, trailing_blank=True):
    """Big centered heading, e.g. 'WELCOME TO TURITY'."""
    heading = " ".join(text.upper()) if spaced else text.upper()
    parts = [Text(heading, style="t.title", justify="center")]
    if subtitle:
        parts.append(Text(subtitle, style="t.muted", justify="center"))
    if trailing_blank:
        parts.append(Text(""))
    return Group(*parts)

def doto_title(
    text,
    subtitle=None,
    *,
    max_width=None,
    mode="auto",
    style="t.title",
    subtitle_style="t.muted",
    trailing_blank=True,
):
    """Centered 5x7 `Doto` pixel-matrix display heading with optional subtitle.

    Uses 4-row Unicode Half-Blocks (`▀▄█`) on wide terminals (`max_width >=`
    banner width), automatically switches to 4-row Quadrant Blocks on medium
    terminals (such as `80x24`), and falls back to a 1-line uppercase string
    on very narrow viewports or when `mode="plain"`.
    """
    lines = doto_lines(text, max_width=max_width, mode=mode)
    if len(lines) == 1:
        banner = Text(lines[0], style=style, justify="center")
    else:
        banner = Align.center(
            Text("\n".join(lines), style=style, no_wrap=True, overflow="crop")
        )
    parts = [banner]
    if subtitle:
        parts.append(Text(subtitle, style=subtitle_style, justify="center"))
    if trailing_blank:
        parts.append(Text(""))
    return Group(*parts)

def label(text, extra=None):
    """Small section label like 'USERNAME' or 'SELECT PROVIDER (4 SUPPORTED)'."""
    result = Text(text.upper(), style="t.label")
    if extra:
        result.append(f"   {extra}", style="t.faint")
    return result

def section_header(left, right=None):
    """One row with a label on the left and a hint on the right."""
    grid = Table.grid(expand=True)
    grid.add_column(justify="left", ratio=1)
    grid.add_column(justify="right", no_wrap=True)
    left_text = label(left) if isinstance(left, str) else left
    right_text = (
        Text(right, style="t.muted") if isinstance(right, str) else (right or "")
    )
    grid.add_row(left_text, right_text)
    return grid

def format_duration(seconds):
    """222 -> '03m 42s'."""
    seconds = int(seconds)
    return f"{seconds // 60:02d}m {seconds % 60:02d}s"

def scroll_window(selected_index, count, max_rows=None):
    """Return (start, end) so the selected row stays visible in a short list."""
    if not max_rows or max_rows <= 0 or count <= max_rows:
        return 0, count
    selected_index = max(0, min(selected_index, count - 1))
    start = max(0, selected_index - max_rows + 1)
    start = min(start, count - max_rows)
    return start, start + max_rows

def scan_label(language, path):
    """Progress line text: 'Analyzing [PYTHON] src/auth/login.py'."""
    return f"Analyzing [{language.upper()}] {path}"

def middle_truncate(text: str, max_cells: int) -> str:
    """Truncate ``text`` in the middle to fit within ``max_cells`` display cells."""
    if max_cells <= 0:
        return ""
    if cell_len(text) <= max_cells:
        return text
    if max_cells == 1:
        return "…"

    left_budget = (max_cells - 1) // 2
    right_budget = (max_cells - 1) - left_budget

    left_chars: list[str] = []
    left_used = 0
    for ch in text:
        w = cell_len(ch)
        if left_used + w > left_budget:
            break
        left_chars.append(ch)
        left_used += w

    # Reassign any unused wide-char slack from left to right
    right_budget += left_budget - left_used
    right_chars: list[str] = []
    right_used = 0
    for ch in reversed(text):
        w = cell_len(ch)
        if right_used + w > right_budget:
            break
        right_chars.append(ch)
        right_used += w

    return "".join(left_chars) + "…" + "".join(reversed(right_chars))


def centered(renderable):
    return Align.center(renderable)
