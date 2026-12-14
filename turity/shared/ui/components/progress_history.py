"""Progress bar and scan-history table widgets."""

from __future__ import annotations

from rich import box
from rich.align import Align
from rich.cells import cell_len
from rich.console import Group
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
from turity.shared.ui.components.text import format_duration, middle_truncate, scroll_window


_LOADER_STYLES = (
    "t.step.upcoming",
    "t.step.past",
    "t.step.mid",
    "t.step.current",
)


def _format_mm_ss(seconds: float) -> str:
    total_secs = max(0, int(seconds))
    mins, secs = divmod(total_secs, 60)
    return f"{mins:02d}:{secs:02d}"


def square_loader(frame: int = 0, *, compact: bool = False) -> Align:
    """4-square loader cycling across 4 monochrome steps (Figma 2244:98)."""
    glyph = "■" if compact else "██"
    sep = " " if compact else "  "
    shift = frame % 4
    text = Text()
    for idx in range(4):
        if idx > 0:
            text.append(sep)
        style = _LOADER_STYLES[(idx - shift) % 4]
        text.append(glyph, style=style)
    return Align.center(text)


def scan_progress_bar(completed: int, total: int, width: int) -> Text:
    """Monochrome full-width progress bar (Figma 2247:168)."""
    bar_width = max(4, int(width))
    if total <= 0:
        filled = 0
    else:
        ratio = max(0.0, min(1.0, completed / total))
        filled = int(round(ratio * bar_width))
    bar = Text(no_wrap=True)
    if filled > 0:
        bar.append("█" * filled, style="t.text.secondary")
    if filled < bar_width:
        bar.append("░" * (bar_width - filled), style="t.border.subtle")
    return bar


def scan_progress_meta(
    status_text: str,
    pct: int,
    elapsed_seconds: float,
    timeout_seconds: int,
    width: int,
    *,
    rel_path: str | None = None,
    done: int | None = None,
    total: int | None = None,
):
    """Progress metadata row(s): left status/file + right ``pct% · mm:ss / limit max``."""
    elapsed_str = _format_mm_ss(elapsed_seconds)
    limit_str = _format_mm_ss(timeout_seconds)
    right_str = f"{pct}%  ·  {elapsed_str} / {limit_str} max"
    right_text = Text(right_str, style="t.scan.meta", no_wrap=True)

    prefix = "Analyzing "
    if rel_path is not None and done is not None and total is not None:
        suffix = f"  ({done} / {total} files)"
    else:
        suffix = None

    def _build_left(avail: int) -> Text:
        if suffix is not None and rel_path is not None:
            max_path = max(8, avail - cell_len(prefix) - cell_len(suffix))
            short_path = middle_truncate(rel_path, max_path)
            return Text(
                middle_truncate(f"{prefix}{short_path}{suffix}", avail),
                style="t.text.secondary",
                no_wrap=True,
            )
        return Text(
            middle_truncate(status_text, avail),
            style="t.text.secondary",
            no_wrap=True,
        )

    use_single_row = False
    left_budget = width - cell_len(right_str) - 2
    if width >= 52:
        if suffix is not None:
            use_single_row = (cell_len(prefix) + 8 + cell_len(suffix)) <= left_budget
        else:
            use_single_row = left_budget >= 24

    if use_single_row:
        grid = Table.grid(expand=True)
        grid.add_column(justify="left", ratio=1, no_wrap=True)
        grid.add_column(justify="right", no_wrap=True)
        grid.add_row(_build_left(left_budget), right_text)
        return grid

    return Group(
        _build_left(max(16, width)),
        Align.right(right_text),
    )


def make_progress(timeout_seconds: int = SCAN_TIMEOUT_SECONDS):
    """Progress bar for the scanning screen."""
    limit = _format_mm_ss(timeout_seconds)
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

def history_table(
    records,
    selected_index=0,
    max_rows=None,
    compact=False,
    show_date=True,
):
    """Scan history table. `records` comes from storage.read_history()."""
    table = Table(
        expand=True,
        box=box.SIMPLE_HEAD,
        style="t.surface",
        header_style="t.label",
        border_style="t.border",
        row_styles=None,
    )
    if show_date:
        table.add_column("DATE & TIME", no_wrap=True)
    table.add_column(
        "DIRECTORY PATH",
        ratio=2,
        min_width=18,
        overflow="ellipsis",
        no_wrap=True,
    )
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
        cells = []
        if show_date:
            cells.append(
                Text(
                    ("▸ " if selected else "  ") + record["date"],
                    style="t.title" if selected else "t.text",
                )
            )
        else:
            cells.append(
                Text(
                    ("▸ " if selected else "  ") + record["directory"],
                    style="t.title" if selected else "t.text",
                    overflow="ellipsis",
                    no_wrap=True,
                )
            )
        if show_date:
            cells.append(Text(record["directory"], style="t.text"))
        cells.extend(
            [
                Text(record["status"], style=status_style),
                history_findings_text(record),
            ]
        )
        if not compact:
            cells.append(
                Text(format_duration(record["duration_seconds"]), style="t.muted")
            )
            cells.append(
                Text("Exported" if record.get("pdf_path") else "--", style="t.muted")
            )
        table.add_row(*cells, style="t.selected" if selected else None)
    if not records:
        table.add_row(
            Text("  No scans yet.", style="t.muted"),
            *[""] * (len(table.columns) - 1),
        )
    return table
