"""Severity counts, finding lists, code snippets, and finding details."""

from __future__ import annotations

from rich import box
from rich.console import Group
from rich.panel import Panel
from rich.syntax import Syntax
from rich.table import Table
from rich.text import Text

from turity.shared.constants import SEVERITIES, SEVERITY_SHORT
from turity.shared.ui.components.containers import card
from turity.shared.ui.components.feedback import badge
from turity.shared.ui.components.text import scroll_window, section_header
from turity.shared.ui.layout import BLANK
from turity.shared.ui.theme import get_palette


def count_severities(findings):
    counts = {name: 0 for name in SEVERITIES}
    for finding in findings:
        if finding["severity"] in counts:
            counts[finding["severity"]] += 1
    return counts

def severity_summary(counts):
    """'2 CRIT · 4 HIGH · 7 MED · 5 LOW' from {"CRITICAL": 2, ...}."""
    text = Text()
    for index, name in enumerate(SEVERITIES):
        if index > 0:
            text.append(" · ", style="t.faint")
        text.append(f"{counts.get(name, 0)} {SEVERITY_SHORT[name]}", style="t.muted")
    return text

def finding_row(finding, selected=False):
    """One entry of the left list on screen 03."""
    grid = Table.grid(expand=True, padding=(0, 1))
    grid.add_column(width=2)
    grid.add_column(width=6)
    grid.add_column(ratio=1)
    body = Text(finding["title"], style="t.title")
    body.append(
        f"\n{finding['file']}:{finding['line']}",
        style="t.info" if selected else "t.muted",
    )
    marker = Text("▸", style="t.accent") if selected else Text("")
    grid.add_row(marker, badge(finding["severity"]), body)
    if selected:
        return Panel(grid, box=BLANK, style="t.selected", padding=(0, 0))
    return grid

def finding_list(findings, selected_index=0, heading="Vulnerabilities", max_rows=None):
    """Left panel on screen 03. Scrolls so the selected row stays visible."""
    start, end = scroll_window(selected_index, len(findings), max_rows)
    visible = findings[start:end]
    rows = []
    for offset, finding in enumerate(visible):
        rows.append(finding_row(finding, start + offset == selected_index))
        rows.append(Text(""))
    if not findings:
        rows.append(
            Text("No findings at or above the severity threshold.", style="t.muted")
        )
    return card(
        *rows,
        heading=f"{heading} ({len(findings)})",
        hint=severity_summary(count_severities(findings)),
    )

def code_block(
    lines,
    start_line,
    flagged=(),
    fixed=(),
    language="python",
    theme_key="dark",
    heading=None,
    hint=None,
):
    """Source snippet with line numbers."""
    code = "\n".join(lines)
    syntax = Syntax(code, language, theme=get_palette(theme_key)["syntax"])
    highlighted = syntax.highlight(code).split("\n")
    table = Table.grid(expand=True, padding=(0, 1))
    table.add_column(justify="right", width=5)
    table.add_column(width=1)
    table.add_column(ratio=1)
    for offset, line_text in enumerate(highlighted):
        number = start_line + offset
        line_text.style = ""
        if number in flagged:
            table.add_row(
                Text(str(number), style="t.line.flag"),
                Text("▶", style="t.accent"),
                line_text,
                style="t.bg.flag",
            )
        elif number in fixed:
            table.add_row(
                Text(str(number), style="t.info"),
                Text("✓", style="t.info"),
                line_text,
                style="t.bg.fix",
            )
        else:
            table.add_row(Text(str(number), style="t.faint"), Text(""), line_text)
    items = []
    if heading:
        items.append(section_header(heading, hint))
        items.append(Text(""))
    items.append(table)
    return Panel(
        Group(*items),
        box=box.SQUARE,
        style="t.surface",
        border_style="t.border",
        padding=(1, 2),
    )

def finding_detail(finding, theme_key="dark"):
    """Right panel on screen 03: description, flagged code, recommendation."""
    head = Text()
    head.append_text(badge(finding["severity"], long=True))
    head.append(f"  {finding['title']}", style="t.title")
    location = f"{finding['file']} : Line {finding['line']}"
    snippet = code_block(
        finding.get("snippet", []),
        finding.get("snippet_start", finding["line"]),
        flagged={finding["line"]},
        language=finding.get("language", "text").lower(),
        theme_key=theme_key,
        heading=Text(f"DETECTED SYNTAX · {finding['file']}", style="t.error"),
        hint=Text(f"LINE {finding['line']} FLAGGED", style="t.error"),
    )
    steps = Text()
    for number, step in enumerate(finding.get("recommendation", []), start=1):
        if number > 1:
            steps.append("\n")
        steps.append(f"{number}. {step}", style="t.text")
    fix = card(
        steps,
        heading="Recommendation of optimization & fix",
        hint=Text(finding.get("category", "").upper(), style="t.info"),
    )
    return card(
        head,
        Text(""),
        Text(finding.get("description", ""), style="t.muted"),
        Text(""),
        snippet,
        fix,
        heading="Syntax & optimization recommendation",
        hint=Text(location, style="t.info"),
    )
