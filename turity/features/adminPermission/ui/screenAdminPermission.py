"""Screen 00e · Setup 5/5 — Admin & File Permission."""

from __future__ import annotations

from pathlib import Path
from typing import Callable

from rich.align import Align
from rich.console import Console, Group
from rich.errors import MissingStyle
from rich.layout import Layout
from rich.theme import Theme

from turity.features.adminPermission.logic.permissionChecker import check_permissions
from turity.shared.constants import REPORT_DIR, THEMES, TOTAL_SETUP_STEPS
from turity.shared.database import load_config
from turity.shared.ui import components as c
from turity.shared.ui import keys, layout, theme

STEP = 5
HERO_TITLE = "ADMIN & FILE PERMISSION"
HERO_SUBTITLE = (
    "Final step: grant permissions so Turity can read project directories and save reports."
)
CONFIG_FILE_NAME = "configs.json"
HISTORY_FILE_NAME = "history.csv"
FOOTER_HINTS = [
    ("Enter", "Grant Admin & Start"),
    ("S", "Continue Standard Mode"),
    ("Esc", "Back"),
]


def _tilde(path: Path) -> str:
    """Shorten paths under the user home directory to `~/...`."""
    try:
        return "~/" + path.relative_to(Path.home()).as_posix()
    except ValueError:
        return path.as_posix()


def _ensure_console_theme(console: Console, theme_key: str) -> None:
    """Ensure shared `t.*` styles exist on caller-provided Consoles."""
    try:
        console.get_style("t.screen")
    except MissingStyle:
        console.push_theme(Theme(theme.build_styles(theme_key)))


def build_admin_permission_screen(
    perms: dict,
    config: dict,
    *,
    width: int = 100,
    height: int = 34,
) -> Layout:
    """Build the full `00e · Setup 5/5 — Admin Permission` Rich Layout."""
    ready = bool(perms["read_source"] and perms["write_local"])
    compact_h = height <= 24
    compact_rows = compact_h or (not ready and height <= 34)

    hero = c.doto_title(
        HERO_TITLE,
        HERO_SUBTITLE,
        max_width=max(20, width - 4),
        mode="plain" if compact_h else "auto",
        trailing_blank=False,
    )

    rows: list[object] = [
        c.permission_row(
            "Read Project Source Directories",
            "Read-only access to iterate files inside your selected project directory.",
            tag="REQUIRED",
            ok=perms["read_source"],
            compact=compact_rows,
            show_description=not compact_h,
        ),
        c.permission_row(
            "Write Local Config, History & PDF Reports",
            f"Create {CONFIG_FILE_NAME}, {HISTORY_FILE_NAME}, and {_tilde(REPORT_DIR)}/*.pdf.",
            tag="REQUIRED",
            ok=perms["write_local"],
            compact=compact_rows,
            show_description=not compact_h,
        ),
        c.permission_row(
            "Administrator / Elevated Directory Access",
            "Allows scanning protected or system-owned folders without permission-denied errors.",
            tag="ELEVATED",
            ok=perms["elevated"],
            compact=compact_rows,
            show_description=not compact_h,
        ),
    ]

    if not ready:
        rows.append(
            c.banner(
                "Required permissions missing. Check folder access rights and try again.",
                tone="error",
                title="PERMISSION DENIED",
                flat=True,
            )
        )

    theme_key = theme.resolve_theme_key(config.get("theme"))
    theme_name = THEMES[theme_key][0]
    rows.append(
        c.summary_bar(
            [
                (None, config.get("username", "-")),
                (None, config.get("model", "-")),
                ("API", str(config.get("api_provider", "-")).title()),
                ("Theme", theme_name),
            ],
            tag="[READY]" if ready else "[BLOCKED]",
            tone="info" if ready else "error",
            boxed=not compact_h,
        )
    )
    rows.append(
        c.button_row(
            [
                c.button("Standard Mode", "S", disabled=not ready, compact=True),
                c.button(
                    "Allow Admin & Finish",
                    "Enter",
                    primary=True,
                    disabled=not ready,
                    compact=True,
                ),
            ],
            note=None if width < 90 else "Read-only on source files.",
        )
    )

    card_panel = c.card(
        *rows,
        header_title="SYSTEM PERMISSION SCOPE",
        header_hint="Windows UAC / POSIX sudo prompt",
        width=min(max(44, width - 4), 110),
        padding=(0, 2),
    )

    body = Group(hero, Align.center(card_panel))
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
    key_reader: Callable[[], str] | None = None,
) -> dict | None:
    """Run interactive Setup 5/5 (Admin & File Permission).

    Returns ``{"elevated_requested": bool, "elevated_active": bool}`` when the
    user proceeds, or ``None`` when the user presses ``Esc``, ``Ctrl+C``, or EOF.
    """
    config = load_config()
    theme_key = theme.resolve_theme_key(config.get("theme"))
    active_console = theme.make_console(theme_key) if console is None else console
    _ensure_console_theme(active_console, theme_key)
    target_dir = project_dir or Path.cwd()

    try:
        while True:
            perms = check_permissions(target_dir)
            ready = bool(perms["read_source"] and perms["write_local"])
            frame = build_admin_permission_screen(
                perms,
                config,
                width=active_console.width,
                height=active_console.height,
            )
            layout.show(active_console, frame)

            key = keys.read_key(key_reader)
            if key == keys.ESC:
                return None
            if ready and key == keys.ENTER:
                return {
                    "elevated_requested": True,
                    "elevated_active": perms["elevated"],
                }
            if ready and key == "s":
                return {
                    "elevated_requested": False,
                    "elevated_active": perms["elevated"],
                }
    except (KeyboardInterrupt, EOFError):
        return None


if __name__ == "__main__":  # pragma: no cover
    result = run_admin_permission()
    if result is None:
        print("User pressed Esc — back to previous step.")
    else:
        print("Permission step completed:", result)
