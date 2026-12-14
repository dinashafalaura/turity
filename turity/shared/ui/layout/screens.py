"""Full-screen layout templates and console rendering."""

from __future__ import annotations

from rich.align import Align
from rich.control import Control
from rich.layout import Layout
from rich.padding import Padding

from turity.shared.ui.layout.chrome import FOOTER_RIGHT, WIZARD_FOOTER_RIGHT
from turity.shared.ui.layout.footer import _footer_size, footer
from turity.shared.ui.layout.header import header, main_header, wizard_header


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
    include_version=True,
):
    """Screen template for the main app: 01 Input, 02 Scanning, 03 Result."""
    hint_list = hints or []
    compact_header = width is not None and width < 76
    return screen(
        body,
        main_header(
            *details,
            history_disabled=history_disabled,
            include_version=include_version,
            compact=compact_header,
            width=width,
        ),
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
    """Draw one full screen in-place to avoid clear-screen flicker."""
    if console.is_terminal:
        console.control(Control.home())
        console.print(layout, height=console.height, end="")
    else:
        console.clear()
        console.print(layout, height=console.height)
