"""Full-screen frame used by every view: header bar, body, footer key hints.

    [H] History        ■ TURITY · v1.0 · /workspace/app        Settings [?]
    ------------------------------------------------------------------------
                                  body
    ------------------------------------------------------------------------
    Enter Start · H History · ? Settings              TURITY TUI · LOCAL-FIRST
"""

from rich import box
from rich.align import Align
from rich.layout import Layout
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from turity.shared.constants import APP_NAME, APP_VERSION

FOOTER_RIGHT = "TURITY TUI · LOCAL-FIRST"
WIZARD_FOOTER_RIGHT = "TURITY INSTALL WIZARD · RUNS ONCE"

# A box made only of spaces: lets a Panel paint a background without a border.
BLANK = box.Box("    \n    \n    \n    \n    \n    \n    \n    \n")


def brand(*details):
    """'■ TURITY · v1.0' plus optional extra parts such as a path or a count."""
    text = Text()
    text.append("■ ", style="t.accent")
    text.append(APP_NAME, style="t.title")
    for part in (APP_VERSION,) + details:
        text.append("  ·  ", style="t.faint")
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
    """Wizard progress squares; `current` starts at 1."""
    text = Text()
    for step in range(1, total + 1):
        style = "t.title" if step == current else "t.faint"
        text.append("■ ", style=style)
    return text


def header(left=None, center=None, right=None):
    """Top bar. Pass strings or rich renderables; None leaves the slot empty.

    The left and right slots keep their natural width, so a step label such as
    'FIRST-TIME SETUP · STEP 1 / 5' is never truncated by the brand in the
    middle. Only the center slot grows with the terminal.
    """
    grid = Table.grid(expand=True, padding=(0, 1))
    grid.add_column(justify="left")
    grid.add_column(justify="center", ratio=1)
    grid.add_column(justify="right")
    grid.add_row(left or "", center or brand(), right or "")
    return Panel(grid, box=box.HORIZONTALS, style="t.bar", border_style="t.border")


def main_header(*details, history_disabled=False):
    """Header of the main app screens (01 Input, 02 Scanning, 03 Result, [H], [?])."""
    left = key_chip("H", "History", disabled=history_disabled)
    if history_disabled:
        left.append("  disabled while scanning", style="t.faint")
    right = key_chip("?", "Settings", key_first=False)
    return header(left, brand(*details), right)


def wizard_header(step, total):
    """Header of the first-time setup wizard."""
    left = Text(f"FIRST-TIME SETUP  ·  STEP {step} / {total}", style="t.label")
    return header(left, brand(), step_dots(step, total))


def footer(hints, right=FOOTER_RIGHT):
    """Bottom bar. `hints` is a list of (key, action), e.g. [("Enter", "Start")]."""
    text = Text()
    for index, (key, action) in enumerate(hints):
        if index > 0:
            text.append("  ·  ", style="t.faint")
        text.append(key, style="t.text")
        text.append(f" {action}", style="t.muted")
    grid = Table.grid(expand=True, padding=(0, 1))
    grid.add_column(justify="left", ratio=1)
    grid.add_column(justify="right")
    grid.add_row(text, Text(right, style="t.faint"))
    return Panel(grid, box=box.HORIZONTALS, style="t.bar", border_style="t.border")


def screen(body, top, bottom, center_body=True):
    """Combine header, body and footer into one Layout that fills the terminal.

    With center_body=True the body is centered both ways (wizard, modals,
    input screen). Use False for screens that fill the space, like 03 Result.
    """
    if center_body:
        body = Align.center(body, vertical="middle")
    layout = Layout()
    layout.split_column(
        Layout(top, name="header", size=3),
        Layout(Panel(body, box=BLANK, style="t.screen", padding=(1, 2)), name="body"),
        Layout(bottom, name="footer", size=3),
    )
    return layout


def main_screen(
    body,
    *details,
    history_disabled=False,
    hints=None,
    center_body=False,
    footer_right=FOOTER_RIGHT,
):
    """Screen template for the main app: 01 Input, 02 Scanning, 03 Result.

    `details` are appended to the brand in the header, e.g. the scanned path.
    `hints` is a list of (key, action) pairs for the footer.
    """
    return screen(
        body,
        main_header(*details, history_disabled=history_disabled),
        footer(hints or [], right=footer_right),
        center_body=center_body,
    )


def wizard_screen(
    body,
    step,
    total,
    hints=None,
    center_body=True,
    footer_right=WIZARD_FOOTER_RIGHT,
):
    """Screen template for the first-time setup wizard."""
    return screen(
        body,
        wizard_header(step, total),
        footer(hints or [], right=footer_right),
        center_body=center_body,
    )


def modal_screen(body, hints=None, center_body=True, footer_right=FOOTER_RIGHT):
    """Full-screen frame for a dialog or confirmation overlay."""
    return screen(
        body,
        header(),
        footer(hints or [], right=footer_right),
        center_body=center_body,
    )


def show(console, layout):
    """Clear the terminal and draw one full screen."""
    console.clear()
    console.print(layout, height=console.height)
