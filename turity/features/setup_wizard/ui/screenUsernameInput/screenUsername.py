"""Screen 00a · Setup 1/5 — Input Username."""

from __future__ import annotations

import contextlib
from pathlib import Path
from typing import Callable

from rich.align import Align
from rich.console import Console, Group
from rich.errors import MissingStyle
from rich.layout import Layout
from rich.text import Text
from rich.theme import Theme

from turity.features.setup_wizard.logic.screenUsernameLogic.username_logic import (
    load_initial_state,
    save_username,
    validate_username,
)
from turity.shared.constants import TOTAL_SETUP_STEPS
from turity.shared.ui import components, keys, layout, theme

STEP = 1
HERO_TITLE = "WELCOME TO TURITY"
HERO_SUBTITLE = (
    "Step 1 of 5  —  Enter your username for scan history and PDF reports."
)
TOP_BAR_LEFT = "FIRST-TIME SETUP  ·  STEP 1 / 5"
CARD_FOOTER_NOTE = "Saved locally to configs.json (.strip() sanitized)"
BOTTOM_BAR_HINTS = [("Enter", "Continue"), ("Ctrl+C", "Exit Setup")]
BOTTOM_BAR_LEFT = "Enter Continue   ·   Ctrl+C Exit Setup"
INPUT_LABEL = "USERNAME"
INPUT_HINT = "↵ Enter"
BUTTON_TEXT = "Next"
BUTTON_KEY = "Enter"


def make_screen_console(
    theme_key: str = theme.DEFAULT_THEME, **console_kwargs
) -> Console:
    """Create a Rich Console themed for Setup 1/5."""
    return theme.make_console(theme_key, **console_kwargs)


def _ensure_console_theme(console: Console, theme_key: str) -> None:
    """Ensure shared `t.*` styles exist on caller-provided Consoles."""
    try:
        console.get_style("t.screen")
    except MissingStyle:
        console.push_theme(Theme(theme.build_styles(theme_key)))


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
    del theme_key  # Colors come from shared `t.*` styles on the active Console.
    compact_height = height is not None and height <= 22
    medium_height = height is not None and height <= 25
    card_width = min(84, max(40, width - 4))
    max_input_width = max(8, card_width - 22)

    hero = components.doto_title(
        HERO_TITLE,
        HERO_SUBTITLE,
        max_width=max(20, width - 4),
        mode="plain" if compact_height else "auto",
        trailing_blank=not medium_height,
    )
    prompt = components.input_field(
        username_value,
        heading=INPUT_LABEL,
        hint=INPUT_HINT,
        focused=focused,
        error=bool(error),
        max_width=max_input_width,
    )

    card_items: list[object] = [prompt]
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

    card_panel = components.card(
        *card_items,
        width=card_width,
        padding=(0, 2) if medium_height else (1, 2),
    )
    body = Group(hero, Align.center(card_panel))
    return layout.wizard_screen(
        body,
        step=STEP,
        total=TOTAL_SETUP_STEPS,
        hints=BOTTOM_BAR_HINTS,
        center_body=True,
        width=width,
        height=height,
    )


def run_screen_username(
    console: Console | None = None,
    config_path: Path | None = None,
    wizard_path: Path | None = None,
    initial_username: str | None = None,
    key_reader: Callable[[], str] | None = None,
) -> str | None:
    """Run interactive Setup 1/5 (Input Username).

    Returns the validated, ``.strip()``-sanitized username on submission,
    or ``None`` if the user exits via ``Ctrl+C`` or EOF.
    """
    try:
        loaded_username, theme_key = load_initial_state(
            config_path=config_path,
            wizard_path=wizard_path,
        )
        current_value = (
            str(initial_username) if initial_username is not None else loaded_username
        )
        active_console = (
            make_screen_console(theme_key) if console is None else console
        )
        _ensure_console_theme(active_console, theme_key)

        error: str | None = None
        if key_reader is None and not keys.is_tty():
            while True:
                frame = build_screen(
                    current_value,
                    error=error,
                    focused=True,
                    width=active_console.width,
                    height=active_console.height,
                    theme_key=theme_key,
                )
                layout.show(active_console, frame)
                candidate = keys.read_line()
                current_value = candidate
                ok, cleaned, validation_error = validate_username(candidate)
                if ok:
                    return save_username(
                        cleaned,
                        config_path=config_path,
                        wizard_path=wizard_path,
                    )
                error = validation_error

        terminal_ctx = (
            keys.raw_terminal() if key_reader is None else contextlib.nullcontext()
        )
        with terminal_ctx:
            while True:
                frame = build_screen(
                    current_value,
                    error=error,
                    focused=True,
                    width=active_console.width,
                    height=active_console.height,
                    theme_key=theme_key,
                )
                layout.show(active_console, frame)
                pressed = keys.read_key(key_reader, lowercase=False)
                if not pressed:
                    continue
                if pressed == keys.ENTER:
                    ok, cleaned, validation_error = validate_username(current_value)
                    if ok:
                        return save_username(
                            cleaned,
                            config_path=config_path,
                            wizard_path=wizard_path,
                        )
                    error = validation_error
                elif pressed == keys.BACKSPACE:
                    current_value = current_value[:-1]
                    error = None
                elif pressed == keys.CTRL_U:
                    current_value = ""
                    error = None
                elif len(pressed) == 1:
                    current_value += pressed
                    error = None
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
