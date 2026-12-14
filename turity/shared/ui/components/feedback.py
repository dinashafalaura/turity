"""Status badges, banners, summary bars, and key-value/empty states."""

from __future__ import annotations

from rich import box
from rich.align import Align
from rich.console import Group
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from turity.shared.constants import SEVERITY_SHORT
from turity.shared.ui.components.text import title
from turity.shared.ui.layout import BLANK


def severity_style(severity):
    short = SEVERITY_SHORT.get(severity, "LOW").lower()
    return f"t.sev.{short}"

_BADGE_STYLES = {
    "CRITICAL": "t.badge.crit",
    "CRIT": "t.badge.crit",
    "HIGH": "t.badge.high",
    "MEDIUM": "t.badge.med",
    "MED": "t.badge.med",
    "WARN": "t.badge.med",
    "WARNING": "t.badge.med",
    "LOW": "t.badge.low",
    "IDLE": "t.badge.low",
    "REQUIRED": "t.badge.required",
    "ELEVATED": "t.badge.elevated",
    "DONE": "t.badge.done",
    "PASS": "t.badge.done",
    "OK": "t.badge.done",
    "READY": "t.badge.done",
    "ERR": "t.badge.crit",
    "ERROR": "t.badge.crit",
    "BLOCKED": "t.badge.crit",
}

def badge(label_text, long=False, variant=None):
    """Flat borderless pill for severity ('CRIT') or semantic status ('REQUIRED')."""
    upper = str(label_text).upper()
    caption = upper if long else SEVERITY_SHORT.get(upper, upper)
    lookup = str(variant).upper() if variant is not None else upper
    style = _BADGE_STYLES.get(lookup, severity_style(upper))
    return Text(f" {caption} ", style=style)

def banner(message, tone="info", title=None, hint=None, flat=False):
    """Status strip. tone: info, success, warning or error."""
    if flat:
        flat_tones = {
            "info": "t.banner.info",
            "success": "t.banner.info",
            "warning": "t.banner.warn",
            "error": "t.banner.error",
        }
        style = flat_tones.get(tone, "t.banner.info")
        content = Text()
        if title:
            content.append(f"{str(title).upper()}  ", style=style)
        content.append(str(message), style=style)
        if hint:
            content.append(f"  {hint}", style=style)
        strip = Table.grid(expand=True, padding=(0, 1))
        strip.style = style
        strip.add_column(justify="left", ratio=1)
        strip.add_row(content)
        return strip

    tones = {
        "info": "t.info",
        "success": "t.ok",
        "warning": "t.sev.med.text",
        "error": "t.error",
    }
    style = tones.get(tone, tones["info"])
    content = Text()
    if title:
        content.append(str(title).upper(), style="t.title")
        content.append("\n")
    content.append(str(message), style=style)
    if hint:
        content.append(f"\n{hint}", style="t.muted")
    return Panel(
        content,
        box=box.SQUARE,
        style="t.surface",
        border_style="t.border",
        padding=(0, 2),
    )

def summary_bar(items, tag=None, label_text="SUMMARY", tone="info", boxed=True):
    """One-line summary strip used by setup step 5 and the scan result."""
    pairs = list(items.items()) if isinstance(items, dict) else list(items)
    text = Text()
    text.append(f"{label_text.upper()}:  ", style="t.label")
    for index, (key, value) in enumerate(pairs):
        if index > 0:
            text.append("  ·  ", style="t.faint")
        if key is not None:
            text.append(f"{key}: ", style="t.muted")
        text.append(str(value), style="t.text.secondary")

    tag_style = "t.sev.crit.text" if tone == "error" else "t.ok"
    tag_text = Text(f" {str(tag).upper()} ", style=tag_style) if tag else Text("")

    grid = Table.grid(expand=True)
    grid.add_column(ratio=1)
    grid.add_column(justify="right", no_wrap=True)
    grid.add_row(text, tag_text)
    if not boxed:
        return grid
    return Panel(
        grid,
        box=box.SQUARE,
        style="t.summary.strip",
        border_style="t.border.subtle",
        padding=(0, 1),
    )

def kv_grid(pairs, columns=2):
    """Grid of label/value cells, e.g. report metadata in a summary card."""
    pairs = list(pairs.items()) if isinstance(pairs, dict) else list(pairs)
    columns = max(1, columns)
    grid = Table.grid(expand=True, padding=(0, 2))
    for _ in range(columns):
        grid.add_column(ratio=1)
    cells = []
    for key, value in pairs:
        cell = Text(str(key).upper(), style="t.label")
        cell.append(f"\n{value}", style="t.text")
        cells.append(cell)
    for start in range(0, len(cells), columns):
        row = cells[start : start + columns]
        while len(row) < columns:
            row.append(Text(""))
        grid.add_row(*row)
    return grid

def empty_state(message="Nothing here yet.", hint=None):
    """Centered muted message for empty lists and search results."""
    parts = [Text(message, style="t.muted", justify="center")]
    if hint:
        parts.append(Text(hint, style="t.faint", justify="center"))
    return Align.center(Group(*parts))
