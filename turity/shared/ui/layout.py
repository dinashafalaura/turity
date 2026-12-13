"""Full-screen frame used by every view: header bar, body, footer key hints.

    [H] History        ■ TURITY · v1.0 · /workspace/app        Settings [?]
    ────────────────────────────────────────────────────────────────────────
                                  body
    ────────────────────────────────────────────────────────────────────────
    Enter Start   ·   H History   ·   ? Settings     TURITY TUI · LOCAL-FIRST
"""

from __future__ import annotations

from rich import box
from rich.align import Align
from rich.layout import Layout
from rich.padding import Padding
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from turity.shared.constants import APP_NAME, APP_VERSION

FOOTER_RIGHT = "TURITY TUI · LOCAL-FIRST"
WIZARD_FOOTER_RIGHT = "TURITY INSTALL WIZARD · RUNS ONCE"

# Spaces-only box paints a panel background without visible borders.
BLANK = box.Box("    \n    \n    \n    \n    \n    \n    \n    \n")

# Single-edge dividers matching Figma Top Bar (bottom rule only) and Bottom Bar (top rule only).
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


def main_header(*details, history_disabled=False):
    """Header of the main app screens (01 Input, 02 Scanning, 03 Result, [H], [?])."""
    left = key_chip("H", "History", disabled=history_disabled)
    if history_disabled:
        left.append("  disabled while scanning", style="t.faint")
    right = key_chip("?", "Settings", key_first=False)
    return header(left, brand(*details), right)


def wizard_header(step, total, *, compact=False):
    """Header of the first-time setup wizard."""
    caption = f"STEP {step} / {total}" if compact else f"FIRST-TIME SETUP  ·  STEP {step} / {total}"
    left = Text(caption, style="t.muted")
    return header(left, brand(), step_dots(step, total))


def _join_hints(hints, sep="   ·   "):
    """Join key/action pairs with a muted separator."""
    text = Text()
    for index, (key, action) in enumerate(hints):
        if index > 0:
            text.append(sep, style="t.muted")
        text.append(key, style="t.muted")
        text.append(f" {action}", style="t.muted")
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


def screen(body, top, bottom, center_body=True, *, height=None, bottom_size=3):
    """Combine header, body and footer into one full-screen Layout."""
    compact_height = height is not None and height <= 24
    if center_body:
        centered_body = Align.center(body, vertical="middle", style="t.screen")
        body_renderable = (
            centered_body
            if compact_height
            else Padding(centered_body, (1, 2), style="t.screen")
        )
    else:
        body_renderable = (
            Padding(body, (0, 1), style="t.screen")
            if compact_height
            else Padding(body, (1, 2), style="t.screen")
        )

    frame = Layout()
    frame.split_column(
        Layout(top, name="header", size=3),
        Layout(body_renderable, name="body"),
        Layout(bottom, name="footer", size=bottom_size),
    )
    return frame


def main_screen(
    body,
    *details,
    history_disabled=False,
    hints=None,
    center_body=False,
    footer_right=FOOTER_RIGHT,
    width=None,
    height=None,
):
    """Screen template for the main app: 01 Input, 02 Scanning, 03 Result."""
    hint_list = hints or []
    return screen(
        body,
        main_header(*details, history_disabled=history_disabled),
        footer(hint_list, right=footer_right, width=width),
        center_body=center_body,
        height=height,
        bottom_size=_footer_size(hint_list, right=footer_right, width=width),
    )


def wizard_screen(
    body,
    step,
    total,
    hints=None,
    center_body=True,
    footer_right=WIZARD_FOOTER_RIGHT,
    width=None,
    height=None,
):
    """Screen template for the first-time setup wizard."""
    compact = width is not None and width < 58
    hint_list = hints or []
    return screen(
        body,
        wizard_header(step, total, compact=compact),
        footer(hint_list, right=footer_right, width=width),
        center_body=center_body,
        height=height,
        bottom_size=_footer_size(hint_list, right=footer_right, width=width),
    )


def modal_screen(
    body,
    hints=None,
    center_body=True,
    footer_right=FOOTER_RIGHT,
    width=None,
    height=None,
):
    """Full-screen frame for a dialog or confirmation overlay."""
    hint_list = hints or []
    return screen(
        body,
        header(),
        footer(hint_list, right=footer_right, width=width),
        center_body=center_body,
        height=height,
        bottom_size=_footer_size(hint_list, right=footer_right, width=width),
    )


def show(console, layout):
    """Clear the terminal and draw one full screen."""
    console.clear()
    console.print(layout, height=console.height)
