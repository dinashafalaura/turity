from collections.abc import Callable

from turity.features.setup_wizard.ui.screenUsernameInput.screenUsername import (
    run_screen_username,
)
from turity.features.setup_wizard.ui.selectTheme.ui.selectTheme import run_select_theme
from turity.shared import database


def run_setup_wizard(
    username_runner: Callable[[], str | None] = run_screen_username,
    theme_runner: Callable[[], str | None] = run_select_theme,
) -> dict[str, str] | None:
    database.ensure_database()
    while True:
        username = username_runner()
        if username is None:
            return None

        theme_name = theme_runner()
        if theme_name is None:
            # Esc di layar tema → kembali ke username
            continue

        database.update_config({"username": username, "theme": theme_name})
        return {
            "username": username,
            "theme": theme_name,
        }
