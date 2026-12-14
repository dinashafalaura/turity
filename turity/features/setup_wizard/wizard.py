from collections.abc import Callable
from pathlib import Path

from turity.features.setup_wizard.adminPermission import run_admin_permission
from turity.features.setup_wizard.logic.adminPermissionLogic import PermissionResult
from turity.features.setup_wizard.ui.screenUsernameInput.screenUsername import (
    run_screen_username,
)
from turity.features.setup_wizard.ui.selectTheme.ui.selectTheme import run_select_theme
from turity.shared import database


def run_setup_wizard(
    username_runner: Callable[[], str | None] = run_screen_username,
    theme_runner: Callable[[], str | None] = run_select_theme,
    permission_runner: Callable[[Path], PermissionResult | None] = run_admin_permission,
    project_dir: Path | None = None,
) -> dict[str, object] | None:
    database.ensure_database()
    target_dir = (project_dir or Path.cwd()).resolve(strict=False)

    while True:
        username = username_runner()
        if username is None:
            return None

        while True:
            theme_name = theme_runner()
            if theme_name is None:
                # Esc di layar tema → kembali ke username
                break

            database.update_config({"username": username, "theme": theme_name})

            decision = permission_runner(target_dir)
            if decision is None:
                # Esc di layar akses file → kembali ke layar tema
                continue

            read_source, write_local, elevated = decision
            if not (read_source and write_local) or elevated:
                # Contract violation: the gate should only return ready tuples.
                return None

            database.mark_setup_complete()

            return {
                "username": username,
                "theme": theme_name,
                "permissions": decision,
            }
