"""Shared layout constants and top/bottom bar chrome primitives."""

from __future__ import annotations

from rich import box
from rich.cells import cell_len
from rich.text import Text

from turity.shared.constants import APP_NAME, APP_VERSION


def _middle_truncate(text: str, max_cells: int) -> str:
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


FOOTER_RIGHT = "TURITY TUI · LOCAL-FIRST"

WIZARD_FOOTER_RIGHT = "TURITY INSTALL WIZARD · RUNS ONCE"

BLANK = box.Box("    \n    \n    \n    \n    \n    \n    \n    \n")

TOP_BAR_BOX = box.Box("    \n    \n    \n    \n    \n    \n    \n────\n")

BOTTOM_BAR_BOX = box.Box("────\n    \n    \n    \n    \n    \n    \n    \n")

def brand(*details, include_version: bool = True, max_width: int | None = None):
    """'■ TURITY · v1.0' plus optional extra parts such as a path or a count."""
    text = Text()
    text.append("■ ", style="t.accent")
    text.append(APP_NAME, style="t.title")
    parts = ([APP_VERSION] if include_version else []) + [str(part) for part in details]
    if not parts:
        return text

    if max_width is None:
        for part in parts:
            text.append(" · ", style="t.muted")
            text.append(part, style="t.muted")
        return text

    base_len = cell_len(text.plain)
    remaining = max_width - base_len
    avail = remaining - 3  # room for " · "
    if avail < 6:
        return text

    joined = " · ".join(parts)
    text.append(" · ", style="t.muted")
    text.append(_middle_truncate(joined, avail), style="t.muted")
    return text

def key_chip(key, label="", disabled=False, key_first=True):
    """A shortcut hint like ' H  History'. Disabled chips are greyed out."""
    key_style = "t.button.disabled" if disabled else "t.key"
    label_style = "t.faint" if disabled else "t.text"
    text = Text()
    key_part = Text(f" {key} ", style=key_style)
    label_part = Text(label, style=label_style)
    if key_first:
        text.append_text(key_part)
        if label:
            text.append(" ")
            text.append_text(label_part)
    else:
        if label:
            text.append_text(label_part)
            text.append(" ")
        text.append_text(key_part)
    return text

def step_dots(current, total):
    """3-state wizard progress squares (past, current, upcoming); `current` starts at 1."""
    text = Text()
    for step in range(1, total + 1):
        if step > 1:
            text.append(" ")
        if step < current:
            style = "t.step.past"
        elif step == current:
            style = "t.step.current"
        else:
            style = "t.step.upcoming"
        text.append("■", style=style)
    return text
