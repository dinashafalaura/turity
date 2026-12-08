"""Theme selection screen for setup wizard step 4 of 5."""

from rich import box
from rich.console import Console, Group
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.theme import Theme

from turity.features.selectTheme import database
from turity.shared.constants import THEMES
from turity.shared.ui import components as c
from turity.shared.ui import keys, layout, theme

BORDER_COLOR = "#71717a"


def displayNameToThemeKey(displayName):
    for themeKey, themeInfo in THEMES.items():
        if themeInfo[0] == displayName:
            return themeKey
    return theme.DEFAULT_THEME


def moveThemeSelection(pressedKey, selectedIndex):
    row = selectedIndex // 2
    column = selectedIndex % 2

    if pressedKey == keys.LEFT:
        column = (column - 1) % 2
    elif pressedKey == keys.RIGHT:
        column = (column + 1) % 2
    elif pressedKey == keys.UP:
        row = (row - 1) % 2
    elif pressedKey == keys.DOWN:
        row = (row + 1) % 2

    return row * 2 + column


def createSelectThemeHeader(compact=False):
    stepLabel = "STEP 4 / 5" if compact else "FIRST-TIME SETUP  ·  STEP 4 / 5"
    left = Text(stepLabel, style="t.label")
    progress = layout.step_dots(4, 5)
    right = Text(" " * max(0, len(left.plain) - len(progress.plain)))
    right.append_text(progress)
    return layout.header(left, layout.brand(), right)


def createThemePreview(themeKey, selected=False, containerBackground=None):
    palette = theme.get_palette(themeKey)
    name, tag = THEMES[themeKey]
    if containerBackground is None:
        containerBackground = (
            palette["raised"] if selected else palette["surface"]
        )
    previewContent = Table.grid(expand=True, padding=0)
    previewContent.add_column(width=1)
    previewContent.add_column(ratio=1)
    previewContent.add_column(width=2, justify="right")
    previewContent.add_column(width=1)
    previewContent.add_row(
        "",
        Text("TURITY", style=f"bold {palette['text']}"),
        "",
        "",
    )
    previewContent.add_row(
        "",
        Text("> /workspace/app", style=f"{palette['text']} on {palette['bg']}"),
        Text("▀▀", style=f"{palette['accent']} on {palette['surface']}"),
        "",
    )
    previewContent.add_row(
        "",
        Text("[OK] Ready · 0 issues", style=palette["muted"]),
        "",
        "",
    )
    preview = Panel(
        previewContent,
        box=box.SQUARE,
        style=f"on {palette['surface']}",
        border_style=f"{BORDER_COLOR} on {containerBackground}",
        padding=(0, 0),
    )
    caption = c.section_header(
        Text(
            ("▸ " if selected else "  ") + name,
            style="t.title" if selected else "t.text",
        ),
        Text(tag, style="t.info" if selected else "t.faint"),
    )
    return Panel(
        Group(preview, caption),
        box=box.SQUARE,
        style="t.selected" if selected else "t.surface",
        border_style="t.border.strong" if selected else "t.border",
    )


def createThemeGrid(selectedThemeKey):
    keys = list(THEMES)
    containerPalette = theme.get_palette(selectedThemeKey)
    grid = Table.grid(expand=True, padding=(1, 1))
    grid.add_column(ratio=1)
    grid.add_column(ratio=1)
    for row in range(0, len(keys), 2):
        pair = keys[row : row + 2]
        grid.add_row(
            *[
                createThemePreview(
                    key,
                    key == selectedThemeKey,
                    (
                        containerPalette["raised"]
                        if key == selectedThemeKey
                        else containerPalette["surface"]
                    ),
                )
                for key in pair
            ]
        )
    return grid


def createThemeConsole(themeKey):
    styles = theme.build_styles(themeKey)
    styles["t.border"] = BORDER_COLOR
    styles["t.border.strong"] = BORDER_COLOR
    return Console(theme=Theme(styles), highlight=False)


def createSelectThemeScreen(selectedThemeKey, compact=False):
    screenTitle = c.title(
        "Choose Terminal Theme",
        "Pick the visual palette for Turity TUI. You can switch anytime in [?] Settings.",
    )
    buttons = [
        c.button("Back", "Esc"),
        c.button("Apply Theme & Next", "Enter", primary=True),
    ]
    buttonStyles = theme.build_styles(theme.DEFAULT_THEME)
    buttons[0].style = buttonStyles["t.button"]
    buttons[1].style = buttonStyles["t.button.primary"]

    if compact:
        selectedIndex = list(THEMES).index(selectedThemeKey)
        firstRowSelection = selectedIndex if selectedIndex < 2 else -1
        secondRowSelection = selectedIndex - 2 if selectedIndex >= 2 else -1
        selectionCard = c.card(
            c.choice_row(list(THEMES.values())[:2], firstRowSelection),
            c.choice_row(list(THEMES.values())[2:], secondRowSelection),
            c.button_row(buttons),
        )
    else:
        selectionCard = c.card(
            createThemeGrid(selectedThemeKey),
            c.button_row(
                buttons,
                note="Matches Turity Color Style modes (Dark / Light / Inverted)",
            ),
            width=112,
        )
    body = Group(screenTitle, selectionCard)

    return layout.screen(
        body,
        createSelectThemeHeader(compact=compact),
        layout.footer(
            [
                ("↑/↓/←/→", "Select"),
                ("Enter", "Apply Theme"),
                ("Esc", "Back"),
            ],
            right="" if compact else layout.WIZARD_FOOTER_RIGHT,
        ),
    )


def runSelectTheme():
    savedThemeName = database.load_theme()
    selectedThemeKey = displayNameToThemeKey(savedThemeName)
    selectedIndex = list(THEMES).index(selectedThemeKey)
    console = createThemeConsole(selectedThemeKey)

    while True:
        compact = console.width < 120 or console.height < 34
        screen = createSelectThemeScreen(selectedThemeKey, compact=compact)
        layout.show(console, screen)
        pressedKey = keys.read_key()

        if pressedKey == keys.ESC:
            return None

        if pressedKey == keys.ENTER:
            selectedThemeName = THEMES[selectedThemeKey][0]
            database.save_theme(selectedThemeName)
            return selectedThemeName

        newSelectedIndex = moveThemeSelection(pressedKey, selectedIndex)
        if newSelectedIndex != selectedIndex:
            selectedIndex = newSelectedIndex
            selectedThemeKey = list(THEMES)[selectedIndex]
            console = createThemeConsole(selectedThemeKey)
