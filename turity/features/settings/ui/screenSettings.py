"""Layar Settings [?] — konfigurasi runtime Turity.

Navigasi:
  ↑/↓ / Tab    — pindah fokus antar field
  ←/→ atau 1-4 — ubah severity / geser tema
  Backspace    — hapus karakter di field teks
  Enter        — simpan & tutup
  Esc          — tutup tanpa menyimpan
"""

from collections.abc import Callable
from pathlib import Path

import readchar
from readchar import key

from rich import box
from rich.align import Align
from rich.console import Console, Group
from rich.layout import Layout
from rich.live import Live
from rich.padding import Padding
from rich.panel import Panel
from rich.rule import Rule
from rich.styled import Styled
from rich.table import Table
from rich.text import Text

from turity.features.settings.logic.settingsManager import (
    save_settings,
    validate_pdf_dir,
    validate_username,
)
from turity.shared.constants import SEVERITIES as SEVERITY_NAMES, THEMES as THEMES_META
from turity.shared.database import load_config
from turity.shared.ui import keys, layout, theme
from turity.shared.ui.theme import PALETTES

ACCENT = "#ff0000"

# ---------------------------------------------------------------------------
# Data diambil dari shared — tidak didefinisikan ulang di sini
# ---------------------------------------------------------------------------

# SEVERITY_NAMES dari constants.py: ["CRITICAL", "HIGH", "MEDIUM", "LOW"]
# Dibalik agar tampil LOW → CRITICAL (bernomor 1–4) di UI
_SEVERITY_ORDER = list(reversed(SEVERITY_NAMES))   # LOW, MEDIUM, HIGH, CRITICAL

# Warna pil severity — mengacu ke PALETTES["dark"] sebagai referensi warna
# (pil ini ditampilkan di atas background tema aktif, bukan dengan tema sendiri)
_SEVERITY_UI = [
    {"id": 1, "label": "LOW",      "fg": "#7aa2f7", "bg": "#1b2540"},
    {"id": 2, "label": "MEDIUM",   "fg": "#e0af68", "bg": "#3a3015"},
    {"id": 3, "label": "HIGH",     "fg": "#f7768e", "bg": "#3d1a22"},
    {"id": 4, "label": "CRITICAL", "fg": "#ff4d4d", "bg": "#4a1010"},
]

# THEMES_META dari constants.py: {"dark": ("Dark","DEFAULT"), "light": ("Light","DAYLIGHT"), ...}
# Konversi ke list agar bisa di-index dan di-cycle
# Palet warna diambil langsung dari PALETTES (shared/ui/theme.py)
_THEMES_UI = [
    {
        "id":    theme_key,
        "name":  display_name,
        "sub":   tag,
        "bg":    PALETTES[theme_key]["bg"],
        "panel": PALETTES[theme_key]["surface"],
        "field": PALETTES[theme_key]["bg"],
        "sel":   PALETTES[theme_key]["raised"],
        "fg":    PALETTES[theme_key]["text"],
        "dim":   PALETTES[theme_key]["muted"],
        "line":  PALETTES[theme_key]["border"],
    }
    for theme_key, (display_name, tag) in THEMES_META.items()
]

# Urutan fokus navigasi ↑/↓
ORDER       = ["operator", "severity", "export_dir", "theme"]
TEXT_FIELDS = {"operator", "export_dir"}


# ---------------------------------------------------------------------------
# State
# ---------------------------------------------------------------------------

class State:
    """Menyimpan draft perubahan yang belum disimpan ke disk.

    Semua pengeditan selama layar aktif disimpan di sini. Baru ditulis ke
    configs.json ketika user menekan Enter dan validasi lolos.
    """
    def __init__(self, cfg: dict):
        self.draft     = dict(cfg)   # salinan kerja, bukan config asli
        self.focus     = 0           # indeks ke ORDER
        self.error_msg = None        # pesan validasi terakhir


# ---------------------------------------------------------------------------
# Input handler
# ---------------------------------------------------------------------------

def cycle(options: list, current, step: int):
    """Rotasi maju/mundur pada list options berdasarkan id yang sedang aktif.

    Dipakai untuk berpindah antar pilihan severity (←/→) dan tema (←/→).
    Wraps around: setelah elemen terakhir kembali ke pertama dan sebaliknya.
    """
    ids = [o["id"] for o in options]
    return ids[(ids.index(current) + step) % len(ids)]


def handle(state: State, k: str) -> str | None:
    """Proses satu keystroke dan perbarui state draft.

    Mengembalikan "save" atau "close" sebagai sinyal keluar dari loop utama,
    atau None jika loop harus lanjut (render ulang dan tunggu key berikutnya).
    """
    name = ORDER[state.focus]
    d    = state.draft

    # Keluar tanpa menyimpan
    if k in (key.ESC, keys.ESC, keys.CTRL_C, "\x03"):
        return "close"

    # Simpan (validasi dilakukan di run_settings)
    if k in (key.ENTER, keys.ENTER, "\n"):
        return "save"

    # Navigasi antar field
    if k in (key.DOWN, keys.DOWN, key.TAB, keys.TAB):
        state.focus     = (state.focus + 1) % len(ORDER)
        state.error_msg = None

    elif k in (key.UP, keys.UP):
        state.focus     = (state.focus - 1) % len(ORDER)
        state.error_msg = None

    # Edit field teks (operator / export_dir)
    elif name in TEXT_FIELDS:
        if k in (key.BACKSPACE, keys.BACKSPACE, "\x7f", "\x08"):
            d[name]         = d[name][:-1]
            state.error_msg = None
        elif len(k) == 1 and k.isprintable():
            d[name]        += k
            state.error_msg = None

    # Pilihan severity: ←/→ atau tekan angka 1–4
    elif name == "severity":
        if k in (key.LEFT, keys.LEFT):
            d["severity"] = cycle(_SEVERITY_UI, d["severity"], -1)
        elif k in (key.RIGHT, keys.RIGHT):
            d["severity"] = cycle(_SEVERITY_UI, d["severity"], 1)
        elif k in "1234":
            d["severity"] = int(k)

    # Pilihan tema: ←/→
    elif name == "theme":
        if k in (key.LEFT, keys.LEFT):
            d["theme"] = cycle(_THEMES_UI, d["theme"], -1)
        elif k in (key.RIGHT, keys.RIGHT):
            d["theme"] = cycle(_THEMES_UI, d["theme"], 1)

    return None


# ---------------------------------------------------------------------------
# Render
# ---------------------------------------------------------------------------

def render(state: State, console: Console):
    """Susun satu frame lengkap layar Settings dan kembalikan sebagai Styled.

    Semua widget dibangun dari state.draft (nilai yang sedang diedit),
    bukan dari konfigurasi di disk, agar perubahan langsung terlihat
    sebelum disimpan. Palet warna diambil dari PALETTES via _THEMES_UI.
    """
    d       = state.draft
    p       = next(t for t in _THEMES_UI if t["id"] == d["theme"])
    focus   = ORDER[state.focus]
    modal_w = min(console.size.width - 4, 100)

    # --- helper label baris ---
    def section_label(text, name, hint=""):
        """Label bagian kecil di atas setiap field; tebal jika field sedang difokus."""
        g = Table.grid(expand=True)
        g.add_column(ratio=1)
        g.add_column(justify="right")
        style = f"bold {p['fg']}" if focus == name else p["dim"]
        g.add_row(Text(text, style=style), Text(hint, style=p["dim"]))
        return g

    # --- helper input field teks ---
    def text_field(name, hint=""):
        """Kotak input teks dengan kursor █ saat aktif, border terang jika difokus."""
        on  = focus == name
        row = Table.grid(expand=True)
        row.add_column(width=2)
        row.add_column(ratio=1)
        row.add_column(justify="right")
        row.add_row(
            Text(">", style=ACCENT),
            Text(d[name] + ("█" if on else ""), style=p["fg"]),
            Text(hint if on or not hint.startswith("[") else "", style=p["dim"]),
        )
        return Panel(
            row,
            border_style=p["fg"] if on else p["line"],
            style=f"on {p['panel']}",
            padding=(0, 1),
        )

    # --- pil severity (data dari _SEVERITY_UI, warna dari palet lokal pil) ---
    pills = Text()
    for s in _SEVERITY_UI:
        on  = d["severity"] == s["id"]
        txt = f" {s['id']}: {s['label']}{' ✓' if on else ''} "
        pills.append(
            txt,
            style=f"bold {s['fg']} on {s['bg']}" if on else f"dim {s['fg']} on {s['bg']}",
        )
        pills.append("  ")

    # --- kartu tema: 4 kolom jika layar lebar, 2 kolom jika sempit ---
    # Semua warna kartu diambil dari p (tema aktif), bukan dari palet tiap tema,
    # agar keempat kartu menyatu dengan background modal dan tidak tampak
    # seperti kotak terpisah. Hanya nama dan sub-label yang dibaca dari t.
    cols  = 4 if modal_w >= 84 else 2
    cards = []
    for t in _THEMES_UI:
        on   = d["theme"] == t["id"]
        body = Text(no_wrap=True, overflow="ellipsis")
        body.append(
            ("▸ " if on else "  ") + t["name"] + "\n",
            style=f"bold {p['fg']}" if on else p["fg"],
        )
        body.append("  " + t["sub"], style=p["dim"])
        # Border: terang jika dipilih dan difokus, redup jika dipilih saja,
        # sama dengan line modal jika tidak dipilih
        border = (
            p["fg"]  if (on and focus == "theme")
            else p["dim"] if on
            else p["line"]
        )
        # Kartu terpilih pakai p['sel'] agar sedikit beda, sisanya p['panel']
        # supaya menyatu dengan background modal
        cards.append(Panel(
            body,
            border_style=border,
            padding=(0, 1),
            style=f"on {p['sel'] if on else p['panel']}",
        ))

    theme_grid = Table.grid(expand=True, padding=(0, 1))
    for _ in range(cols):
        theme_grid.add_column(ratio=1)
    for i in range(0, len(cards), cols):
        theme_grid.add_row(*cards[i:i + cols])

    # --- tombol bawah ---
    buttons = Text(justify="right")
    buttons.append("  Close [Esc]  ",  style=f"{p['fg']} on {p['sel']}")
    buttons.append("  ")
    buttons.append("  Save [Enter]  ", style="bold white on #ff0000")

    # --- header card ---
    head = Table.grid(expand=True)
    head.add_column(ratio=1)
    head.add_column(justify="right")
    head.add_row(
        Text("SETTINGS [?]", style=f"bold {p['fg']}"),
        Text("Changes apply on save", style=p["dim"]),
    )

    # --- error banner (opsional, muncul jika validasi gagal) ---
    error_rows = []
    if state.error_msg:
        error_rows = [
            Text(""),
            Text(f"  ⚠  {state.error_msg}", style=f"bold {ACCENT}"),
        ]

    # --- body card ---
    body = Group(
        section_label("OPERATOR IDENTITY (PDF & HISTORY)", "operator"),
        text_field("operator", "[ACTIVE]"),
        Text(""),
        section_label("MINIMUM SEVERITY THRESHOLD", "severity", "←/→ or 1-4"),
        pills,
        Text(""),
        section_label("PDF EXPORT DIRECTORY", "export_dir"),
        text_field("export_dir", "A4 PDF format"),
        Text(""),
        section_label("TERMINAL THEME", "theme", "[←/→] Switch Theme"),
        theme_grid,
        *error_rows,
        Text(""),
        buttons,
    )

    modal = Panel(
        Group(head, Rule(style=p["line"]), Padding(body, (1, 1))),
        width=modal_w,
        border_style=p["line"],
        style=f"on {p['panel']}",
        padding=(0, 1),
    )

    # --- header & footer layar ---
    top = Table.grid(expand=True)
    top.add_column(ratio=1)
    top.add_column(ratio=1, justify="center")
    top.add_column(ratio=1, justify="right")
    top.add_row(
        Text(" H  History", style=p["dim"]),
        Text.assemble(
            ("■ ", ACCENT),
            ("TURITY", f"bold {p['fg']}"),
            ("  ·  Settings", p["dim"]),
        ),
        Text("Settings  ? ", style=p["dim"]),
    )

    foot = Table.grid(expand=True)
    foot.add_column(ratio=1)
    foot.add_column(justify="right")
    foot.add_row(
        Text(" ↑/↓ Navigate  ·  ←/→ Change  ·  Enter Save  ·  Esc Close", style=p["dim"]),
        Text("TURITY TUI · LOCAL-FIRST ", style=p["dim"]),
    )

    screen = Layout()
    screen.split_column(
        Layout(Panel(top,  box=box.HORIZONTALS, border_style=p["line"]), size=3),
        Layout(Align.center(modal, vertical="middle")),
        Layout(Panel(foot, box=box.HORIZONTALS, border_style=p["line"]), size=3),
    )

    return Styled(screen, f"{p['fg']} on {p['bg']}")


# ---------------------------------------------------------------------------
# Konversi config ↔ draft
# ---------------------------------------------------------------------------

def _config_to_draft(config: dict) -> dict:
    """Konversi format configs.json ke format draft yang dipakai layar Settings.

    configs.json menyimpan tema sebagai display name ('Dark') dan severity
    sebagai string ('MEDIUM'). Layar ini memakai id string untuk tema dan
    int 1–4 untuk severity.
    """
    # Tema: display name ('Dark') atau key ('dark') → id key di _THEMES_UI
    raw_theme  = str(config.get("theme", "Dark")).lower().replace(" ", "_")
    valid_ids  = {t["id"] for t in _THEMES_UI}
    theme_id   = raw_theme if raw_theme in valid_ids else "dark"

    # Severity: string ('MEDIUM') → int 1–4
    sev_map = {name: i + 1 for i, name in enumerate(_SEVERITY_ORDER)}
    sev_int = sev_map.get(str(config.get("min_severity", "MEDIUM")).upper(), 2)

    return {
        "operator":   config.get("username", ""),
        "severity":   sev_int,
        "export_dir": config.get("pdf_export_dir", "~/turity-reports/"),
        "theme":      theme_id,
    }


def _draft_to_changes(draft: dict) -> dict:
    """Konversi draft kembali ke format yang diterima save_settings().

    Kebalikan dari _config_to_draft(): ubah int severity ke string dan
    id tema ke display name, lalu kembalikan sebagai dict perubahan.
    """
    # Int 1–4 → nama severity string ('LOW', 'MEDIUM', ...)
    sev_name = _SEVERITY_ORDER[draft["severity"] - 1]

    # Id tema → display name dari THEMES_META
    theme_display = THEMES_META.get(draft["theme"], ("Dark", ""))[0]

    return {
        "username":       draft["operator"],
        "min_severity":   sev_name,
        "pdf_export_dir": draft["export_dir"],
        "theme":          theme_display,
    }


# ---------------------------------------------------------------------------
# Runner utama
# ---------------------------------------------------------------------------

def run_settings(
    *,
    console: Console | None = None,
    key_reader: Callable[[], str] | None = None,
    config_path: Path | None = None,
) -> dict | None:
    """Jalankan layar Settings secara interaktif.

    Muat konfigurasi dari disk, tampilkan UI, lalu simpan ke configs.json
    hanya jika user menekan Enter dan validasi lolos.

    Returns:
        dict konfigurasi lengkap setelah disimpan, atau
        None jika user menutup dengan Esc / Ctrl+C.
    """
    config = load_config(config_path)
    active_console = (
        console
        if console is not None
        else theme.make_console(theme.load_saved_theme_key(config_path))
    )
    state = State(_config_to_draft(config))

    def _process_key(raw_key: str) -> tuple[bool, dict | None]:
        action = handle(state, raw_key)
        if action == "save":
            err_u = validate_username(state.draft["operator"])
            err_p = validate_pdf_dir(state.draft["export_dir"])

            if err_u:
                state.error_msg = err_u
                state.focus = ORDER.index("operator")
            elif err_p:
                state.error_msg = err_p
                state.focus = ORDER.index("export_dir")
            else:
                changes = _draft_to_changes(state.draft)
                return True, save_settings(changes, config_path=config_path)
        elif action == "close":
            return True, None
        return False, None

    if key_reader is not None:
        while True:
            layout.show(active_console, render(state, active_console))
            try:
                pressed = keys.read_key(key_reader, lowercase=False)
            except KeyboardInterrupt:
                return None
            done, result = _process_key(pressed)
            if done:
                return result

    with Live(
        get_renderable=lambda: render(state, active_console),
        console=active_console,
        screen=True,
        refresh_per_second=10,
    ) as live:
        while True:
            try:
                raw = readchar.readkey()
            except KeyboardInterrupt:
                return None
            done, result = _process_key(raw)
            live.refresh()
            if done:
                return result


if __name__ == "__main__":
    result = run_settings()
    if result:
        print(f"Settings saved · theme={result.get('theme')} · "
              f"severity={result.get('min_severity')} · "
              f"export={result.get('pdf_export_dir')}")
    else:
        print("Settings closed, no changes.")
