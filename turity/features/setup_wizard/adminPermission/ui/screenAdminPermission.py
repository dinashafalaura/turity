"""Screen 00e · Setup 5/5 — File Access Check (local preflight gate).

Verifies that Turity can read the target project directory, write local
configuration/history/PDF reports, and is not running as Administrator/root.
No OS-level elevation (UAC/sudo) is requested or claimed.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from rich.align import Align
from rich.console import Console, Group

from turity.features.setup_wizard.logic.adminPermissionLogic import (
    PermissionResult,
    check_permissions,
)
from turity.shared.constants import CONFIG_DIR, REPORT_DIR, THEMES, TOTAL_SETUP_STEPS
from turity.shared.database import CONFIG_PATH, HISTORY_PATH, load_config
from turity.shared.ui import components as c
from turity.shared.ui import keys, layout, theme

STEP = 5
HERO_TITLE = "WHAT WE'LL DO"
HERO_SUBTITLE = (
    "Verify Turity can read the target directory and write local config, "
    "history, and PDF reports."
)
FOOTER_HINTS = [
    ("Enter", "Continue"),
    ("Esc", "Back"),
]


def _tilde(path: Path) -> str:
    """Shorten paths under home to ``~/...`` for display."""
    try:
        return "~/" + path.relative_to(Path.home()).as_posix()
    except ValueError:
        return path.as_posix()


def _summary_items(config: dict, theme_key: str) -> list[tuple[str | None, str]]:
    theme_name = THEMES.get(theme_key, (config.get("theme", "Dark"), ""))[0]
    return [
        (None, str(config.get("username", "-"))),
        (None, str(config.get("model", "-"))),
        ("API", str(config.get("api_provider", "-")).title()),
        ("Theme", theme_name),
    ]


def build_admin_permission_screen(
    perms: PermissionResult,
    config: dict,
    target_dir: Path,
    *,
    width: int = 100,
    height: int = 34,
):
    """Build the full `00e · Setup 5/5 — File Access Check` Rich Layout."""
    read_source, write_local, elevated = perms
    access_ok = read_source and write_local
    ready = access_ok and not elevated
    compact = width < 88 or height <= 24
    compact_height = height <= 24
    theme_key = theme.resolve_theme_key(config.get("theme"))

    hero = c.doto_title(
        HERO_TITLE,
        HERO_SUBTITLE,
        max_width=max(20, width - 4),
        mode="plain" if compact_height else "auto",
        trailing_blank=False,
    )

    rows: list[object] = [
        c.section_header("TARGET", _tilde(target_dir)),
        c.permission_row(
            "Read Project Source Directories",
            "Read-only access to iterate files inside your selected project directory.",
            tag="REQUIRED",
            ok=read_source,
            compact=compact,
        ),
        c.permission_row(
            "Write Local Config, History & PDF Reports",
            f"Create {_tilde(CONFIG_DIR)}/{CONFIG_PATH.name}, "
            f"{_tilde(CONFIG_DIR)}/{HISTORY_PATH.name}, and {_tilde(REPORT_DIR)}/*.pdf.",
            tag="REQUIRED",
            ok=write_local,
            compact=compact,
        ),
    ]

    if not access_ok:
        rows.append(
            c.banner(
                "Required permissions missing. Check folder access rights and try again.",
                tone="error",
                title="PERMISSION DENIED",
                flat=True,
            )
        )

    if elevated:
        rows.append(
            c.banner(
                "Turity is running as Administrator/root. Restart it as a normal user.",
                tone="error",
                title="ELEVATED SESSION",
                flat=True,
            )
        )

    rows.append(
        c.summary_bar(
            _summary_items(config, theme_key),
            tag="[READY]" if ready else "[BLOCKED]",
            tone="info" if ready else "error",
            boxed=True,
        )
    )
    rows.append(
        c.button_row(
            [
                c.button(
                    "Continue",
                    "Enter",
                    primary=True,
                    disabled=not ready,
                    compact=True,
                ),
            ],
            note=None if width < 88 else "Read-only on source files.",
        )
    )

    card = c.card(
        *rows,
        header_title="ACCESS CHECK SCOPE",
        header_hint="Local preflight — no elevation request",
        width=min(110, max(44, width - 4)),
        padding=(0, 2),
    )

    body = Group(hero, Align.center(card))
    return layout.wizard_screen(
        body,
        step=STEP,
        total=TOTAL_SETUP_STEPS,
        hints=FOOTER_HINTS,
        center_body=True,
        width=width,
        height=height,
    )


def run_admin_permission(
    project_dir: Path | None = None,
    *,
    console: Console | None = None,
    config_path: Path | None = None,
    key_reader: Callable[[], str] | None = None,
) -> PermissionResult | None:
    """Run Setup 5/5 interactively.

    Returns ``(read_source, write_local, elevated)`` when all checks pass,
    or ``None`` if the user cancels via Esc, Ctrl+C, or EOF.
    """
    config = load_config(config_path)
    theme_key = theme.resolve_theme_key(config.get("theme"))
    active_console = theme.make_console(theme_key) if console is None else console
    theme.ensure_console_theme(active_console, theme_key)
    target_dir = (project_dir or Path.cwd()).resolve(strict=False)

    try:
        while True:
            perms = check_permissions(target_dir)
            read_source, write_local, elevated = perms
            ready = read_source and write_local and not elevated
            layout.show(
                active_console,
                build_admin_permission_screen(
                    perms,
                    config,
                    target_dir,
                    width=active_console.width,
                    height=active_console.height,
                ),
            )
            pressed = keys.read_key(key_reader)

            if pressed == keys.ESC:
                return None
            if ready and pressed == keys.ENTER:
                return perms
    except (KeyboardInterrupt, EOFError):
        return None


if __name__ == "__main__":  # pragma: no cover
    result = run_admin_permission()
    if result is None:
        print("User pressed Esc — back to previous step.")
    else:
        print("Permission step completed:", result)
