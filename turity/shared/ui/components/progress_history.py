"""Progress bar and scan-history table widgets."""

from __future__ import annotations

from rich import box
from rich.progress import (
    BarColumn,
    Progress,
    TaskProgressColumn,
    TextColumn,
    TimeElapsedColumn,
)
from rich.table import Table
from rich.text import Text

from turity.shared.constants import SCAN_TIMEOUT_SECONDS
from turity.shared.ui.components.text import format_duration, scroll_window


def make_progress():
    """Progress bar for the scanning screen."""
    limit = format_duration(SCAN_TIMEOUT_SECONDS).replace("m ", ":").replace("s", "")
    return Progress(
        TextColumn("{task.description}"),
        TextColumn("[t.muted]({task.completed} / {task.total} files)"),
        BarColumn(bar_width=None),
        TaskProgressColumn(),
        TextColumn("[t.faint]·"),
        TimeElapsedColumn(),
        TextColumn(f"[t.muted]/ {limit} max"),
        expand=True,
    )

def history_findings_text(record):
    if record.get("status") != "DONE":
        return Text(record.get("note") or "--", style="t.error")
    text = Text(f"{record['total_findings']:<3} ", style="t.text")
    text.append(
        f"({record['critical']}C · {record['high']}H · {record['medium']}M · {record['low']}L)",
        style="t.muted",
    )
    return text

def history_table(records, selected_index=0, max_rows=None, compact=False):
    """Scan history table. `records` comes from storage.read_history()."""
    table = Table(
        expand=True,
        box=box.SIMPLE_HEAD,
        style="t.surface",
        header_style="t.label",
        border_style="t.border",
        row_styles=None,
    )
    table.add_column("DATE & TIME", no_wrap=True)
    table.add_column("DIRECTORY PATH", ratio=2, overflow="ellipsis", no_wrap=True)
    table.add_column("STATUS", no_wrap=True)
    table.add_column("VULNERABILITIES", no_wrap=True)
    if not compact:
        table.add_column("DURATION", no_wrap=True)
        table.add_column("PDF REPORT", no_wrap=True)
    start, end = scroll_window(selected_index, len(records), max_rows)
    for index in range(start, end):
        record = records[index]
        selected = index == selected_index
        status_style = "t.ok" if record.get("status") == "DONE" else "t.error"
        cells = [
            Text(
                ("▸ " if selected else "  ") + record["date"],
                style="t.title" if selected else "t.text",
            ),
            Text(record["directory"], style="t.text"),
            Text(record["status"], style=status_style),
            history_findings_text(record),
        ]
        if not compact:
            cells.append(
                Text(format_duration(record["duration_seconds"]), style="t.muted")
            )
            cells.append(
                Text("Exported" if record.get("pdf_path") else "--", style="t.muted")
            )
        table.add_row(*cells, style="t.selected" if selected else None)
    if not records:
        cells = [Text("  No scans yet.", style="t.muted")] + [""] * (
            3 if compact else 5
        )
        table.add_row(*cells)
    return table
