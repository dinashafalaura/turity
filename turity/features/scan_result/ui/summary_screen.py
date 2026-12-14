"""Scan Result summary screen rendering and interactive controller."""

from __future__ import annotations

from collections.abc import Callable

from rich.console import Console, Group
from rich.layout import Layout
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from turity.features.scan_result.logic import (
    ScanSummary,
    build_breakdown_rows,
)
from turity.shared.ui import components as c
from turity.shared.ui import keys, layout

SUMMARY_HINTS = [
    ("Enter / Esc", "Back to Homepage"),
    ("Ctrl+C", "Back"),
]


def format_duration_value(
    duration: int | float | str | None,
) -> str | None:
    """Reuse shared components.format_duration when duration is numeric."""
    if duration is None or isinstance(duration, bool):
        return None
    if isinstance(duration, (int, float)):
        return c.format_duration(duration)
    cleaned = str(duration).strip()
    if not cleaned:
        return None
    if cleaned.isdigit():
        return c.format_duration(int(cleaned))
    return cleaned


def is_empty_summary(summary: ScanSummary | None) -> bool:
    """Return whether the supplied summary contains no scan values."""
    return summary is None or (
        summary.total_files == 0
        and (summary.total_functions or 0) == 0
        and (summary.total_variables or 0) == 0
        and (summary.total_findings or 0) == 0
        and summary.language_count == 0
        and not summary.languages_breakdown
    )


def build_summary_items(summary: ScanSummary) -> list[dict[str, object]]:
    """Build selectable display rows for available metrics and language rows."""
    items: list[dict[str, object]] = [
        {
            "kind": "metric",
            "tag": "FILE",
            "label": "Total files",
            "value": str(summary.total_files),
        }
    ]
    if summary.total_functions is not None:
        items.append(
            {
                "kind": "metric",
                "tag": "FUNC",
                "label": "Number of functions",
                "value": str(summary.total_functions),
            }
        )
    if summary.total_variables is not None:
        items.append(
            {
                "kind": "metric",
                "tag": "VAR",
                "label": "Number of variables",
                "value": str(summary.total_variables),
            }
        )
    if summary.total_findings is not None:
        items.append(
            {
                "kind": "metric",
                "tag": "VULN",
                "label": "Total findings",
                "value": str(summary.total_findings),
            }
        )
    items.append(
        {
            "kind": "metric",
            "tag": "LANG",
            "label": "Language variety",
            "value": str(summary.language_count),
        }
    )
    for language, tag, files in build_breakdown_rows(summary.languages_breakdown):
        items.append(
            {
                "kind": "language",
                "tag": tag,
                "label": language,
                "value": str(files),
                "language": language,
                "files": files,
            }
        )
    return items


def _card_dimensions(width: int, height: int) -> tuple[int, tuple[int, int], int, bool]:
    compact_w = width < 70
    if compact_w:
        card_width = max(1, min(70, width - 4))
    else:
        card_width = max(1, min(72, width - 6, max(56, int(width * 0.72))))
    compact = (height <= 24) or compact_w
    padding = (0, 2) if compact else (1, 3)
    inner_width = max(16, card_width - 2 - (padding[1] * 2))
    return card_width, padding, inner_width, compact


def _item_card(
    item: dict[str, object],
    *,
    compact: bool,
) -> Panel:
    """Render one countable metric or language entry inside its own card."""
    tag_text = Text(f" {str(item['tag']):<4} ", style="t.key")
    value_text = Text(str(item["value"]), style="bold t.text")
    if compact:
        row = Table.grid(expand=True, padding=(0, 1))
        row.add_column(width=6, no_wrap=True)
        row.add_column(ratio=1, no_wrap=True)
        row.add_column(justify="right", no_wrap=True)
        row.add_row(
            tag_text,
            Text(
                str(item["label"]),
                style="t.text",
                overflow="ellipsis",
                no_wrap=True,
            ),
            value_text,
        )
        return c.card(row, padding=(0, 1))

    label_text = Text(
        str(item["label"]),
        style="t.muted",
        overflow="ellipsis",
        no_wrap=True,
    )
    bottom = Table.grid(expand=True)
    bottom.add_column(justify="left", ratio=1, no_wrap=True)
    bottom.add_column(justify="right", no_wrap=True)
    bottom.add_row(label_text, value_text)
    return c.card(tag_text, bottom, padding=(0, 2))


def _card_grid(
    items: list[dict[str, object]],
    *,
    columns: int = 2,
    compact: bool = False,
) -> Table:
    """Arrange individual item cards in an evenly spaced grid."""
    grid = Table.grid(expand=True, padding=(0, 1))
    for _ in range(columns):
        grid.add_column(ratio=1)
    for start in range(0, len(items), columns):
        chunk = items[start : start + columns]
        row_cells: list[object] = [
            _item_card(item, compact=compact) for item in chunk
        ]
        while len(row_cells) < columns:
            row_cells.append(Text(""))
        grid.add_row(*row_cells)
    return grid


def _summary_rows(
    items: list[dict[str, object]],
    selected_index: int,
    max_rows: int,
) -> list[Table]:
    """Build selectable metric/language rows using ``scroll_window``."""
    start, end = c.scroll_window(selected_index, len(items), max_rows)
    visible_items = items[start:end]
    rows: list[Table] = []
    for offset, item in enumerate(visible_items):
        item_index = start + offset
        selected = item_index == selected_index
        row = Table.grid(expand=True, padding=(0, 1))
        row.add_column(width=1)
        row.add_column(width=6)
        row.add_column(ratio=1, no_wrap=True)
        row.add_column(justify="right", no_wrap=True)
        row.add_column(width=1)

        left_marker = Text("▸" if selected else "", style="t.accent")
        right_marker = Text("◂" if selected else "", style="t.accent")
        tag_badge = Text(
            f" {str(item['tag']):<4} ",
            style="t.info" if selected else "t.key",
        )
        label_text = Text(
            str(item["label"]),
            style="t.title" if selected else "t.text",
            overflow="ellipsis",
        )
        value_text = Text(
            str(item["value"]),
            style="t.info" if selected else "t.muted",
        )
        row.add_row(
            left_marker,
            tag_badge,
            label_text,
            value_text,
            right_marker,
            style="t.selected" if selected else None,
        )
        rows.append(row)
    return rows


def summary_list_panel(
    items: list[dict[str, object]],
    selected_index: int,
    max_rows: int,
) -> Panel:
    """Build the SCAN SUMMARY selectable list panel using ``scroll_window``."""
    rows = _summary_rows(items, selected_index, max_rows)
    return c.card(*rows, heading="SCAN SUMMARY")


def status_line(
    scan_id: str | None,
    duration: int | float | str | None,
) -> Text | None:
    """Format the saved-history status when scan ID and duration are available."""
    duration_text = format_duration_value(duration)
    if not scan_id or not duration_text:
        return None
    return Text(
        f"Scan #{scan_id} completed in {duration_text} · Saved to History",
        style="t.muted",
    )


def action_row(
    status: Text | None = None,
    *,
    compact: bool = False,
) -> Table:
    """Build the summary return action using shared buttons and optional status note."""
    return c.button_row(
        [c.button("Done", "Enter", primary=True, compact=compact)],
        note=status.plain if status is not None else None,
    )


def summary_frame(
    console: Console,
    summary: ScanSummary | None,
    project_path: str,
    scan_id: str | None = None,
    duration: int | float | str | None = None,
    selected_index: int = 0,
) -> Layout:
    """Build the spacious, centered scan summary screen layout."""
    from rich.align import Align
    from rich.rule import Rule

    width = console.width
    height = console.height
    card_width, padding, inner_width, compact = _card_dimensions(width, height)
    compact_w = width < 96
    empty = summary is None or is_empty_summary(summary)
    duration_text = None if empty else format_duration_value(duration)
    status = None if empty else status_line(scan_id, duration)

    header_details: list[str] = [project_path]
    if not compact_w:
        if scan_id and duration_text:
            header_details.append(f"Scan #{scan_id} ({duration_text})")
        elif scan_id:
            header_details.append(f"Scan #{scan_id}")
        elif duration_text:
            header_details.append(duration_text)

    stage_items: list[object] = [
        c.section_header(
            Text("SCAN SUMMARY", style="t.title"),
            None if empty else c.badge("DONE"),
        ),
    ]
    if not compact:
        stage_items.append(
            Text(
                c.middle_truncate(project_path, inner_width),
                style="t.muted",
                no_wrap=True,
            )
        )
        stage_items.append(Rule(style="t.border.subtle", characters="─"))

    if empty or summary is None:
        empty_panel = c.card(
            Text(""),
            c.empty_state("No scan summary is available."),
            Text(""),
            action_row(compact=compact),
            width=card_width,
            padding=padding,
        )
        stage_items = [empty_panel]
    else:
        items = build_summary_items(summary)
        metric_items = [it for it in items if it.get("kind") == "metric"]
        lang_items = [it for it in items if it.get("kind") == "language"]

        stage_items.append(
            _card_grid(metric_items, columns=2, compact=compact)
        )

        if lang_items:
            if not compact:
                stage_items.append(c.label("FILES BY LANGUAGE"))
            max_lang_rows = 2 if compact else max(2, (height - 20) // 4)
            cols = 2
            max_lang_cards = max_lang_rows * cols
            stage_items.append(
                _card_grid(
                    lang_items[:max_lang_cards],
                    columns=cols,
                    compact=compact,
                )
            )

        if not compact:
            stage_items.append(Rule(style="t.border.subtle", characters="─"))
        if status is not None:
            stage_items.append(
                Text(
                    c.middle_truncate(status.plain, card_width - 2),
                    style="t.muted",
                    no_wrap=True,
                )
            )
        stage_items.append(action_row(compact=compact))

    container = Table.grid(expand=False)
    container.add_column(width=card_width)
    for item in stage_items:
        container.add_row(item)

    footer_right = "" if width < 105 else layout.FOOTER_RIGHT
    return layout.main_screen(
        Align.center(container),
        *header_details,
        hints=SUMMARY_HINTS,
        center_body=True,
        footer_right=footer_right,
        width=width,
        height=height,
    )


def show_summary_screen(
    console: Console,
    summary: ScanSummary | None,
    project_path: str,
    scan_id: str | None = None,
    duration: int | float | str | None = None,
    selected_index: int = 0,
) -> None:
    """Draw the scan summary screen and its return action."""
    frame = summary_frame(
        console,
        summary,
        project_path,
        scan_id,
        duration,
        selected_index,
    )
    layout.show(console, frame)


def run_summary_screen(
    console: Console,
    summary: ScanSummary | None,
    project_path: str,
    scan_id: str | None = None,
    duration: int | float | str | None = None,
    *,
    key_reader: Callable[[], str] | None = None,
) -> None:
    """Run the summary screen until the user returns to the Homepage."""
    frame = summary_frame(
        console,
        summary,
        project_path,
        scan_id,
        duration,
    )
    layout.show(console, frame)

    while True:
        try:
            pressed = keys.read_key(key_reader)
        except KeyboardInterrupt:
            return

        if pressed in (keys.ENTER, "d", keys.ESC):
            return
