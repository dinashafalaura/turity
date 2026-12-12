"""Cohesive orchestrator for the Turity setup wizard and main ready screen."""

from __future__ import annotations

from typing import Callable

from rich.console import Console, Group

from turity.features.adminPermission.ui.screenAdminPermission import (
    run_admin_permission,
)
from turity.features.setup_wizard.ui.screenUsernameInput.screenUsername import (
    run_screen_username,
)
from turity.features.setup_wizard.ui.selectTheme.ui.selectTheme import run_select_theme
from turity.shared import database
from turity.shared.constants import CONFIG_DIR, REPORT_DIR
from turity.shared.ui import components as c
from turity.shared.ui import keys, layout, theme


def build_ready_screen(
    config: dict,
    *,
    compact: bool = False,
    width: int | None = None,
    height: int | None = None,
):
    """Build the post-setup summary screen reflecting the active user and theme."""
    username = config.get("username", "User")
    theme_name = config.get("theme", "Dark")
    ai_engine = config.get("ai_engine", "local")
    model = config.get("model", "qwen2.5-coder-0.5b")

    hero = (
        c.title("TURITY", f"Welcome, {username}", trailing_blank=not compact)
        if compact
        else c.doto_title("TURITY", f"Welcome, {username}")
    )

    body = c.card(
        hero,
        c.kv_grid(
            [
                ("USERNAME", username),
                ("THEME", theme_name),
                ("AI ENGINE", f"{model} ({ai_engine})"),
                ("CONFIG DIR", str(CONFIG_DIR)),
                ("REPORT DIR", str(REPORT_DIR)),
            ]
        ),
        c.banner(
            "Setup complete. Your profile and theme are saved in configs.json.",
            tone="info",
            title="READY",
            flat=compact,
        ),
        c.button_row(
            [
                c.button("Re-run Setup", "R", compact=compact),
                c.button("Finish", "Enter", primary=True, compact=compact),
            ]
        ),
        width=100 if not compact else None,
        padding=(0, 2) if compact else (1, 2),
    )

    return layout.main_screen(
        Group(body),
        f"{username} · {theme_name}",
        history_disabled=True,
        hints=[("R", "Re-run Setup"), ("Enter", "Finish"), ("Esc", "Quit")],
        center_body=True,
        width=width,
        height=height,
    )


def show_ready_screen(
    *,
    console: Console | None = None,
    key_reader: Callable[[], str] | None = None,
) -> str:
    """Display the ready screen and return ``"rerun"`` or ``"exit"``."""
    config = database.load_config()
    theme_key = theme.resolve_theme_key(config.get("theme"))
    active_console = console if console is not None else theme.make_console(theme_key)
    read_fn = key_reader if key_reader is not None else keys.read_key

    while True:
        compact = active_console.width < 100 or active_console.height < 32
        frame = build_ready_screen(
            config,
            compact=compact,
            width=active_console.width,
            height=active_console.height,
        )
        layout.show(active_console, frame)

        try:
            pressed = read_fn()
        except (EOFError, KeyboardInterrupt):
            return "exit"

        if pressed == "r":
            return "rerun"
        if pressed in (keys.ENTER, keys.ESC, "q"):
            return "exit"


def run_setup_wizard(
    *,
    username_runner: Callable[[], str | None] = run_screen_username,
    theme_runner: Callable[[], str | None] = run_select_theme,
    permission_runner: Callable[[], dict | None] = run_admin_permission,
    ready_runner: Callable[[], str] = show_ready_screen,
) -> dict[str, str] | None:
    """Run all implemented setup steps cohesively, supporting Back navigation.

    Flow:
      1. Step 1/5 — Input Username (Ctrl+C exits).
      2. Step 4/5 — Select Theme (Esc goes Back to Step 1).
      3. Step 5/5 — Admin & File Permission (Esc goes Back to Step 4).
      4. Ready Summary — Shows active config & theme (R re-runs setup, Enter/Esc exits).
    """
    database.ensure_database()

    while True:
        username = username_runner()
        if username is None:
            return None

        selected_theme: str | None = None
        while True:
            selected_theme = theme_runner()
            if selected_theme is None:
                # Esc on Select Theme returns to Input Username.
                break

            perm_result = permission_runner()
            if perm_result is None:
                # Esc on Admin Permission returns to Select Theme.
                continue

            break

        if selected_theme is None:
            continue

        action = ready_runner()
        if action == "rerun":
            continue

        return {
            "username": username,
            "theme": selected_theme,
        }
