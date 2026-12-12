"""Materials 3, 7, 9, 14: collect and validate a PDF destination only."""

import os
import tempfile
from unittest.mock import patch

from rich import box
from rich.console import Console, ConsoleOptions, Group, RenderResult
from rich.panel import Panel
from rich.segment import Segment
from rich.style import Style
from rich.text import Text
from rich.theme import Theme

from turity.shared import database
from turity.shared.ui import components as c, keys, layout, theme


class CenteredPopup:
    """Render a solid popup over a locally dimmed background screen."""

    def __init__(self, background, popup) -> None:
        self.background = background
        self.popup = popup

    def splitSegments(self, segments, cutPosition: int):
        before = []
        after = []
        currentPosition = 0
        for segment in segments:
            segmentWidth = segment.cell_length
            if segment.control:
                (before if currentPosition < cutPosition else after).append(segment)
                continue
            segmentEnd = currentPosition + segmentWidth
            if segmentEnd <= cutPosition:
                before.append(segment)
            elif currentPosition >= cutPosition:
                after.append(segment)
            else:
                beforeSegment, afterSegment = segment.split_cells(
                    cutPosition - currentPosition
                )
                before.append(beforeSegment)
                after.append(afterSegment)
            currentPosition = segmentEnd
        return before, after

    def __rich_console__(self, console: Console, options: ConsoleOptions) -> RenderResult:
        width = options.max_width
        height = options.height or console.height
        frameOptions = options.update(width=width, height=height)
        mutedStyle = console.get_style("t.muted")
        faintStyle = console.get_style("t.faint")
        screenStyle = console.get_style("t.screen")
        dimScreenStyle = Style(color=faintStyle.color, bgcolor=screenStyle.bgcolor)
        dimStyles = {
            "t.screen": dimScreenStyle,
            "t.text": mutedStyle,
            "t.title": mutedStyle,
            "t.info": faintStyle,
            "t.ok": faintStyle,
            "t.accent": faintStyle,
            "t.error": faintStyle,
            "t.key": faintStyle,
            "t.button": faintStyle,
            "t.button.primary": faintStyle,
            "t.button.disabled": faintStyle,
            "t.label": faintStyle,
            "t.input": mutedStyle,
            "t.muted": faintStyle,
            "t.faint": faintStyle,
            "t.border": faintStyle,
            "t.border.strong": faintStyle,
        }
        console.push_theme(Theme(dimStyles))
        try:
            backgroundLines = console.render_lines(
                self.background,
                frameOptions,
                pad=True,
            )
        finally:
            console.pop_theme()

        popupWidth = min(
            width,
            max(
                1,
                console.measure(
                    self.popup,
                    options=options.update(width=width),
                ).maximum,
            ),
        )
        popupOptions = options.update(width=popupWidth, height=None)
        popupLines = console.render_lines(self.popup, popupOptions, pad=True)
        bodyTop = min(3, height)
        bodyHeight = max(1, height - 6)
        popupHeight = len(popupLines)
        popupLeft = max(0, (width - popupWidth) // 2)
        popupTop = bodyTop + max(0, (bodyHeight - popupHeight) // 2)
        popupTop = min(popupTop, max(0, height - popupHeight))

        for rowIndex in range(height):
            popupRow = rowIndex - popupTop
            if 0 <= popupRow < popupHeight:
                baseLine = list(backgroundLines[rowIndex])
                lineWidth = sum(segment.cell_length for segment in baseLine)
                if lineWidth < width:
                    baseLine.append(Segment(" " * (width - lineWidth)))
                leftSegments, remainder = self.splitSegments(baseLine, popupLeft)
                ignoredSegments, rightSegments = self.splitSegments(remainder, popupWidth)
                yield from leftSegments
                yield from popupLines[popupRow]
                yield from rightSegments
            else:
                yield from backgroundLines[rowIndex]
            yield Segment.line()


def centeredPopup(background, popup) -> CenteredPopup:
    """Create a centered popup with a dimmed screen behind it."""
    return CenteredPopup(background, popup)


def defaultFileName(scanId: str | None) -> str:
    """Return a scan-specific PDF name when a scan identifier is available."""
    return f"turity_{scanId}.pdf" if scanId else "turity_report.pdf"


def getDefaultExportPath(scanId: str | None) -> tuple[str | None, str | None]:
    """Validate the configured default PDF destination without creating it."""
    config = database.load_config()
    folder = str(config.get("pdf_export_dir") or "~/turity-reports")
    return validateExportPath(folder, defaultFileName(scanId))


def chooseExportPath(
    scanId: str | None,
    currentPath: str | None = None,
) -> tuple[str | None, str | None]:
    """Open a native Save As dialog and validate the selected PDF destination."""
    config = database.load_config()
    configuredFolder = str(config.get("pdf_export_dir") or "~/turity-reports")
    currentFolder = os.path.dirname(currentPath) if currentPath else ""
    initialFileName = (
        os.path.basename(currentPath)
        if currentPath
        else defaultFileName(scanId)
    )
    expandedCurrentFolder = os.path.expanduser(currentFolder)
    expandedConfiguredFolder = os.path.expanduser(configuredFolder)
    if currentFolder and os.path.isdir(expandedCurrentFolder):
        initialFolder = expandedCurrentFolder
    elif os.path.isdir(expandedConfiguredFolder):
        initialFolder = expandedConfiguredFolder
    else:
        initialFolder = os.path.expanduser("~")

    try:
        import tkinter as tk
        from tkinter import filedialog

        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        try:
            selectedPath = filedialog.asksaveasfilename(
                parent=root,
                title="Select PDF export location",
                initialdir=initialFolder,
                initialfile=initialFileName,
                defaultextension=".pdf",
                filetypes=[("PDF files", "*.pdf")],
            )
        finally:
            root.destroy()
    except Exception as error:
        return None, f"Could not open the file location dialog: {error}"

    if not selectedPath:
        return None, None
    return validateExportPath(
        os.path.dirname(selectedPath),
        os.path.basename(selectedPath),
    )


def validateExportPath(
    folder: str,
    fileName: str,
) -> tuple[str | None, str | None]:
    """Validate a destination without creating a folder or file."""
    expandedFolder = os.path.expanduser(folder.strip())
    normalizedName = fileName.strip()
    if not normalizedName:
        return None, "Enter a file name."
    if not normalizedName.lower().endswith(".pdf"):
        normalizedName = f"{normalizedName}.pdf"
    if os.path.isfile(expandedFolder):
        return None, "The selected folder path is a file."
    return os.path.normpath(os.path.join(expandedFolder, normalizedName)), None


def folderNotice(folder: str) -> str | None:
    """Describe a destination folder that will need to be created later."""
    expandedFolder = os.path.expanduser(folder.strip())
    if not os.path.isdir(expandedFolder) and not os.path.isfile(expandedFolder):
        return "This folder does not exist yet; it will be created later."
    return None


def locationModal(
    folder: str,
    fileName: str,
    readyToConfirm: bool,
    errorMessage: str | None,
    width: int = 80,
    compact: bool = False,
) -> Panel:
    """Build the folder and file-name input modal."""
    body = [
        c.input_field(
            folder,
            heading="EXPORT FOLDER",
            hint="" if compact else "Enter a new value or keep the current folder",
        ),
        c.input_field(
            fileName,
            heading="PDF FILE NAME",
            hint="" if compact else "The .pdf extension is added when needed",
        ),
    ]
    notice = folderNotice(folder)
    if notice is not None:
        body.append(c.banner(notice, tone="warning"))
    if errorMessage is not None:
        body.append(c.banner(errorMessage, tone="error"))
    if readyToConfirm:
        buttons = [
            c.button("Edit", "E"),
            c.button("Cancel", "Esc"),
            c.button("Confirm", "Enter", primary=True),
        ]
    else:
        buttons = [
            c.button("Cancel", "Esc"),
            c.button("Edit fields", "Enter", primary=True),
        ]
    if compact:
        items = [
            Text("PDF EXPORT LOCATION", style="t.title"),
            Text(""),
            *body,
            Text(""),
            c.button_row(buttons),
        ]
        return Panel(
            Group(*items),
            box=box.HEAVY,
            style="t.surface",
            border_style="t.border.strong",
            padding=(0, 1),
            width=width,
        )
    return c.modal("PDF EXPORT LOCATION", *body, buttons=buttons, width=width)


def showLocationModal(
    console: Console,
    folder: str,
    fileName: str,
    readyToConfirm: bool,
    errorMessage: str | None,
    backgroundFrame=None,
) -> None:
    """Render the location picker modal."""
    hints = [("Esc", "Cancel")]
    hints.append(("Enter", "Confirm" if readyToConfirm else "Edit fields"))
    if readyToConfirm:
        hints.append(("E", "Edit"))
    compact = console.height <= 26 or console.width < 90
    popupWidth = min(80, max(52, console.width - 16))
    popup = locationModal(
        folder,
        fileName,
        readyToConfirm,
        errorMessage,
        width=popupWidth,
        compact=compact,
    )
    frame = (
        layout.modal_screen(popup, hints=hints)
        if backgroundFrame is None
        else centeredPopup(backgroundFrame, popup)
    )
    layout.show(console, frame)


def chooseExportLocation(
    console: Console,
    scanId: str | None = None,
    backgroundFrame=None,
) -> str | None:
    """Return a confirmed PDF path, or None when the user cancels."""
    config = database.load_config()
    folder = str(config.get("pdf_export_dir") or "~/turity-reports")
    fileName = defaultFileName(scanId)
    readyToConfirm = False
    errorMessage: str | None = None

    while True:
        showLocationModal(
            console,
            folder,
            fileName,
            readyToConfirm,
            errorMessage,
            backgroundFrame,
        )
        pressed = keys.read_key()
        if pressed == keys.ESC:
            return None
        if readyToConfirm and pressed == "e":
            readyToConfirm = False
            continue
        if pressed != keys.ENTER:
            continue
        if not readyToConfirm:
            enteredFolder = keys.ask_text(
                console,
                f"Export folder [{folder}] (blank keeps current): ",
            )
            if enteredFolder:
                folder = enteredFolder
            fileName = keys.ask_text(console, f"PDF file name [{fileName}]: ")
            readyToConfirm = True
            errorMessage = None
            continue

        path, error = validateExportPath(folder, fileName)
        if error is not None:
            errorMessage = error
            readyToConfirm = False
            continue
        if path is None:
            errorMessage = "The destination path could not be validated."
            readyToConfirm = False
            continue
        return path


def runSelfCheck() -> None:
    """Verify export path validation and cancel flow without creating folders."""
    with tempfile.TemporaryDirectory() as tempDir:
        nonExistentFolder = os.path.join(tempDir, "nested", "reports")
        resolvedPath, errorMessage = validateExportPath(nonExistentFolder, "summary")
        assert errorMessage is None, "Non-existent folder should be allowed during validation."
        assert resolvedPath == os.path.normpath(os.path.join(nonExistentFolder, "summary.pdf")), (
            "Extension .pdf should be appended automatically."
        )
        assert not os.path.exists(nonExistentFolder), "Validation must not create folders."

        tildePath, tildeError = validateExportPath("~/turity-reports", "audit")
        assert tildeError is None, "Tilde folder path should validate cleanly."
        assert tildePath is not None and not tildePath.startswith("~"), "Tilde ~ must be expanded."
        assert tildePath.endswith("audit.pdf"), "Extension .pdf should be appended for tilde path."

        existingFile = os.path.join(tempDir, "existing_file.txt")
        with open(existingFile, "w", encoding="utf-8") as handle:
            handle.write("placeholder")
        rejectedPath, fileError = validateExportPath(existingFile, "report.pdf")
        assert rejectedPath is None and fileError is not None, (
            "Folder path pointing to an existing file must be rejected."
        )

        styles = Theme(theme.build_styles(theme.DEFAULT_THEME))
        console = Console(width=100, height=34, theme=styles, record=True)
        with (
            patch("turity.shared.database.load_config", return_value={"pdf_export_dir": nonExistentFolder}),
            patch.object(keys, "read_key", return_value=keys.ESC),
        ):
            cancelResult = chooseExportLocation(console, "TR-041")
        assert cancelResult is None, "Canceling with Esc must return None."
        assert not os.path.exists(nonExistentFolder), "Cancel must not create any folder."


if __name__ == "__main__":
    runSelfCheck()
    print("reportResult.export_location self-check passed.")
