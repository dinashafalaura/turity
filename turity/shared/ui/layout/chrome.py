"""Shared layout constants and top/bottom bar chrome primitives."""

from __future__ import annotations

from rich import box
from rich.text import Text

from turity.shared.constants import APP_NAME, APP_VERSION


FOOTER_RIGHT = "TURITY TUI · LOCAL-FIRST"

WIZARD_FOOTER_RIGHT = "TURITY INSTALL WIZARD · RUNS ONCE"

BLANK = box.Box("    \n    \n    \n    \n    \n    \n    \n    \n")

TOP_BAR_BOX = box.Box("    \n    \n    \n    \n    \n    \n    \n────\n")

BOTTOM_BAR_BOX = box.Box("────\n    \n    \n    \n    \n    \n    \n    \n")

def brand(*details):
    """'■ TURITY · v1.0' plus optional extra parts such as a path or a count."""
    text = Text()
    text.append("■ ", style="t.accent")
    text.append(APP_NAME, style="t.title")
    for part in (APP_VERSION,) + details:
        text.append(" · ", style="t.muted")
        text.append(str(part), style="t.muted")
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
