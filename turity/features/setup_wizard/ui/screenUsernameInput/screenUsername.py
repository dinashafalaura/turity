"""Screen 00a · Setup 1/5 — Input Username, built from shared UI parts."""

from __future__ import annotations

from pathlib import Path

from rich.align import Align
from rich.cells import cell_len
from rich.console import Console, Group
from rich.layout import Layout
from rich.text import Text

from turity.features.setup_wizard.logic.screenUsernameLogic.username_logic import (
    load_initial_state,
    validate_username,
)
from turity.shared.constants import TOTAL_SETUP_STEPS
from turity.shared.ui import components, keys, layout, theme

STEP = 1
HERO_TITLE = "WELCOME TO TURITY"
HERO_SUBTITLE = "Step 1 of 5 — Enter your username for scan history and PDF reports."
CARD_FOOTER_NOTE = "Saved with your settings when setup finishes"
INPUT_LABEL = "USERNAME"
INPUT_HINT = "↵ Enter"
BUTTON_TEXT = "Next"
BUTTON_KEY = "Enter"
FOOTER_HINTS = [
    ("Enter", "Continue"),
    ("Ctrl+C", "Exit Setup"),
]


def build_screen(
    username_value: str,
    error: str | None = None,
    *,
    focused: bool = True,
    width: int = 100,
    height: int | None = None,
    theme_key: str = theme.DEFAULT_THEME,
) -> Layout:
    """Build the full `00a · Setup 1/5 — Input Username` Rich Layout."""
    del theme_key  # styles come from the Console theme
    card_width = min(84, max(40, width - 4))
    compact_height = height is not None and height <= 22
    medium_height = height is not None and 22 < height <= 25
    # card padding (2*2) + borders (2) + input padding/border (4) + "> " and caret (4) + gaps
    max_value_width = max(8, card_width - 16 - cell_len(INPUT_HINT))

    hero = components.doto_title(
        HERO_TITLE,
        HERO_SUBTITLE,
        max_width=max(20, width - 4),
        mode="plain" if compact_height else "auto",
        trailing_blank=not (compact_height or medium_height),
    )

    card_items: list[object] = [
        components.input_field(
            username_value,
            heading=INPUT_LABEL,
            hint=INPUT_HINT,
            focused=focused,
            error=bool(error),
            max_width=max_value_width,
        )
    ]
    if error:
        card_items.append(components.banner(error, tone="error", flat=True))
    elif not compact_height:
        card_items.append(Text(""))
    card_items.append(
        components.button_row(
            [components.button(BUTTON_TEXT, BUTTON_KEY, primary=True, compact=True)],
            note=CARD_FOOTER_NOTE,
        )
    )

    card = components.card(
        *card_items,
        width=card_width,
        padding=(0, 2) if (compact_height or medium_height) else (1, 2),
    )
    return layout.wizard_screen(
        Group(hero, Align.center(card)),
        step=STEP,
        total=TOTAL_SETUP_STEPS,
        hints=FOOTER_HINTS,
        center_body=True,
        width=width,
        height=height,
    )


def run_screen_username(
    console: Console | None = None,
    config_path: Path | None = None,
    initial_username: str | None = None,
    key_reader=None,
) -> str | None:
    """Run interactive Setup 1/5 and return the validated username.

    Submitting an empty field returns a random default name. Returns ``None``
    on Ctrl+C or EOF.
    """
    try:
        loaded_username, theme_key = load_initial_state(config_path=config_path)
        value = (
            str(initial_username) if initial_username is not None else loaded_username
        )

        if console is None:
            console = theme.make_console(theme_key)
        else:
            theme.ensure_console_theme(console, theme_key)

        key_mode = key_reader is not None or keys.is_tty()
        error: str | None = None

        while True:
            layout.show(
                console,
                build_screen(
                    value,
                    error=error,
                    width=console.width,
                    height=console.height,
                    theme_key=theme_key,
                ),
            )

            if key_mode:
                pressed = keys.read_key(key_reader, lowercase=False)
                if pressed == keys.BACKSPACE:
                    value, error = value[:-1], None
                    continue
                if pressed == keys.CTRL_U:
                    value, error = "", None
                    continue
                if len(pressed) == 1:
                    value, error = value + pressed, None
                    continue
                if pressed != keys.ENTER:
                    continue
            else:
                value = keys.read_line()

            ok, cleaned, validation_error = validate_username(value)
            if ok:
                return cleaned
            error = validation_error
    except (KeyboardInterrupt, EOFError):
        return None


def main() -> int:
    """CLI entrypoint for Setup 1/5 — Input Username."""
    try:
        result = run_screen_username()
    except KeyboardInterrupt:
        return 130
    return 0 if result is not None else 130


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
