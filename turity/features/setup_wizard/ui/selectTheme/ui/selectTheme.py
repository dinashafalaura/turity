"""Screen 00d · Setup 4/5 — Choose Terminal Theme."""

from __future__ import annotations

from typing import Callable

from rich.align import Align
from rich.console import Console, Group
from rich.errors import MissingStyle
from rich.layout import Layout
from rich.theme import Theme

from turity.features.setup_wizard.ui.selectTheme import database
from turity.shared.constants import THEMES, TOTAL_SETUP_STEPS
from turity.shared.ui import components as c
from turity.shared.ui import keys, layout, theme

STEP = 4
HERO_TITLE = "CHOOSE TERMINAL THEME"
HERO_SUBTITLE = (
    "Pick the visual palette for Turity TUI. You can switch anytime in [?] Settings."
)
THEME_NOTE = "Matches Turity Color Style modes (Dark / Light / Inverted)"
FOOTER_HINTS = [
    ("←/→", "Select Theme"),
    ("Enter", "Apply & Continue"),
    ("Esc", "Back"),
]


def _ensure_console_theme(console: Console, theme_key: str) -> None:
    """Ensure shared `t.*` styles exist on caller-provided Consoles."""
    try:
        console.get_style("t.screen")
    except MissingStyle:
        console.push_theme(Theme(theme.build_styles(theme_key)))


def build_select_theme_screen(
    selected_theme_key: str = theme.DEFAULT_THEME,
    *,
    width: int = 100,
    height: int = 34,
    compact: bool | None = None,
) -> Layout:
    """Build the full `00d · Setup 4/5 — Choose Theme` Rich Layout."""
    resolved = theme.resolve_theme_key(selected_theme_key)
    compact_grid = (width < 100 or height < 32) if compact is None else compact
    compact_height = height <= 24

    hero = c.doto_title(
        HERO_TITLE,
        HERO_SUBTITLE,
        max_width=max(20, width - 4),
        mode="plain" if compact_height else "auto",
        trailing_blank=False,
    )
    buttons = [
        c.button("Back", "Esc", compact=True),
        c.button("Apply Theme & Next", "Enter", primary=True, compact=True),
    ]
    note = None if width < 88 else THEME_NOTE
    selection_card = c.card(
        c.theme_grid(resolved, compact=compact_grid),
        c.button_row(buttons, note=note),
        width=min(112, max(44, width - 4)),
        padding=(0, 2),
    )

    body = Group(hero, Align.center(selection_card))
    return layout.wizard_screen(
        body,
        step=STEP,
        total=TOTAL_SETUP_STEPS,
        hints=FOOTER_HINTS,
        center_body=True,
        width=width,
        height=height,
    )


def run_select_theme(
    *,
    console: Console | None = None,
    key_reader: Callable[[], str] | None = None,
) -> str | None:
    """Run interactive Setup 4/5 (Choose Terminal Theme).

    Returns the selected theme display name (e.g. ``"Dark"``), or ``None``
    when the user presses ``Esc``, ``Ctrl+C``, or reaches EOF.
    """
    selected_theme_key = theme.resolve_theme_key(database.load_theme())
    theme_keys = list(theme.THEME_ORDER)
    selected_index = theme_keys.index(selected_theme_key)

    active_console = (
        theme.make_console(selected_theme_key) if console is None else console
    )
    _ensure_console_theme(active_console, selected_theme_key)

    try:
        while True:
            frame = build_select_theme_screen(
                selected_theme_key,
                width=active_console.width,
                height=active_console.height,
            )
            layout.show(active_console, frame)

            pressed = keys.read_key(key_reader)
            if pressed == keys.ESC:
                return None

            if pressed == keys.ENTER:
                selected_name = THEMES[selected_theme_key][0]
                database.save_theme(selected_name)
                return selected_name

            new_index = keys.move_grid_selection(
                selected_index,
                pressed,
                cols=2,
                total=len(theme_keys),
            )
            if new_index != selected_index:
                selected_index = new_index
                selected_theme_key = theme_keys[selected_index]
                if console is None:
                    active_console = theme.make_console(selected_theme_key)
                else:
                    active_console.push_theme(
                        Theme(theme.build_styles(selected_theme_key))
                    )
    except (KeyboardInterrupt, EOFError):
        return None


if __name__ == "__main__":  # pragma: no cover
    run_select_theme()
