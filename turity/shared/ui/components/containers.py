"""Card and modal container widgets."""

from __future__ import annotations

from rich import box
from rich.align import Align
from rich.console import Group
from rich.padding import Padding
from rich.panel import Panel
from rich.rule import Rule
from rich.text import Text

from turity.shared.ui.components.controls import button_row
from turity.shared.ui.components.feedback import badge, banner
from turity.shared.ui.components.text import section_header


def card(
    *body,
    heading=None,
    hint=None,
    width=None,
    highlight=False,
    header_title=None,
    header_hint=None,
    padding=(1, 2),
):
    """Bordered monochrome panel on the surface color.

    Pass `header_title` (and optional `header_hint`) for Figma's full-bleed
    header strip separated by a 1px bottom border above the padded body.
    """
    items = list(body)
    if header_title:
        header_row = section_header(
            Text(str(header_title).upper(), style="t.panel.header"),
            Text(str(header_hint), style="t.panel.header.hint")
            if header_hint
            else None,
        )
        header_strip = Group(
            Padding(header_row, (0, 2), style="t.panel.header"),
            Rule(style="t.border", characters="─"),
        )
        return Panel(
            Group(header_strip, Padding(Group(*items), padding)),
            box=box.SQUARE,
            style="t.surface",
            border_style="t.border.strong" if highlight else "t.border",
            padding=(0, 0),
            width=width,
        )

    if heading:
        items.insert(0, section_header(heading, hint))
        items.insert(1, Text(""))
    return Panel(
        Group(*items),
        box=box.SQUARE,
        style="t.surface",
        border_style="t.border.strong" if highlight else "t.border",
        padding=padding,
        width=width,
    )

def modal(heading, *body, tag=None, buttons=None, width=80):
    """Centered dialog, e.g. the PDF export confirmation."""
    items = [section_header(Text(heading.upper(), style="t.title"), tag), Text("")]
    items.extend(body)
    if buttons:
        items.append(Text(""))
        items.append(button_row(buttons))
    return Panel(
        Group(*items),
        box=box.HEAVY,
        style="t.surface",
        border_style="t.border.strong",
        padding=(1, 3),
        width=width,
    )


def alert_modal(
    heading: str,
    message: str,
    *,
    tone: str = "error",
    detail: str | None = None,
    tag: str | None = None,
    buttons=None,
    width: int = 64,
):
    """Centered alert pop-up dialog with severity badge and status banner."""
    badge_label = tag or (
        "ERR" if tone == "error" else "WARN" if tone == "warning" else "INFO"
    )
    items: list[object] = [banner(message, tone=tone, flat=True)]
    if detail:
        items.append(Text(detail, style="t.muted"))
    return modal(
        heading,
        *items,
        tag=badge(badge_label),
        buttons=buttons,
        width=width,
    )
