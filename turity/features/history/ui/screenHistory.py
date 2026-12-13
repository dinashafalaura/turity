"""Layar History [H] — riwayat semua sesi scan Turity.

Navigasi:
  ↑/↓        — pilih baris
  Page Up/Dn — lompat 5 baris
  Enter      — buka hasil scan yang dipilih (hanya status DONE)
  E          — ekspor PDF scan terpilih (placeholder)
  Esc        — kembali ke layar sebelumnya
"""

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

from turity.features.history.logic.historyManager import (
    get_all_records,
    get_comparison,
    get_pdf_status,
    seed_demo_records,
)
from turity.shared.database import load_config
from turity.shared.ui.theme import PALETTES

ACCENT = "#ff0000"

# Warna badge STATUS — tidak bergantung pada tema
STATUS_STYLE = {
    "DONE": ("#8cc8ff", "#0d3350"),
    "ERR":  ("#ff6b6b", "#3a0d0d"),
}


# ---------------------------------------------------------------------------
# State
# ---------------------------------------------------------------------------

class HistoryState:
    """Menyimpan state navigasi layar History.

    Atribut:
        records: list semua record riwayat dari history.csv (terbaru dulu).
        cursor:  indeks baris yang sedang dipilih.
        theme:   key tema aktif (misal 'dark', 'light').
    """
    def __init__(self, records: list[dict], theme: str = "dark"):
        self.records = records
        self.cursor  = 0
        self.theme   = theme


# ---------------------------------------------------------------------------
# Palette helper
# ---------------------------------------------------------------------------

def _get_palette(theme_id: str) -> dict:
    """Ambil palet PALETTES dan tambahkan alias key yang dipakai layar ini.

    PALETTES dari shared/ui/theme.py memakai nama berbeda dari yang
    dipakai code UI (misalnya 'text' bukan 'fg', 'border' bukan 'line').
    Fungsi ini membuat dict gabungan agar kedua konvensi bisa dipakai.
    """
    p = dict(PALETTES.get(theme_id, PALETTES["dark"]))

    # Alias konvensi code UI → key PALETTES
    p["fg"]    = p["text"]      # warna teks utama
    p["dim"]   = p["muted"]     # warna teks redup
    p["panel"] = p["surface"]   # background panel/card
    p["sel"]   = p["raised"]    # background baris terpilih
    p["link"]  = p["info"]      # warna teks path dan link
    p["line"]  = p["border"]    # warna garis/border

    return p


# ---------------------------------------------------------------------------
# Widget bersama (top bar, footer, shell)
# ---------------------------------------------------------------------------

def _two_col(left, right):
    """Grid dua kolom: kiri expand, kanan rata kanan."""
    g = Table.grid(expand=True)
    g.add_column(ratio=1)
    g.add_column(justify="right")
    g.add_row(left, right)
    return g


def _nav_button(p: dict, parts: list, active: bool) -> Panel:
    """Tombol navigasi di header (History / Settings).

    Border merah jika sedang aktif, redup jika tidak.
    """
    return Panel(
        Text.assemble(*parts),
        box=box.SQUARE,
        expand=False,
        padding=(0, 1),
        border_style="#7a1f1f" if active else p["line"],
    )


def _top_bar(p: dict, title: str, active: str) -> Group:
    """Bar atas layar dengan tombol [H] History dan Settings [?].

    Args:
        p:      palet warna aktif.
        title:  teks di tengah ('Scan History').
        active: 'history' atau 'settings' untuk menandai tab aktif.
    """
    on  = "bold white on #ff0000"
    off = f"{p['fg']} on {p['sel']}"

    hist = _nav_button(p, [
        ("◷ ",       p["dim"]),
        (" H ",      on if active == "history" else off),
        ("  History", f"bold {p['fg']}"),
    ], active == "history")

    sett = _nav_button(p, [
        ("Settings  ", p["fg"]),
        (" ? ",       on if active == "settings" else off),
        ("  ⚙",      p["dim"]),
    ], active == "settings")

    center = Text.assemble(
        ("■ ",        ACCENT),
        ("TURITY",    f"bold {p['fg']}"),
        (f"  ·  {title}", p["dim"]),
    )

    g = Table.grid(expand=True)
    g.add_column(ratio=1)
    g.add_column(ratio=1, justify="center", vertical="middle")
    g.add_column(ratio=1)
    g.add_row(hist, center, Align.right(sett))

    return Group(g, Rule(style=p["line"]))


def _footer(p: dict, hints: list[str]) -> Panel:
    """Bar bawah layar dengan petunjuk keyboard dan label TURITY TUI."""
    return Panel(
        _two_col(
            Text(" " + "  ·  ".join(hints), style=p["dim"]),
            Text("TURITY TUI · LOCAL-FIRST ", style=p["dim"]),
        ),
        box=box.HORIZONTALS,
        border_style=p["line"],
    )


def _shell(p: dict, active: str, title: str, main, actions, hints: list[str]) -> Styled:
    """Cangkang layar: gabungkan top bar, body, action bar, dan footer.

    Args:
        active:  tab yang aktif di top bar ('history' atau 'settings').
        title:   judul di tengah top bar.
        main:    konten utama (tabel atau panel).
        actions: baris tombol di bawah konten.
        hints:   list string petunjuk keyboard untuk footer.
    """
    layout = Layout()
    layout.split_column(
        Layout(_top_bar(p, title, active), size=4),
        Layout(Padding(main, (1, 4))),
        Layout(Padding(actions, (0, 4)), size=3),
        Layout(_footer(p, hints), size=3),
    )
    return Styled(layout, f"{p['fg']} on {p['bg']}")


# ---------------------------------------------------------------------------
# Widget tabel history
# ---------------------------------------------------------------------------

def _badge(status: str) -> Text:
    """Badge STATUS berwarna: ' DONE ' biru atau ' ERR  ' merah."""
    fg, bg = STATUS_STYLE.get(status, ("#ffffff", "#333333"))
    return Text(status.center(6), style=f"bold {fg} on {bg}")


def _vuln_cell(rec: dict, p: dict) -> Text:
    """Render sel VULNERABILITIES.

    Status ERR: tampilkan pesan error (timeout dsb.).
    Status DONE: '18  (2C · 4H · 7M · 5L)' dengan lebar total tetap.

    Memetakan key storage (critical, high, medium, low, total_findings, note)
    ke format tampilan yang sesuai desain Figma.
    """
    if rec.get("status") == "ERR":
        note = rec.get("note") or "Unknown error"
        msg  = f"Timeout limit ({note})" if note.replace(":", "").isdigit() else note
        return Text(msg, style=p["fg"])

    total  = rec.get("total_findings", 0)
    counts = [
        rec.get("critical", 0),
        rec.get("high",     0),
        rec.get("medium",   0),
        rec.get("low",      0),
    ]
    parts = " · ".join(f"{n}{l}" for n, l in zip(counts, "CHML"))
    return Text(f"{total:<4}({parts})", style=p["fg"])


def _window(total: int, cursor: int, height: int) -> tuple[int, int]:
    """Hitung indeks start dan end jendela scroll agar cursor selalu terlihat.

    Menjaga cursor berada di tengah jendela jika memungkinkan.
    """
    top = max(0, min(cursor - height // 2, total - height))
    return top, min(top + height, total)


def _delta_text(rec: dict, records: list[dict], cursor: int, p: dict) -> Text:
    """Buat teks perbandingan temuan dengan scan sebelumnya.

    Memanggil get_comparison() dari historyManager, lalu mewarnai
    teksnya: biru jika membaik, merah jika memburuk, redup jika sama.
    """
    comparison = get_comparison(records, cursor)
    if comparison is None:
        return Text("first scan", style=p["dim"])

    if "Improved" in comparison:
        return Text(comparison, style=p["link"])
    elif "Regressed" in comparison:
        return Text(comparison, style=STATUS_STYLE["ERR"][0])
    return Text(comparison, style=p["dim"])


def _history_table(p: dict, records: list[dict], cursor: int, start: int, end: int) -> Table:
    """Buat tabel riwayat scan untuk rentang record [start, end).

    Kolom:  bar aksen | DATE & TIME | DIRECTORY PATH | STATUS |
            VULNERABILITIES | DURATION | PDF REPORT
    Baris terpilih (cursor) diberi highlight background dan marker ▸.
    """
    t = Table(
        box=box.HORIZONTALS,
        show_edge=False,
        show_lines=True,
        expand=True,
        header_style=p["dim"],
        border_style=p["line"],
        pad_edge=False,
        padding=(0, 1),
    )
    t.add_column("",               width=1)                        # bar aksen kiri
    t.add_column("DATE & TIME",    no_wrap=True)
    t.add_column("DIRECTORY PATH", ratio=1, no_wrap=True, overflow="ellipsis")
    t.add_column("STATUS",         width=8, justify="center")
    t.add_column("VULNERABILITIES",no_wrap=True, min_width=24)
    t.add_column("DURATION",       no_wrap=True)
    t.add_column("PDF REPORT",     no_wrap=True)

    from turity.features.history.logic.historyManager import format_duration

    for i in range(start, end):
        rec = records[i]
        sel = i == cursor

        # Tanggal: storage menyimpan string, bukan datetime object
        date_str = str(rec.get("date", ""))

        t.add_row(
            Text("▌" if sel else " ", style=p["dim"]),
            Text(("▸ " if sel else "  ") + date_str,
                 style=f"bold {p['fg']}" if sel else p["fg"]),
            Text(rec.get("directory", ""),
                 style=f"bold {p['link']}" if sel else p["link"]),
            _badge(rec.get("status", "")),
            _vuln_cell(rec, p),
            Text(format_duration(rec.get("duration_seconds", 0)), style=p["dim"]),
            (Text("Exported", style=p["link"]) if rec.get("pdf_path")
             else Text("--", style=p["fg"])),
            style=f"on {p['sel']}" if sel else None,
        )

    return t


# ---------------------------------------------------------------------------
# Input handler
# ---------------------------------------------------------------------------

def handle_history(state: HistoryState, k: str) -> str | None:
    """Proses satu keystroke dan perbarui state navigasi.

    Returns:
        "open"   — Enter: buka detail scan terpilih.
        "export" — E: ekspor PDF scan terpilih.
        "back"   — Esc: kembali ke layar sebelumnya.
        None     — lanjut loop, render ulang.
    """
    n = len(state.records)

    if k == key.ESC:
        return "back"
    if k in (key.ENTER, "\n"):
        return "open"
    if k in ("e", "E"):
        return "export"
    if k == key.UP:
        state.cursor = max(0, state.cursor - 1)
    elif k == key.DOWN:
        state.cursor = min(n - 1, state.cursor + 1)
    elif k == key.PAGE_UP:
        state.cursor = max(0, state.cursor - 5)
    elif k == key.PAGE_DOWN:
        state.cursor = min(n - 1, state.cursor + 5)

    return None


# ---------------------------------------------------------------------------
# Frame builder
# ---------------------------------------------------------------------------

def render_history(state: HistoryState, console: Console) -> Styled:
    """Susun satu frame lengkap layar History siap dirender.

    Membangun top bar, tabel dengan scroll window, action bar bawah,
    dan footer dari state saat ini.
    """
    p       = _get_palette(state.theme)
    records = state.records
    n       = len(records)

    # Tinggi jendela scroll: 2 baris per row (isi + garis pemisah show_lines)
    # 17 = tinggi cangkang (top_bar 4 + padding 2 + actions 3 + footer 3 + margin 5)
    visible = max(3, (console.size.height - 17) // 2)
    start, end = _window(n, state.cursor, visible)

    count = (
        f"({n} RECORDS)" if n <= visible
        else f"({start + 1}–{end} OF {n})"
    )

    # --- band header di dalam panel ---
    band = Padding(
        _two_col(
            Text(f"SCAN HISTORY  {count}", style=f"bold {p['fg']}"),
            Text("~/.turity/history.db  ·  Press [Esc] to return", style=p["dim"]),
        ),
        (1, 2),
        style=f"on {p['sel']}",
    )

    panel = Panel(
        Group(band, Rule(style=p["line"]),
              _history_table(p, records, state.cursor, start, end)),
        box=box.SQUARE,
        padding=0,
        border_style=p["line"],
        style=f"on {p['panel']}",
    )

    # --- action bar bawah ---
    sel = records[state.cursor] if records else None

    if sel:
        # Info teks kiri: "Selected: /path (Dec 01 · Improved -7 issues vs Nov 28)"
        date_str = ""
        try:
            from datetime import datetime
            dt       = datetime.strptime(str(sel["date"])[:10], "%Y-%m-%d")
            date_str = dt.strftime("%b %d")
        except (ValueError, KeyError):
            pass

        delta = (
            Text(sel.get("note") or "error", style=STATUS_STYLE["ERR"][0])
            if sel.get("status") == "ERR"
            else _delta_text(sel, records, state.cursor, p)
        )

        info = Text.assemble(
            ("Selected: ",                    p["dim"]),
            (sel.get("directory", ""),        f"bold {p['link']}"),
            (f"  ({date_str} · " if date_str else "  (", p["dim"]),
            delta,
            (")",                             p["dim"]),
        )
    else:
        info = Text("No scan records yet.", style=p["dim"])

    open_btn = Panel(
        Text("Open Result  [Enter]", style="bold white"),
        box=box.SQUARE,
        expand=False,
        padding=(0, 2),
        border_style=ACCENT,
        style="on #ff0000",
    )
    back_btn = Panel(
        Text("Back  [Esc]", style=p["fg"]),
        box=box.SQUARE,
        expand=False,
        padding=(0, 2),
        border_style=p["line"],
        style=f"on {p['sel']}",
    )

    actions = Table.grid(expand=True, padding=(0, 1))
    actions.add_column(ratio=1, vertical="middle")
    actions.add_column()
    actions.add_column()
    actions.add_row(info, open_btn, back_btn)

    return _shell(
        p, "history", "Scan History", panel, actions,
        ["↑/↓ Select Run", "Enter Open Result", "E Export PDF", "Esc Close History"],
    )


# ---------------------------------------------------------------------------
# Runner utama
# ---------------------------------------------------------------------------

def run_history() -> dict | None:
    """Jalankan layar History secara interaktif.

    Seed data demo jika history masih kosong, muat semua record,
    lalu tampilkan layar dengan Live dan tunggu input user.

    Returns:
        dict record scan yang dipilih jika user menekan Enter (status DONE),
        None jika user menekan Esc atau tidak ada record.
    """
    seed_demo_records()
    records = get_all_records()
    config  = load_config()
    theme   = str(config.get("theme", "Dark")).lower().replace(" ", "_")
    console = Console()
    state   = HistoryState(records, theme)

    with Live(
        get_renderable=lambda: render_history(state, console),
        console=console,
        screen=True,
        refresh_per_second=10,
    ) as live:
        while True:
            action = handle_history(state, readchar.readkey())
            live.refresh()

            if action == "back":
                return None

            if action == "open":
                sel = records[state.cursor] if records else None
                if sel and sel.get("status") == "DONE":
                    return sel

            if action == "export":
                # Placeholder — akan diimplementasi di fitur report
                pass


if __name__ == "__main__":
    result = run_history()
    if result:
        print(f"Opening: {result.get('scan_id')} — {result.get('directory')}")
    else:
        print("History closed.")
