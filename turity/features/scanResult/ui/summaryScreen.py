"""Materials 3, 7, 9, 14: render supplied scan values and handle screen actions."""

from rich.console import Console, Group
from rich.layout import Layout
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from turity.features.scanResult.logic import (
    ScanSummary,
    buildBreakdownRows,
)
from turity.shared.ui import components as c
from turity.shared.ui import keys, layout


def formatDurationValue(
    duration: int | float | str | None,
) -> str | None:
    """Reuse shared components.format_duration when duration is numeric."""
    if duration is None or isinstance(duration, bool):
        return None
    if isinstance(duration, (int, float)):
        return c.format_duration(duration)
    cleanedDuration = str(duration).strip()
    if not cleanedDuration:
        return None
    if cleanedDuration.isdigit():
        return c.format_duration(int(cleanedDuration))
    return cleanedDuration


def isEmptySummary(summary: ScanSummary | None) -> bool:
    """Return whether the supplied summary contains no scan values."""
    return summary is None or (
        summary.totalFiles == 0
        and summary.totalFunctions == 0
        and summary.totalVariables == 0
        and summary.languageCount == 0
        and not summary.languagesBreakdown
    )


def buildSummaryItems(summary: ScanSummary) -> list[dict[str, object]]:
    """Build selectable display rows for metrics and supplied language rows."""
    items: list[dict[str, object]] = [
        {
            "kind": "metric",
            "tag": "FILE",
            "label": "Total files",
            "value": str(summary.totalFiles),
            "description": "Total files included in the supplied scan summary.",
        },
        {
            "kind": "metric",
            "tag": "FUNC",
            "label": "Number of functions",
            "value": str(summary.totalFunctions),
            "description": "Total functions reported by the upstream counting module.",
        },
        {
            "kind": "metric",
            "tag": "VAR",
            "label": "Number of variables",
            "value": str(summary.totalVariables),
            "description": "Total variables reported by the upstream counting module.",
        },
        {
            "kind": "metric",
            "tag": "LANG",
            "label": "Language variety",
            "value": str(summary.languageCount),
            "description": "Language variety count supplied directly by the scan summary.",
        },
    ]
    for language, tag, files in buildBreakdownRows(summary.languagesBreakdown):
        items.append(
            {
                "kind": "language",
                "tag": tag,
                "label": language,
                "value": str(files),
                "language": language,
                "files": files,
                "description": f"Supplied file breakdown entry for {language}.",
            }
        )
    return items


def summaryListPanel(
    items: list[dict[str, object]],
    selectedIndex: int,
    maxRows: int,
) -> Panel:
    """Build the left SCAN SUMMARY selectable list panel using scroll_window."""
    start, end = c.scroll_window(selectedIndex, len(items), maxRows)
    visibleItems = items[start:end]
    rows = []
    for offset, item in enumerate(visibleItems):
        itemIndex = start + offset
        selected = itemIndex == selectedIndex
        row = Table.grid(expand=True, padding=(0, 1))
        row.add_column(width=1)
        row.add_column(width=6)
        row.add_column(ratio=1, no_wrap=True)
        row.add_column(justify="right", no_wrap=True)
        row.add_column(width=1)

        leftMarker = Text("▸" if selected else "", style="t.accent")
        rightMarker = Text("◂" if selected else "", style="t.accent")
        tagBadge = Text(
            f" {str(item['tag']):<4} ",
            style="t.info" if selected else "t.key",
        )
        labelText = Text(
            str(item["label"]),
            style="t.title" if selected else "t.text",
            overflow="ellipsis",
        )
        valueText = Text(
            str(item["value"]),
            style="t.info" if selected else "t.muted",
        )
        row.add_row(
            leftMarker,
            tagBadge,
            labelText,
            valueText,
            rightMarker,
            style="t.selected" if selected else None,
        )
        rows.append(row)
    return c.card(*rows, heading="SCAN SUMMARY")


def statusLine(
    scanId: str | None,
    duration: int | float | str | None,
) -> Text | None:
    """Format the saved-history status only when both values are available."""
    durationText = formatDurationValue(duration)
    if not scanId or not durationText:
        return None
    return Text(
        f"Scan #{scanId} completed in {durationText} · Saved to History [H]",
        style="t.muted",
    )


def actionRow(status: Text | None = None) -> Table:
    """Build the summary actions using shared buttons and optional status note."""
    return c.button_row(
        [
            c.button("Export", "E", primary=True),
            c.button("Done", "Enter"),
        ],
        note=status.plain if status is not None else None,
    )


def exportedOverlay(
    console: Console,
    savedPath: str,
    scanId: str,
    pageFormat: str,
    findingCount: int,
    checksum: str,
    errorMessage: str | None = None,
    backgroundFrame=None,
) -> None:
    """Draw the report-exported overlay from supplied placeholder values."""
    exitCode = Text("EXIT CODE 0", style="t.info")
    # Style only the E key as a badge while keeping spaces and other words muted.
    pathHint = Text("Press ", style="t.muted")
    pathHint.append("E", style="t.button.primary")
    pathHint.append(" to select path", style="t.muted")
    location = c.card(
        Text(savedPath, style="bold t.info"),
        Text(
            f"Format: {pageFormat} \u00b7 {findingCount} Findings \u00b7 SHA-256: {checksum}",
            style="t.muted",
        ),
        pathHint,
        heading="SAVED A4 PDF LOCATION",
    )
    body = [location]
    if errorMessage is not None:
        body.append(c.banner(errorMessage, tone="error"))
    body.append(Text(""))
    body.append(
        Text(
            f"Scan #{scanId} has been committed to ~/.turity/history.db. "
            "You can reopen this report anytime from [H] History.",
            style="t.text",
        )
    )
    popup = c.modal(
        "\u2713 PDF REPORT EXPORTED",
        *body,
        tag=exitCode,
        buttons=[c.button("Close", "Esc"), c.button("Done", "Enter", primary=True)],
        width=min(100, max(40, console.width - 4)),
    )
    if backgroundFrame is None:
        frame = layout.modal_screen(
            popup,
            hints=[("E", "Open folder"), ("Esc", "Close"), ("Enter", "Done")],
        )
    else:
        from turity.features.scanResult.reportResult.exportLocationModal import (
            centeredPopup,
        )

        frame = centeredPopup(backgroundFrame, popup)
    layout.show(console, frame)


def runExportedOverlay(
    console: Console,
    savedPath: str,
    scanId: str,
    backgroundFrame=None,
) -> None:
    """Handle the exported overlay actions until it closes."""
    from turity.features.scanResult.reportResult import chooseExportPath

    errorMessage = None
    while True:
        exportedOverlay(
            console,
            savedPath,
            scanId,
            "A4 Portrait (4 Pages)",
            18,
            "9a4e1c8b...7b2c",
            errorMessage,
            backgroundFrame,
        )
        errorMessage = None
        pressed = keys.read_key()
        if pressed in (keys.ESC, keys.ENTER):
            return
        if pressed == "e":
            selectedPath, errorMessage = chooseExportPath(scanId, savedPath)
            if selectedPath is not None:
                savedPath = selectedPath


def summaryFrame(
    console: Console,
    summary: ScanSummary | None,
    projectPath: str,
    scanId: str | None = None,
    duration: int | float | str | None = None,
    selectedIndex: int = 0,
) -> Layout:
    """Build the two-panel scan summary screen and its actions."""
    compact = console.width < 96
    empty = summary is None or isEmptySummary(summary)
    durationText = None if empty else formatDurationValue(duration)
    status = None if empty else statusLine(scanId, duration)

    headerDetails: list[str] = [projectPath]
    if not compact:
        if scanId and durationText:
            headerDetails.append(f"Scan #{scanId} ({durationText})")
        elif scanId:
            headerDetails.append(f"Scan #{scanId}")
        elif durationText:
            headerDetails.append(durationText)

    if empty or summary is None:
        bodyItems = [
            c.empty_state("No scan summary is available."),
            Text(""),
            actionRow(),
        ]
    else:
        items = buildSummaryItems(summary)
        clampedIndex = max(0, min(selectedIndex, len(items) - 1)) if items else 0
        maxRows = max(3, console.height - 18)
        bodyItems = [summaryListPanel(items, clampedIndex, maxRows)]
        if compact:
            if status is not None:
                bodyItems.append(status)
            bodyItems.append(actionRow())
        else:
            bodyItems.append(Text(""))
            bodyItems.append(actionRow(status))

    footerRight = "" if console.width < 105 else layout.FOOTER_RIGHT
    frame = layout.main_screen(
        Group(*bodyItems),
        *headerDetails,
        hints=[
            ("↑/↓", "Select"),
            ("E", "Export PDF"),
            ("Enter", "Done"),
            ("H", "History"),
            ("?", "Settings"),
        ],
        center_body=False,
        footer_right=footerRight,
    )
    return frame


def showSummaryScreen(
    console: Console,
    summary: ScanSummary | None,
    projectPath: str,
    scanId: str | None = None,
    duration: int | float | str | None = None,
    selectedIndex: int = 0,
) -> None:
    """Draw the two-panel scan summary screen and its actions."""
    frame = summaryFrame(
        console,
        summary,
        projectPath,
        scanId,
        duration,
        selectedIndex,
    )
    layout.show(console, frame)


def runSummaryScreen(
    console: Console,
    summary: ScanSummary | None,
    projectPath: str,
    scanId: str | None = None,
    duration: int | float | str | None = None,
) -> str | None:
    """Run the summary actions and return navigation shortcuts to the caller."""
    from turity.features.scanResult.reportResult import getDefaultExportPath

    selectedIndex = 0
    while True:
        itemCount = (
            0
            if summary is None or isEmptySummary(summary)
            else len(buildSummaryItems(summary))
        )
        if itemCount > 0:
            selectedIndex = max(0, min(selectedIndex, itemCount - 1))
        backgroundFrame = summaryFrame(
            console,
            summary,
            projectPath,
            scanId,
            duration,
            selectedIndex=selectedIndex,
        )
        layout.show(console, backgroundFrame)
        pressed = keys.read_key()
        if pressed in (keys.ENTER, "d", keys.ESC):
            return None
        if itemCount > 0 and pressed in (keys.UP, keys.DOWN, "k", "j"):
            direction = keys.UP if pressed in (keys.UP, "k") else keys.DOWN
            selectedIndex = keys.move_selection_vertical(
                direction,
                selectedIndex,
                itemCount,
            )
            continue
        if pressed == "e":
            savedPath, errorMessage = getDefaultExportPath(scanId)
            if savedPath is None:
                if errorMessage is None:
                    continue
                from turity.features.scanResult.reportResult.exportLocationModal import (
                    centeredPopup,
                )

                popup = c.modal(
                    "PDF EXPORT ERROR",
                    c.banner(
                        errorMessage or "The destination path could not be validated.",
                        tone="error",
                    ),
                    buttons=[c.button("Close", "Enter", primary=True)],
                    width=min(80, max(40, console.width - 4)),
                )
                layout.show(console, centeredPopup(backgroundFrame, popup))
                keys.read_key()
                continue
            runExportedOverlay(
                console,
                savedPath,
                scanId or "TR-2026-041",
                backgroundFrame,
            )
        elif pressed == "h":
            return "history"
        elif pressed == "?":
            return "settings"
