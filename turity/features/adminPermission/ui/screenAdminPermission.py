"""Screen 5/5 of the first-time setup wizard — Admin & File Permission.

Tiga izin yang dibutuhkan Turity:
  1. Read Project Source Directories            (REQUIRED)
  2. Write Local Config, History & PDF Reports  (REQUIRED)
  3. Administrator / Elevated Directory Access  (ELEVATED, opsional)

Tombol (sesuai Figma):
  Enter — Allow Admin & Finish (minta akses elevated)
  S     — Standard Mode (lanjut tanpa elevated)
  Esc   — kembali ke step sebelumnya
Enter dan S hanya aktif kalau izin REQUIRED terpenuhi.
"""

from pathlib import Path

from rich import box
from rich.console import Group
from rich.panel import Panel
from rich.style import Style
from rich.table import Table
from rich.text import Text

from turity.features.adminPermission.logic.permissionChecker import check_permissions
from turity.shared.constants import CONFIG_DIR, REPORT_DIR, THEMES, TOTAL_SETUP_STEPS
from turity.shared.database import load_config
from turity.shared.ui import components as c
from turity.shared.ui import keys, layout, theme

STEP = 5  # admin permission = langkah terakhir wizard

# Nama file yang ditampilkan ke user. Samakan dengan yang benar-benar ditulis
# storage.py (Figma: config.json / history.db, repo: configs.json / history.csv).
CONFIG_FILE_NAME = "config.json"
HISTORY_FILE_NAME = "history.db"


# --------------------------------------------------------------------------- #
# Helper data
# --------------------------------------------------------------------------- #
def _tilde(path: Path) -> str:
    """C:\\Users\\Abare\\.turity -> ~/.turity (lebih pendek, sama dengan Figma)."""
    try:
        return "~/" + path.relative_to(Path.home()).as_posix()
    except ValueError:
        return path.as_posix()


def _theme_key(config: dict) -> str:
    """configs.json kadang berisi 'Dark' (nama tampil), kadang 'dark' (key)."""
    return str(config.get("theme", "dark")).lower().replace(" ", "_")


def _summary_items(config: dict) -> list[tuple[str, str]]:
    theme_name = THEMES.get(_theme_key(config), (config.get("theme", "Dark"), ""))[0]
    return [
        ("User", config.get("username", "-")),
        ("Model", config.get("model", "-")),
        ("API", str(config.get("api_provider", "-")).title()),
        ("Theme", theme_name),
    ]


# --------------------------------------------------------------------------- #
# Helper tampilan (semua warna dari style token tema, tanpa hex)
# --------------------------------------------------------------------------- #
def _st(console, name: str, fallback: str = "") -> Style:
    """Ambil style token tema; kalau tokennya tidak ada, pakai fallback (tidak error)."""
    return console.get_style(name, default=Style.parse(fallback) if fallback else Style())


def _badge(console, label: str, token: str, fallback: str) -> Text:
    return Text(f" {label} ", style=_st(console, token, fallback) + Style(bold=True, reverse=True))


def _permission_row(console, heading, description, tag, tag_token, tag_fallback, ok) -> Panel:
    """Satu kotak izin: [BADGE]  Judul tebal ✓ / deskripsi redup di bawahnya."""
    if ok:
        mark = Text("  ✓", style=_st(console, "t.accent"))
    else:
        mark = Text("  ✗", style=_st(console, "t.sev.crit", "red"))

    head = Text.assemble((heading, _st(console, "t.title") + Style(bold=True)), mark)
    desc = Text(description, style=_st(console, "t.muted"))

    grid = Table.grid(padding=(0, 2))
    grid.add_column(width=12, no_wrap=True, vertical="middle")
    grid.add_column(ratio=1)
    grid.add_row(_badge(console, tag, tag_token, tag_fallback), Group(head, desc))
    return Panel(grid, box=box.SQUARE, border_style="t.border", padding=(0, 1))


def _summary_strip(console, config: dict, ready: bool) -> Panel:
    """SUMMARY: user · model · API: Claude · Theme: Dark ........ [READY]"""
    sep = Text("  ·  ", style=_st(console, "t.faint"))
    parts = Text("SUMMARY:  ", style=_st(console, "t.label"))
    for i, (label, value) in enumerate(_summary_items(config)):
        if i:
            parts.append_text(sep)
        if label in ("API", "Theme"):
            parts.append(f"{label}: ", style=_st(console, "t.muted"))
        parts.append(str(value), style=_st(console, "t.text"))

    if ready:
        status = Text("[READY]", style=_st(console, "t.info") + Style(bold=True))
    else:
        status = Text("[BLOCKED]", style=_st(console, "t.sev.crit", "red") + Style(bold=True))

    grid = Table.grid(expand=True)
    grid.add_column(ratio=1)
    grid.add_column(justify="right", no_wrap=True)
    grid.add_row(parts, status)
    return Panel(grid, box=box.SQUARE, border_style="t.border", padding=(0, 1))


def _action_row(console, ready: bool) -> Table:
    """Catatan di kiri, dua tombol di kanan."""
    grid = Table.grid(expand=True, padding=(0, 2))
    grid.add_column(ratio=1, vertical="middle")
    grid.add_column(no_wrap=True)
    grid.add_column(no_wrap=True)
    grid.add_row(
        Text("Read-only on source files.", style=_st(console, "t.muted")),
        c.button("Standard Mode", "S", disabled=not ready),
        c.button("Allow Admin & Finish", "Enter", primary=True, disabled=not ready),
    )
    return grid


def _title_block() -> Group:
    """Judul dan subjudul di luar kartu (sesuai Figma)."""
    title = Text(
        "A D M I N   &   F I L E   P E R M I S S I O N",
        justify="center",
        style="t.title bold",
    )
    subtitle = Text(
        "Final step: grant permissions so Turity can read project directories and save reports.",
        justify="center",
        style="t.muted",
    )
    return Group(title, subtitle)


# --------------------------------------------------------------------------- #
# Frame layar
# --------------------------------------------------------------------------- #
def _build_frame(console, perms: dict, config: dict):
    ready = perms["read_source"] and perms["write_local"]
    card_width = min(console.width - 4, 110)

    rows = [
        _permission_row(
            console,
            "Read Project Source Directories",
            "Read-only access to iterate files inside your selected project directory.",
            "REQUIRED", "t.info", "blue",
            perms["read_source"],
        ),
        _permission_row(
            console,
            "Write Local Config, History & PDF Reports",
            f"Create {_tilde(CONFIG_DIR)}/{CONFIG_FILE_NAME}, "
            f"{_tilde(CONFIG_DIR)}/{HISTORY_FILE_NAME}, and {_tilde(REPORT_DIR)}/*.pdf.",
            "REQUIRED", "t.info", "blue",
            perms["write_local"],
        ),
        _permission_row(
            console,
            "Administrator / Elevated Directory Access",
            "Allows scanning protected or system-owned folders without permission-denied errors.",
            "ELEVATED", "t.sev.med", "yellow",
            perms["elevated"],  # status proses saat ini, bukan toggle
        ),
    ]

    if not ready:
        rows.append(
            c.banner(
                "Required permissions missing. Check folder access rights and try again.",
                tone="error",
                title="PERMISSION DENIED",
            )
        )

    rows.append(_summary_strip(console, config, ready))
    rows.append(_action_row(console, ready))

    body = Group(
        _title_block(),
        Text(""),
        c.card(
            *rows,
            heading="SYSTEM PERMISSION SCOPE",
            hint="Windows UAC / POSIX sudo prompt",
            width=card_width,
        ),
    )

    return layout.wizard_screen(
        body,
        step=STEP,
        total=TOTAL_SETUP_STEPS,
        hints=[
            ("Enter", "Grant Admin & Start"),
            ("S", "Continue Standard Mode"),
            ("Esc", "Back"),
        ],
        center_body=True,
    )


# --------------------------------------------------------------------------- #
# Loop interaktif
# --------------------------------------------------------------------------- #
def run_admin_permission(project_dir: Path | None = None) -> dict | None:
    """Jalankan layar 5/5 secara interaktif.

    Args:
        project_dir: Direktori proyek yang dicek izin bacanya. Default: Path.cwd().

    Returns:
        {"elevated_requested": bool, "elevated_active": bool} bila user lanjut,
        None bila user menekan Esc (kembali ke step sebelumnya).
    """
    config = load_config()
    console = theme.make_console(_theme_key(config))
    project_dir = project_dir or Path.cwd()

    while True:
        perms = check_permissions(project_dir)
        ready = perms["read_source"] and perms["write_local"]
        layout.show(console, _build_frame(console, perms, config))
        key = keys.read_key()

        if key == keys.ESC:
            return None
        if ready and key == keys.ENTER:
            return {"elevated_requested": True, "elevated_active": perms["elevated"]}
        if ready and key == "s":
            return {"elevated_requested": False, "elevated_active": perms["elevated"]}
        # tombol lain, atau izin belum terpenuhi: render ulang frame yang sama


if __name__ == "__main__":
    result = run_admin_permission()
    if result is None:
        print("User pressed Esc — back to previous step.")
    else:
        print("Permission step completed:", result)