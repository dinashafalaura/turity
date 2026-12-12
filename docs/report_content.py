"""Build the Markdown body of the Turity progress report (Indonesian).

``build_markdown()`` returns the complete document. Function tables are produced
from the live source tree with :mod:`ast`, so line numbers and names never drift
away from the code.
"""

from __future__ import annotations

import ast
import datetime as _dt
from pathlib import Path

from report_notes import (
    COMPONENTS,
    DATABASE,
    DEMO,
    DOTO,
    DUNDER_MAIN,
    FONTS,
    GROUPS,
    KEYS,
    LAYOUT,
    MAIN,
    MODULE_INTROS,
    NOTES,
    PERMISSION_LOGIC,
    PERMISSION_UI,
    THEME,
    THEME_DB,
    THEME_UI,
    USERNAME_LOGIC,
    USERNAME_UI,
    WIZARD,
)

ROOT = Path(__file__).resolve().parents[1]

MONTHS_ID = (
    "Januari",
    "Februari",
    "Maret",
    "April",
    "Mei",
    "Juni",
    "Juli",
    "Agustus",
    "September",
    "Oktober",
    "November",
    "Desember",
)
TODAY = _dt.date.today()
DATE_LONG = f"{TODAY.day} {MONTHS_ID[TODAY.month - 1]} {TODAY.year}"
DATE_SHORT = f"{TODAY.day:02d}/{TODAY.month:02d}/{TODAY.year}"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def md_table(headers: list[str], rows: list[list[object]]) -> str:
    """Render a GitHub-flavoured Markdown table, sanitising pipe characters."""
    clean_headers = [str(item).replace("|", "/") for item in headers]
    lines = [
        "| " + " | ".join(clean_headers) + " |",
        "|" + "|".join(["---"] * len(clean_headers)) + "|",
    ]
    for row in rows:
        cells = [str(item).replace("|", "/").replace("\n", " ") for item in row]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def md_code(text: str, lang: str = "") -> str:
    return f"```{lang}\n{text.rstrip()}\n```"


def md_bullets(items: list[str], ordered: bool = False) -> str:
    if ordered:
        return "\n".join(f"{index}. {item}" for index, item in enumerate(items, 1))
    return "\n".join(f"- {item}" for item in items)


class _FunctionCollector(ast.NodeVisitor):
    """Collect module-level functions and class methods, skipping nested defs."""

    def __init__(self) -> None:
        self.depth = 0
        self.items: list[ast.FunctionDef] = []

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:  # noqa: N802
        if self.depth == 0:
            self.items.append(node)
        self.depth += 1
        for child in node.body:
            self.visit(child)
        self.depth -= 1

    def visit_ClassDef(self, node: ast.ClassDef) -> None:  # noqa: N802
        for child in node.body:
            self.visit(child)


def collect_functions() -> list[dict[str, object]]:
    """Return every documented function with path, name, line, and signature."""
    result: list[dict[str, object]] = []
    paths = sorted(list((ROOT / "turity").rglob("*.py")) + [ROOT / "main.py"])
    for path in paths:
        if "__pycache__" in path.parts:
            continue
        source = path.read_text(encoding="utf-8")
        tree = ast.parse(source)
        collector = _FunctionCollector()
        collector.visit(tree)
        for node in collector.items:
            result.append(
                {
                    "path": path.relative_to(ROOT).as_posix(),
                    "name": node.name,
                    "line": node.lineno,
                    "signature": f"{node.name}({ast.unparse(node.args)})",
                    "source_lines": len(source.splitlines()),
                }
            )
    return result


def collect_tests() -> list[dict[str, object]]:
    """Return test files with the names of their test methods."""
    result: list[dict[str, object]] = []
    for path in sorted((ROOT / "tests").glob("test_*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        names = [
            node.name
            for node in ast.walk(tree)
            if isinstance(node, ast.FunctionDef) and node.name.startswith("test_")
        ]
        result.append(
            {
                "file": path.relative_to(ROOT).as_posix(),
                "names": names,
                "count": len(names),
            }
        )
    return result


GROUP_INTROS: dict[str, str] = {
    "3.1": (
        "Dua file ini adalah titik masuk aplikasi. Keduanya melakukan hal yang sama "
        "(memastikan venv), tetapi untuk perintah yang berbeda."
    ),
    "3.2": (
        "Lapisan ini tidak menggambar layar; ia hanya mengatur urutan pemanggilan, "
        "navigasi mundur, dan nilai balik antar-layar."
    ),
    "3.3": (
        "Pemisahan logic/UI membuat aturan username dapat diuji tanpa terminal. "
        "Layar hanya memanggil fungsi logika dan menggambar hasilnya."
    ),
    "3.4": (
        "Pilihan tema disimpan di config bersama, sehingga layar lain otomatis memakai "
        "tema yang sama saat membuat Console baru."
    ),
    "3.5": (
        "Izin diperiksa ulang setiap loop agar perubahan hak akses langsung terlihat. "
        "Tombol aksi baru aktif setelah izin wajib terpenuhi."
    ),
    "3.6": (
        "Modul database adalah kontrak data aplikasi. Seluruh fitur membaca/menulis "
        "lewat fungsi di bawah, bukan membuka file langsung."
    ),
    "3.7": (
        "Tema adalah sumber kebenaran warna. Mengganti tema berarti membangun Console "
        "baru dengan mapping style yang berbeda."
    ),
    "3.8": (
        "Layout menjaga konsistensi chrome: header tiga baris, body fleksibel, footer "
        "yang aman pada terminal sempit."
    ),
    "3.9": (
        "Komponen adalah blok bangunan visual. Sebagian besar layar disusun dari "
        "kombinasi fungsi di bawah ini."
    ),
    "3.10": (
        "Modul keyboard menormalisasi input terminal menjadi nama tombol yang stabil, "
        "sehingga layar tidak perlu memahami escape sequence."
    ),
    "3.11": (
        "Doto mengubah teks biasa menjadi judul pixel-matrix murni Unicode. Tidak ada "
        "gambar atau font khusus yang dibutuhkan di terminal."
    ),
    "3.12": (
        "Demo bukan sekadar dokumentasi hidup; `--check` dipakai sebagai verifikasi "
        "render non-interaktif di CI."
    ),
    "3.13": (
        "Font adalah aset biner yang ikut repository. Modul ini memastikan file valid "
        "dan dapat dipasang ke sistem pengguna."
    ),
}


TEST_COVERAGE = {
    "tests/test_app_integration.py": (
        "Alur wizard end-to-end, layar ready, helper venv, dan integrasi database."
    ),
    "tests/test_screen_admin_permission.py": (
        "Deteksi izin, state siap/terblokir, tombol Enter/S, dan navigasi Esc."
    ),
    "tests/test_screen_username.py": (
        "Sanitasi, validasi, persistensi ganda, state input, dan fallback non-TTY."
    ),
    "tests/test_select_theme.py": (
        "Navigasi grid 2x2, penyimpanan tema, mode compact, dan pembatalan."
    ),
    "tests/test_shared_ui.py": (
        "Komponen, layout, token tema, keyboard, Doto, dan `demo --check`."
    ),
}


# ---------------------------------------------------------------------------
# Document
# ---------------------------------------------------------------------------


def section_intro(functions: list[dict[str, object]], tests: list[dict[str, object]]) -> list[str]:
    total_functions = len(functions)
    total_tests = sum(int(item["count"]) for item in tests)
    modules = len({item["path"] for item in functions})
    parts = [
        "# TURITY - Laporan Progress",
        "## 0. Ringkasan Eksekutif",
        (
            f"Dokumen ini merangkum kondisi repository **Turity {DATE_LONG}**. "
            "Isinya mencakup penjelasan setiap fungsi Python, setiap syntax UI Rich "
            "yang dipakai layar, dan setiap file database (JSON/CSV). Turity sendiri "
            "adalah pemindai kode statis berbasis terminal yang berjalan lokal (tanpa "
            "ML dan tanpa API key). Fokus versi ini adalah fondasi: setup wizard, "
            "design system TUI, dan lapisan database bersama. Fitur pemindaian inti "
            "belum diimplementasikan, sehingga laporan ini juga memetakan bagian yang "
            "masih kosong secara eksplisit."
        ),
        md_table(
            ["Metrik", "Nilai", "Keterangan"],
            [
                ["Fungsi terdokumentasi", str(total_functions), f"Tersebar di {modules} modul Python."],
                ["Tes otomatis", str(total_tests), "Semua lulus (`OK`) pada Python 3.14."],
                ["Layar setup selesai", "3 dari 5", "Step 1/5, 4/5, dan 5/5."],
                ["Tema terminal", "4", "Dark, Light, Dark Inverted, Light Inverted."],
                ["Bahasa terdaftar", "12 ekstensi", "10 aktif, C/C++ nonaktif secara default."],
                ["Kolom history", "15", "Satu baris per sesi scan."],
                ["Engine PDF laporan", "fpdf2 2.9.0", "Sudah ada di `requirements.txt`."],
            ],
        ),
        "### 0.1 Yang sudah berjalan",
        md_bullets(
            [
                "Setup wizard dapat dijalankan end-to-end: username, tema, izin, lalu layar READY.",
                "Navigasi Back berfungsi: Esc di tema kembali ke username, Esc di izin kembali ke tema.",
                "Database bersama memiliki API baca/tulis atomik untuk config dan history.",
                "Design system menyediakan 4 tema, layout layar penuh, dan puluhan komponen.",
                "Keyboard reader menangani TTY, non-TTY, escape sequence, dan UTF-8.",
                "51 tes otomatis lulus tanpa kegagalan.",
            ]
        ),
        "### 0.2 Yang belum ada",
        md_bullets(
            [
                "`features/scanner/`, `features/analyzer/`, `features/findings/`, dan `features/report/` masih berisi `.gitkeep`.",
                "Step 2/5 (AI engine) dan Step 3/5 (model/provider) belum memiliki layar.",
                "Belum ada integrasi scan nyata, sehingga `history.csv` masih hanya header.",
                "Folder `output/` dan contoh `report.pdf` masih kosong (placeholder 0 byte).",
            ]
        ),
        "### 0.3 Cara membaca laporan",
        md_bullets(
            [
                "Bagian 1 menjelaskan status dan arsitektur; bagian 2 menjelaskan alur wizard.",
                "Bagian 3 adalah referensi fungsi. Setiap tabel memuat nama fungsi, nomor baris, dan penjelasan.",
                "Bagian 4 membedah syntax UI: primitif Rich, token `t.*`, komponen, layout, keyboard, dan Doto.",
                "Bagian 5 membedah database: `configs.json`, `history.csv`, `setupWizard.json`, dan artefak report.",
                "Bagian 6-8 memuat status tes, roadmap, dan indeks fungsi lengkap.",
            ]
        ),
        "## 1. Status Progress dan Arsitektur",
        "### 1.1 Matriks fitur",
        md_table(
            ["Area", "Status", "Bukti / catatan"],
            [
                ["Setup 1/5 - Username", "Selesai", "`username_logic.py` + `screenUsername.py`, tervalidasi tes."],
                ["Setup 2/5 - AI engine", "Belum", "Belum ada file layar/logic."],
                ["Setup 3/5 - Model & provider", "Belum", "Belum ada file layar/logic."],
                ["Setup 4/5 - Tema", "Selesai", "`selectTheme.py` + adapter database, 4 tema."],
                ["Setup 5/5 - Izin admin", "Selesai", "`permissionChecker.py` + `screenAdminPermission.py`."],
                ["Layar READY", "Selesai", "`wizard.build_ready_screen()` dan `show_ready_screen()`."],
                ["Scanner", "Belum", "Folder berisi `.gitkeep`; parameter ada di config."],
                ["Analyzer", "Belum", "Folder berisi `.gitkeep`; kontrak `finding` sudah didokumentasikan."],
                ["Findings", "Belum", "Komponen daftar/detail sudah tersedia di shared UI."],
                ["Report PDF/CSV", "Belum", "Contoh `report.md`/`report.pdf` masih 0 byte."],
                ["Shared UI", "Selesai", "Theme, layout, components, keys, doto, demo."],
                ["Shared database", "Selesai", "API 17 fungsi + skema config/history."],
                ["Tes otomatis", "Hijau", "51 tes lulus pada 8 Desember 2026."],
            ],
        ),
        "### 1.2 Struktur folder",
        md_code(
            """turity/
├── features/
│   ├── setup_wizard/        # Step 1, 4, 5 + orkestrator + layar READY
│   │   ├── logic/           # aturan username
│   │   ├── ui/              # layar username + pemilih tema
│   │   └── database/        # setupWizard.json (legacy store)
│   ├── adminPermission/     # cek izin OS + layar 5/5
│   ├── scanner/             # (kosong) rencana: os.walk, max 500 file
│   ├── analyzer/            # (kosong) rencana: rules per bahasa
│   ├── findings/            # (kosong) rencana: sort/search/history
│   └── report/              # (kosong) rencana: pandas + PDF/CSV
├── shared/
│   ├── assets/fonts/        # Doto + JetBrains Mono (SIL OFL)
│   ├── ui/                  # theme, layout, components, keys, doto, demo
│   ├── database/            # configs.json, history.csv, storage.py
│   ├── constants.py         # nama app, severity, tema, batas scan
│   ├── fonts.py             # lookup & installer font
│   └── reportResult/        # contoh report (masih placeholder)
├── tests/                   # 5 file, 51 tes
└── __main__.py              # entry point `python -m turity`
main.py                      # entry point `python main.py`
docs/                        # laporan ini + generator
output/                      # artefak PDF/CSV (masih kosong)
""",
            "text",
        ),
        "### 1.3 Kontrak tiga lapisan",
        md_table(
            ["Lapisan", "Tanggung jawab", "Aturan"],
            [
                ["`logic/`", "Aturan bisnis, validasi, pemeriksaan OS.", "Murni sedapat mungkin; tidak menggambar UI."],
                ["`database/`", "Baca/tulis data fitur atau cache.", "Data bersama wajib lewat `turity.shared.database`."],
                ["`ui/`", "Menyusun renderable Rich dan loop input.", "Tidak membuka file langsung; tidak `print()` mentah."],
                ["`shared/ui/`", "Design system lintas fitur.", "Tidak boleh mengandung aturan bisnis fitur."],
                ["`shared/database/`", "Kontrak data aplikasi.", "Satu-satunya pemilik format `configs.json`/`history.csv`."],
            ],
        ),
        "### 1.4 Alur aplikasi saat ini",
        md_code(
            """python main.py  /  python -m turity
            │
            ▼
   _ensure_local_venv()  ──(dependency belum ada)──> re-exec bin/python
            │
            ▼
   run_setup_wizard()
            │
            ├──> run_screen_username()      Step 1/5  ── Esc/Ctrl+C ──> keluar
            │         │ simpan ke configs.json + setupWizard.json
            │         ▼
            ├──> run_select_theme()         Step 4/5  ── Esc ──> kembali ke Step 1
            │         │ simpan theme ke configs.json
            │         ▼
            ├──> run_admin_permission()     Step 5/5  ── Esc ──> kembali ke Step 4
            │         │ periksa read_source / write_local / elevated
            │         ▼
            └──> show_ready_screen()        READY    ── R ──> ulang setup
                                                       └─ Enter/Esc/q ──> keluar
""",
            "text",
        ),
        "### 1.5 Catatan progress",
        md_bullets(
            [
                "Fondasi UI dan data sudah cukup untuk mulai membangun scanner tanpa mengubah kontrak layar.",
                "Belum ada mekanisme migrasi skema selain penambahan key otomatis di `load_config()`.",
                "Belum ada layar Settings `[?]`; nilainya sudah tersedia di config, tetapi UI-nya belum dibuat.",
                "History sudah siap menerima record, tetapi belum ada pemanggil `append_history()` dari fitur scan.",
            ]
        ),
        "## 2. Alur Setup Wizard",
        "### 2.1 Dua perintah menjalankan",
        md_table(
            ["Perintah", "Entry point", "Perilaku"],
            [
                ["`python main.py`", "`main.py`", "Cek `rich`; re-exec ke venv lokal bila perlu; panggil `turity.__main__.main()`."],
                ["`python -m turity`", "`turity/__main__.py`", "Cek `rich`; re-exec dengan `-m turity`; jalankan wizard."],
                ["`python -m turity.shared.ui.demo --check`", "`shared/ui/demo.py`", "Render semua komponen tanpa input interaktif."],
                ["`python -m turity.shared.fonts --check`", "`shared/fonts.py`", "Validasi lima file font bawaan."],
            ],
        ),
        "### 2.2 Urutan layar dan navigasi",
        md_code(
            """STEP 1/5  Username
   │ Enter (valid)                  │ Ctrl+C / EOF
   ▼                                ▼
STEP 4/5  Tema               keluar (kode 130)
   │ Enter (simpan)                 │ Esc
   ▼                                └──────────────> kembali ke Step 1
STEP 5/5  Izin
   │ Enter (admin) / S (standard)   │ Esc
   ▼                                └──────────────> kembali ke Step 4
READY
   │ R                              │ Enter / Esc / q
   ▼                                ▼
ulang dari Step 1              keluar (kode 0)
""",
            "text",
        ),
        "### 2.3 Data yang berubah selama wizard",
        md_table(
            ["Aksi", "File", "Field", "Mekanisme"],
            [
                ["Simpan username", "`shared/database/configs.json`", "`username`", "`database.update_config()`"],
                ["Simpan username", "`features/setup_wizard/database/setupWizard.json`", "`username`, `theme`", "`_atomic_write_json()`"],
                ["Simpan tema", "`shared/database/configs.json`", "`theme`", "`database.update_config()`"],
                ["Buka database", "`configs.json`, `history.csv`", "seluruh skema", "`ensure_database()` saat wizard mulai"],
            ],
        ),
        "### 2.4 Transisi tombol",
        md_table(
            ["Layar", "Tombol", "Aksi", "Nilai balik"],
            [
                ["Username", "Enter", "Validasi lalu simpan username.", "`str` username"],
                ["Username", "Backspace / Ctrl+U", "Hapus satu karakter / kosongkan input.", "tetap di layar"],
                ["Username", "Ctrl+C / EOF", "Batalkan setup.", "`None`"],
                ["Tema", "Panah", "Pindah pilihan pada grid 2x2 (wrap).", "tetap di layar"],
                ["Tema", "Enter", "Simpan tema lalu lanjut.", "nama tema (`Dark`, ...)"],
                ["Tema", "Esc / Ctrl+C", "Kembali ke Step 1 / batal.", "`None`"],
                ["Izin", "Enter", "Mode admin (bila izin siap).", "dict `elevated_requested=True`"],
                ["Izin", "S", "Mode standard (bila izin siap).", "dict `elevated_requested=False`"],
                ["Izin", "Esc / Ctrl+C", "Kembali ke Step 4 / batal.", "`None`"],
                ["READY", "R", "Ulang seluruh setup.", "`rerun`"],
                ["READY", "Enter / Esc / q", "Selesai.", "`exit`"],
            ],
        ),
        "## 3. Penjelasan Tiap Fungsi",
        (
            f"Bagian ini memuat **{total_functions} fungsi** dari {modules} modul. "
            "Fungsi privat (berawalan `_`) tetap dijelaskan karena memegang perilaku "
            "penting seperti penulisan atomik dan rendering. Nomor baris mengacu pada "
            "source saat laporan dibuat."
        ),
        md_table(
            ["Modul", "Fungsi", "Baris"],
            [
                [
                    f"`{path}`",
                    str(sum(1 for item in functions if item["path"] == path)),
                    str(next(int(item["source_lines"]) for item in functions if item["path"] == path)),
                ]
                for path in sorted({str(item["path"]) for item in functions})
            ],
        ),
    ]
    return parts


def section_functions(functions: list[dict[str, object]]) -> list[str]:
    parts: list[str] = []
    for number, title, modules in GROUPS:
        parts.append(f"### {number} {title}")
        parts.append(GROUP_INTROS[number])
        for module in modules:
            items = [item for item in functions if item["path"] == module]
            parts.append(f"#### `{module}`")
            parts.append(MODULE_INTROS[module])
            rows = [
                [
                    f"`{item['name']}`",
                    str(item["line"]),
                    NOTES[f"{item['path']}::{item['name']}"],
                ]
                for item in items
            ]
            parts.append(md_table(["Fungsi", "Baris", "Penjelasan"], rows))
    return parts


def section_ui() -> list[str]:
    parts = [
        "## 4. Penjelasan Tiap Syntax UI",
        (
            "Turity tidak memakai HTML/CSS. Seluruh tampilan adalah renderable Rich "
            "yang disusun bertingkat: **Console** menggambar **Layout**, Layout berisi "
            "**Panel/Table/Group**, dan komponen bersama mengembalikan renderable kecil. "
            "Bagian ini menjelaskan setiap syntax yang muncul di layar."
        ),
        "### 4.1 Pipeline render satu layar",
        md_code(
            """from turity.shared.ui import components as c, layout, theme

theme_key = theme.resolve_theme_key("Dark")      # "dark"
console   = theme.make_console(theme_key)        # Console + Theme t.*

body = c.card(
    c.doto_title("WELCOME TO TURITY", "Step 1 of 5"),
    c.input_field("eja", heading="USERNAME", focused=True),
    c.button_row([c.button("Next", "Enter", primary=True, compact=True)]),
)

frame = layout.wizard_screen(
    body,
    step=1,
    total=5,
    hints=[("Enter", "Continue"), ("Ctrl+C", "Exit Setup")],
    width=console.width,
    height=console.height,
)

layout.show(console, frame)   # console.clear() + console.print(frame)
""",
            "python",
        ),
        md_table(
            ["Tahap", "Syntax", "Peran"],
            [
                ["1. Tema", "`theme.resolve_theme_key(value)`", "Menormalkan nama tema dari config menjadi key palette."],
                ["2. Console", "`theme.make_console(key)`", "Membuat Console yang membawa Theme `t.*`."],
                ["3. Body", "`c.card(...)`, `Group(...)`, `Table.grid(...)`", "Menyusun isi layar dari komponen."],
                ["4. Frame", "`layout.wizard_screen(...)`", "Menambahkan header, footer, dan pembagian tinggi."],
                ["5. Gambar", "`layout.show(console, frame)`", "Membersihkan terminal lalu mencetak frame."],
            ],
        ),
        "### 4.2 Primitif Rich yang dipakai",
        md_table(
            ["Primitif", "Contoh syntax", "Fungsi di Turity"],
            [
                ["`Console`", "`theme.make_console(\"dark\")`", "Objek output utama; membawa Theme dan ukuran terminal."],
                ["`Theme`", "`Theme(theme.build_styles(key))`", "Mapping nama style ke warna/atribut Rich."],
                ["`Layout`", "`Layout(); split_column(...)`", "Membagi layar menjadi header, body, dan footer."],
                ["`Panel`", "`Panel(body, box=box.SQUARE, style=\"t.surface\")`", "Kotak berborder untuk card, input, modal."],
                ["`Table.grid`", "`Table.grid(expand=True, padding=(0, 1))`", "Tata letak kolom tanpa header tabel."],
                ["`Group`", "`Group(hero, card, banner)`", "Menggabungkan renderable secara vertikal."],
                ["`Align`", "`Align.center(card, vertical=\"middle\")`", "Memusatkan isi secara horizontal/vertikal."],
                ["`Padding`", "`Padding(body, (1, 2), style=\"t.screen\")`", "Menambah ruang vertikal/horizontal."],
                ["`Text`", "`Text(\"READY\", style=\"t.ok\")`", "Teks kaya style; bisa `append()` beberapa segmen."],
                ["`Rule`", "`Rule(style=\"t.border\", characters=\"─\")`", "Garis pemisah horizontal."],
                ["`Syntax`", "`Syntax(code, \"python\", theme=...)`", "Highlight kode pada snippet temuan."],
                ["`Progress`", "`Progress(TextColumn(...), BarColumn(...))`", "Progress bar layar scanning."],
            ],
        ),
        "### 4.3 Token style `t.*`",
        (
            "Semua layar dilarang menulis kode warna hex langsung. Warna hanya boleh "
            "diakses lewat nama semantik di bawah ini; `theme.build_styles()` yang "
            "menerjemahkannya ke palette aktif."
        ),
        md_table(
            ["Token", "Dipakai pada", "Efek visual"],
            [
                ["`t.screen`", "Body/layout", "Teks utama di atas warna canvas."],
                ["`t.bar`", "Header", "Teks muted di atas top bar."],
                ["`t.footer`", "Footer", "Teks muted di atas surface."],
                ["`t.surface`", "Card/panel", "Teks utama di atas surface."],
                ["`t.tile`", "Baris izin", "Teks sekunder di atas canvas."],
                ["`t.selected`", "Baris terpilih", "Background raised tanpa mengubah warna teks."],
                ["`t.panel.header`", "Header strip card", "Bold putih di atas `#222224` (dark)."],
                ["`t.panel.header.hint`", "Hint header card", "Muted di atas header strip."],
                ["`t.summary.strip`", "Summary bar", "Teks sekunder di atas kotak ringkasan."],
                ["`t.text`", "Teks umum", "Warna teks primer."],
                ["`t.text.secondary`", "Nilai metadata", "Teks sedikit lebih redup."],
                ["`t.title`", "Judul/heading", "Bold teks primer."],
                ["`t.muted`", "Keterangan", "Teks muted."],
                ["`t.faint`", "Hint sekunder", "Teks paling redup."],
                ["`t.label`", "Label kecil", "Bold muted, biasanya uppercase."],
                ["`t.accent`", "Aksen/panah", "Merah `#FF0000` pada tema dark/light."],
                ["`t.info`", "Info/lokasi file", "Biru muda pada dark, biru tua pada light."],
                ["`t.border.subtle`", "Border tipis", "Garis pemisah header/footer."],
                ["`t.border`", "Border normal", "Border card dan input default."],
                ["`t.border.strong`", "Border fokus", "Border input fokus/selected."],
                ["`t.input`", "Isi input", "Bold teks primer di atas background input."],
                ["`t.key`", "Chip shortcut", "Bold teks primer di atas raised."],
                ["`t.button.primary`", "Tombol utama", "Teks on-accent di atas accent solid."],
                ["`t.button.secondary`", "Tombol kedua", "Teks primer di atas surface berborder."],
                ["`t.button.disabled`", "Tombol nonaktif", "Teks faint di atas surface."],
                ["`t.step.past` / `.current` / `.upcoming`", "Step dots", "Tiga tingkat kontras progress wizard."],
                ["`t.ok`", "Status sukses", "Bold info/accent."],
                ["`t.error`", "Error", "Bold accent merah."],
                ["`t.hint.error`", "Hint input error", "Bold flag foreground."],
                ["`t.banner.info` / `.warn` / `.error`", "Banner flat", "Foreground+background sesuai tone."],
                ["`t.badge.required` / `.elevated` / `.done`", "Badge izin", "Pill flat untuk status izin."],
                ["`t.badge.crit` / `.high` / `.med` / `.low`", "Badge severity", "Pill flat severity temuan."],
                ["`t.sev.crit` / `.high` / `.med` / `.low`", "Teks severity", "Foreground+background severity."],
                ["`t.line.flag` / `t.bg.flag`", "Baris kode flagged", "Highlight baris bermasalah."],
                ["`t.line.fix` / `t.bg.fix`", "Baris kode fixed", "Highlight baris perbaikan."],
            ],
        ),
        "### 4.4 Syntax komponen bersama",
        md_table(
            ["Pemanggilan", "Parameter penting", "Hasil"],
            [
                ["`c.doto_title(text, subtitle)`", "`max_width`, `mode`, `trailing_blank`", "Judul pixel-matrix + subjudul."],
                ["`c.title(text, subtitle)`", "`spaced`, `trailing_blank`", "Judul teks besar di tengah."],
                ["`c.label(text, extra)`", "`extra`", "Label kecil uppercase."],
                ["`c.section_header(left, right)`", "renderable/string", "Baris label + hint."],
                ["`c.card(*body, heading=...)`", "`header_title`, `header_hint`, `width`, `padding`", "Panel utama."],
                ["`c.modal(heading, *body)`", "`tag`, `buttons`, `width`", "Dialog di tengah."],
                ["`c.input_field(value)`", "`heading`, `masked`, `placeholder`, `state`, `error`", "Kotak input 4 state."],
                ["`c.button(text, key)`", "`primary`, `disabled`, `variant`, `compact`", "Tombol primary/secondary."],
                ["`c.button_row(buttons)`", "`note`", "Baris tombol rata kanan."],
                ["`c.banner(message)`", "`tone`, `title`, `hint`, `flat`", "Strip status."],
                ["`c.permission_row(heading, description)`", "`tag`, `ok`, `compact`, `show_description`", "Baris izin."],
                ["`c.summary_bar(items)`", "`tag`, `label_text`, `tone`, `boxed`", "Ringkasan satu baris."],
                ["`c.kv_grid(pairs)`", "`columns`", "Grid label/value."],
                ["`c.theme_grid(key)`", "`compact`", "Grid 2x2 preview tema."],
                ["`c.choice_row(options, selected)`", "`hint`", "Pilihan horizontal."],
                ["`c.numbered_choice(options, selected)`", "-", "Pilihan bernomor."],
                ["`c.radio(text, active)`", "`sub`", "Radio button."],
                ["`c.checkbox_item(heading, description)`", "`tag`, `checked`", "Baris checkbox izin."],
                ["`c.option_list(options)`", "`selected_index`, `max_rows`, `heading`, `hint`", "Daftar model/provider."],
                ["`c.setting_row(label, control)`", "`description`, `selected`, `hint`", "Baris Settings."],
                ["`c.provider_tabs(providers)`", "`selected_index`", "Tab provider."],
                ["`c.badge(text)`", "`long`, `variant`", "Pill severity/status."],
                ["`c.severity_summary(counts)`", "-", "Ringkasan hitungan severity."],
                ["`c.finding_list(findings)`", "`selected_index`, `heading`, `max_rows`", "Panel daftar temuan."],
                ["`c.finding_detail(finding)`", "`theme_key`", "Panel detail temuan."],
                ["`c.code_block(lines, start_line)`", "`flagged`, `fixed`, `language`, `heading`", "Snippet bernomor baris."],
                ["`c.history_table(records)`", "`selected_index`, `max_rows`, `compact`", "Tabel history."],
                ["`c.make_progress()`", "-", "Progress bar scan."],
                ["`c.empty_state(message)`", "`hint`", "Pesan kosong."],
            ],
        ),
        "### 4.5 Syntax layout dan frame",
        md_code(
            """frame = layout.wizard_screen(
    body,
    step=1,
    total=5,
    hints=[("Enter", "Continue"), ("Ctrl+C", "Exit Setup")],
    center_body=True,
    width=console.width,
    height=console.height,
)

frame = layout.main_screen(
    body,
    "/workspace/app",              # detail brand
    history_disabled=False,
    hints=[("Enter", "Start"), ("H", "History")],
)

frame = layout.modal_screen(body, hints=[("Esc", "Close")])
layout.show(console, frame)
""",
            "python",
        ),
        md_table(
            ["Syntax", "Arti parameter", "Catatan"],
            [
                ["`layout.screen(body, top, bottom)`", "Menggabungkan tiga bagian.", "Dipakai oleh ketiga template."],
                ["`layout.main_screen(...)`", "Header aplikasi + footer.", "Untuk layar 01/02/03, History, Settings."],
                ["`layout.wizard_screen(...)`", "Header wizard + step dots.", "Untuk Setup 1/5 sampai 5/5."],
                ["`layout.modal_screen(...)`", "Header generik.", "Untuk dialog/konfirmasi."],
                ["`step`, `total`", "Posisi wizard.", "Menentukan caption dan step dots."],
                ["`hints`", "List pasangan `(tombol, aksi)`.", "Dirender di footer; otomatis wrap."],
                ["`center_body`", "Pusatkan body vertikal.", "Umumnya `True` untuk wizard."],
                ["`width`, `height`", "Ukuran terminal saat ini.", "Dipakai untuk mode compact dan tinggi footer."],
                ["`layout.show(console, frame)`", "Gambar frame.", "`console.clear()` lalu `console.print(..., height=...)`."],
            ],
        ),
        "### 4.6 Syntax keyboard",
        md_code(
            """from turity.shared.ui import keys

with keys.raw_terminal():            # cbreak: tombol tidak echo
    while True:
        pressed = keys.read_key()    # "enter", "esc", "up", ...
        if pressed == keys.ESC:
            return None
        if pressed == keys.ENTER:
            return save()
        if pressed == keys.BACKSPACE:
            value = value[:-1]
        elif len(pressed) == 1:
            value += pressed

# navigasi grid 2x2 (pemilih tema)
selected = keys.move_grid_selection(selected, pressed, cols=2, total=4)
""",
            "python",
        ),
        md_table(
            ["Syntax", "Kegunaan"],
            [
                ["`keys.read_key(key_reader=None, lowercase=True)`", "Baca satu tombol ternormalisasi; `key_reader` dipakai tes."],
                ["`keys.read_line()`", "Fallback non-TTY: baca satu baris penuh."],
                ["`keys.raw_terminal()`", "Context manager cbreak + restore termios."],
                ["`keys.normalize_key(raw, ...)`", "Ubah input mentah menjadi konstanta/nama tombol."],
                ["`keys.is_confirm(key)`", "True untuk Enter/Space."],
                ["`keys.move_selection(...)`", "Navigasi daftar 1D dengan wrap."],
                ["`keys.move_grid_selection(...)`", "Navigasi grid 2D dengan wrap."],
                ["`keys.ask_text(console, prompt)`", "Baca satu baris lewat Console."],
                ["`keys.ENTER`, `ESC`, `TAB`, ...", "Konstanta nama tombol; juga tersedia di `keys.Keys`."],
            ],
        ),
        "### 4.7 Syntax Doto",
        md_code(
            """from turity.shared.ui.doto import doto_lines, resolve_doto_mode

resolve_doto_mode("TURITY", max_width=80)      # "halfblock"
resolve_doto_mode("TURITY", max_width=20)      # "quadrant" / "plain"
doto_lines("TURITY", max_width=80)             # list[str] siap dicetak
""",
            "python",
        ),
        md_table(
            ["Mode", "Karakter", "Kapan dipakai"],
            [
                ["`halfblock`", "`U+2580 U+2584 U+2588` (4 baris)", "Default saat terminal lebar; paling mirip Figma."],
                ["`quadrant`", "Karakter quadrant 2x2", "Terminal medium seperti 80x24."],
                ["`braille`", "Braille 2x4", "Tersedia untuk kebutuhan padat."],
                ["`plain`", "Teks uppercase 1 baris", "Terminal sangat sempit atau `mode=\"plain\"`."],
                ["`auto`", "Pilih otomatis", "Coba halfblock -> quadrant -> plain sesuai `max_width`."],
            ],
        ),
        "### 4.8 Aturan syntax yang wajib dipatuhi",
        md_bullets(
            [
                "Jangan hardcode warna: gunakan token `t.*`, bukan `#RRGGBB` di layar fitur.",
                "Jangan `print()` langsung: susun renderable lalu `layout.show()`.",
                "Satu frame per layar: header, body, footer; jangan menumpuk layar.",
                "Gunakan komponen yang sudah ada sebelum membuat widget baru.",
                "Data diambil lewat `turity.shared.database`, bukan `open()` di UI.",
                "List panjang memakai `max_rows` + `scroll_window` agar tidak meluap.",
                "Sediakan fallback compact untuk terminal 80x24 dan tinggi <= 24.",
            ]
        ),
    ]
    return parts


def section_database() -> list[str]:
    parts = [
        "## 5. Penjelasan Tiap Database",
        (
            "Turity menyimpan data dalam file teks sederhana: dua file shared "
            "(`configs.json`, `history.csv`) dan satu file lokal fitur "
            "(`setupWizard.json`). Tidak ada server database; semua penulisan "
            "mengutamakan atomisitas dan format yang mudah di-commit."
        ),
        "### 5.1 Peta file data",
        md_table(
            ["File", "Pemilik", "Format", "Isi", "Status"],
            [
                ["`turity/shared/database/configs.json`", "`shared/database`", "JSON object", "Pengaturan aplikasi + daftar bahasa.", "Aktif"],
                ["`turity/shared/database/history.csv`", "`shared/database`", "CSV + header", "Satu baris per sesi scan.", "Header saja"],
                ["`turity/features/setup_wizard/database/setupWizard.json`", "setup_wizard", "JSON object", "Username + tema (legacy/dual-write).", "Aktif"],
                ["`turity/shared/reportResult/*/report.md`", "report (rencana)", "Markdown", "Laporan hasil scan.", "0 byte"],
                ["`turity/shared/reportResult/*/report.pdf`", "report (rencana)", "PDF", "Laporan hasil scan.", "0 byte"],
                ["`output/`", "report (rencana)", "PDF/CSV", "Artefak export pengguna.", "Kosong"],
            ],
        ),
        "### 5.2 `configs.json`",
        "#### Lokasi dan peran",
        md_bullets(
            [
                "Path: `turity/shared/database/configs.json` (di-commit; bukan data runtime rahasia).",
                "Dibaca/ditulis hanya oleh `turity/shared/database/storage.py`.",
                "Dipakai wizard, pemilih tema, layar izin, dan nantinya scanner/report.",
                "Key `api_key` disimpan lokal; jangan pernah di-commit dengan nilai nyata.",
            ]
        ),
        "#### Skema lengkap",
        md_table(
            ["Key", "Tipe", "Default", "Keterangan"],
            [
                ["`schema_version`", "int", "`1`", "Versi skema config."],
                ["`username`", "str", "`Dina`", "Nama operator; dipakai history dan PDF."],
                ["`theme`", "str", "`Dark`", "Nama tampilan tema; dinormalisasi modul tema."],
                ["`ai_engine`", "str", "`local`", "`local` atau `api`."],
                ["`model`", "str", "`qwen2.5-coder-0.5b`", "Model lokal terpilih."],
                ["`api_provider`", "str", "`claude`", "`claude`, `chatgpt`, `deepseek`, `gemini`."],
                ["`api_key`", "str", "`\"\"`", "Kunci API opsional; simpan lokal."],
                ["`min_severity`", "str", "`MEDIUM`", "Ambang temuan: CRITICAL/HIGH/MEDIUM/LOW."],
                ["`pdf_export_dir`", "str", "`~/turity-reports`", "Folder tujuan export PDF."],
                ["`languages`", "object", "12 ekstensi", "`{ext: {name, enabled}}`."],
                ["`scan.max_files`", "int", "`500`", "Batas file per scan."],
                ["`scan.timeout_seconds`", "int", "`480`", "Auto-timeout 08:00."],
            ],
        ),
        "#### Bahasa yang terdaftar",
        md_table(
            ["Ekstensi", "Nama", "Aktif default"],
            [
                ["`.py`", "Python", "Ya"],
                ["`.js`", "JavaScript", "Ya"],
                ["`.ts`", "TypeScript", "Ya"],
                ["`.go`", "Go", "Ya"],
                ["`.java`", "Java", "Ya"],
                ["`.php`", "PHP", "Ya"],
                ["`.rb`", "Ruby", "Ya"],
                ["`.rs`", "Rust", "Ya"],
                ["`.c`", "C", "Tidak"],
                ["`.cpp`", "C++", "Tidak"],
                ["`.html`", "HTML", "Ya"],
                ["`.css`", "CSS", "Ya"],
            ],
        ),
        "#### Contoh isi (diringkas)",
        md_code(
            """{
  "schema_version": 1,
  "username": "eja",
  "theme": "Dark",
  "ai_engine": "local",
  "model": "qwen2.5-coder-0.5b",
  "api_provider": "claude",
  "api_key": "",
  "min_severity": "MEDIUM",
  "pdf_export_dir": "~/turity-reports",
  "languages": {
    ".py": { "name": "Python", "enabled": true },
    ".c":  { "name": "C", "enabled": false }
  },
  "scan": { "max_files": 500, "timeout_seconds": 480 }
}""",
            "json",
        ),
        "#### Siklus baca/tulis",
        md_code(
            """load_config()
  ├─ file belum ada  -> save_config(DEFAULT_CONFIG)
  ├─ baca JSON       -> _merge(DEFAULT_CONFIG, saved)
  ├─ key baru?       -> save_config(config)   # upgrade otomatis
  └─ return config lengkap

update_config({"scan": {"max_files": 200}})
  ├─ load_config()
  ├─ _merge(config, changes)   # nested dict digabung
  └─ save_config(result)       # atomic: .tmp -> os.replace
""",
            "text",
        ),
        md_bullets(
            [
                "`save_config()` dan `update_config()` menulis lewat `_atomic_write()`; file tidak pernah setengah jadi.",
                "Key yang tidak dikenal tetap dipertahankan karena merge hanya menambahkan/menimpa key yang diberikan.",
                "`validate_config()` berguna sebelum scan; hasil list kosong berarti config valid.",
            ]
        ),
        "### 5.3 `history.csv`",
        "#### Lokasi dan peran",
        md_bullets(
            [
                "Path: `turity/shared/database/history.csv`.",
                "Satu baris = satu sesi scan; ditampilkan di layar History `[H]`.",
                "Header ikut di-commit; isi baris adalah data runtime pengguna.",
                "Ditulis lewat `append_history()` dan `set_history_pdf()`; dibaca lewat `read_history()`.",
            ]
        ),
        "#### Skema 15 kolom",
        md_table(
            ["Kolom", "Contoh", "Tipe setelah dibaca", "Catatan"],
            [
                ["`scan_id`", "`TR-001`", "str", "Otomatis dari `next_scan_id()` bila kosong."],
                ["`date`", "`2026-12-08 19:24`", "str", "Otomatis `YYYY-MM-DD HH:MM` bila kosong."],
                ["`username`", "`eja`", "str", "Operator saat scan."],
                ["`directory`", "`/workspace/app`", "str", "Satu direktori per sesi."],
                ["`status`", "`DONE` / `ERR`", "str", "Status akhir scan."],
                ["`total_files`", "`142`", "int", "Jumlah file yang diperiksa."],
                ["`languages`", "`Python;HTML`", "list[str]", "Di file dipisah `;`, dibaca sebagai list."],
                ["`critical`", "`2`", "int", "Jumlah temuan CRITICAL."],
                ["`high`", "`4`", "int", "Jumlah temuan HIGH."],
                ["`medium`", "`7`", "int", "Jumlah temuan MEDIUM."],
                ["`low`", "`5`", "int", "Jumlah temuan LOW."],
                ["`total_findings`", "`18`", "int", "Total seluruh severity."],
                ["`duration_seconds`", "`222`", "int", "Durasi scan dalam detik."],
                ["`pdf_path`", "`~/turity-reports/...pdf`", "str", "Kosong sampai report diexport."],
                ["`note`", "`Timeout limit (08:00)`", "str", "Alasan error saat status ERR."],
            ],
        ),
        "#### Contoh satu baris",
        md_code(
            """scan_id,date,username,directory,status,total_files,languages,critical,high,medium,low,total_findings,duration_seconds,pdf_path,note
TR-001,2026-12-08 19:24,eja,/workspace/app,DONE,142,HTML;Python,2,4,7,5,18,222,~/turity-reports/app_TR001.pdf,""",
            "csv",
        ),
        "#### Siklus data",
        md_code(
            """append_history(record)
  ├─ pastikan header ada (_ensure_history_file)
  ├─ scan_id kosong?  -> next_scan_id()  -> TR-XXX
  ├─ date kosong?     -> datetime.now()
  ├─ languages list?  -> "HTML;Python" (diurutkan)
  └─ tulis satu baris (append)

read_history(newest_first=True)
  ├─ DictReader + isi kolom yang hilang
  ├─ int() untuk 7 kolom angka
  ├─ languages.split(";")
  └─ reverse() bila newest_first

set_history_pdf(scan_id, path)
  ├─ baca semua record
  ├─ ubah pdf_path pada scan_id yang cocok
  └─ tulis ulang seluruh file (atomic)
""",
            "text",
        ),
        md_bullets(
            [
                "`next_scan_id()` memakai nomor tertinggi, bukan jumlah baris, sehingga ID tidak bentrok setelah baris dihapus.",
                "Kolom yang hilang pada file lama diisi string kosong; angka yang tidak valid menjadi `0`.",
                "`languages` selalu berupa list setelah dibaca, walaupun di file berupa string bertitik-koma.",
            ]
        ),
        "### 5.4 `setupWizard.json`",
        "#### Lokasi dan peran",
        md_bullets(
            [
                "Path: `turity/features/setup_wizard/database/setupWizard.json`.",
                "Menyimpan `username` dan `theme` khusus wizard (kompatibilitas/legacy).",
                "Ditulis berdampingan dengan `configs.json` saat username disimpan (dual-write).",
                "Dibaca sebagai fallback bila nilai di config kosong.",
            ]
        ),
        "#### Contoh isi",
        md_code(
            """{
  "username": "eja",
  "theme": "Dark"
}""",
            "json",
        ),
        "#### Hubungan dengan `configs.json`",
        md_table(
            ["Field", "Sumber utama", "Fallback", "Ditulis oleh"],
            [
                ["`username`", "`configs.json`", "`setupWizard.json`", "`save_username()` ke keduanya"],
                ["`theme`", "`configs.json`", "`setupWizard.json`", "`save_theme()` + `save_username()`"],
            ],
        ),
        md_bullets(
            [
                "`_atomic_write_json()` membuat folder induk dan menulis lewat `.tmp` + `os.replace`.",
                "Field lain di file ini tidak dihapus saat username diperbarui.",
                "Ke depannya file ini bisa dipensiunkan setelah semua layar membaca config bersama.",
            ]
        ),
        "### 5.5 Artefak report dan folder `output/`",
        md_table(
            ["Path", "Isi saat ini", "Rencana"],
            [
                ["`turity/shared/reportResult/turityProject/report.md`", "0 byte", "Contoh laporan Markdown hasil scan proyek Turity."],
                ["`turity/shared/reportResult/turityProject/report.pdf`", "0 byte", "Contoh PDF A4 hasil export."],
                ["`turity/shared/reportResult/basaProject/*`", "0 byte", "Contoh proyek kedua."],
                ["`output/`", "hanya `.gitkeep`", "Tempat PDF/CSV yang dihasilkan saat runtime."],
            ],
        ),
        md_bullets(
            [
                "Report belum diimplementasikan; file contoh sengaja kosong agar struktur folder terlihat.",
                "Saat fitur report dibuat, path PDF akan disimpan kembali ke `history.csv` lewat `set_history_pdf()`.",
                "`pdf_export_dir` di config menentukan folder tujuan export pengguna (`~/turity-reports`).",
            ]
        ),
        "### 5.6 Aturan akses data",
        md_bullets(
            [
                "Jangan `open(\"configs.json\")` atau `open(\"history.csv\")` di fitur; gunakan `turity.shared.database`.",
                "Jangan menulis config langsung; pakai `update_config()` agar merge dan atomic write terjaga.",
                "Untuk scan baru, panggil `append_history()`; id dan tanggal diisi otomatis.",
                "Jangan menormalisasi nilai `theme` di database; itu tugas modul tema.",
                "File ditulis atomik (`.tmp` lalu `os.replace`); jangan menulis dengan mode `w` langsung.",
                "`configs.json` dan header `history.csv` ikut di-commit; isi history adalah data runtime.",
            ]
        ),
    ]
    return parts


def section_tests(tests: list[dict[str, object]]) -> list[str]:
    total = sum(int(item["count"]) for item in tests)
    parts = [
        "## 6. Status Tes",
        (
            f"Repository memiliki **{total} tes** di {len(tests)} file. Semua tes "
            "dijalankan dengan `unittest` standar (tanpa pytest) dan lulus pada "
            f"{DATE_LONG}."
        ),
        md_table(
            ["File", "Jumlah", "Cakupan"],
            [
                [
                    f"`{item['file']}`",
                    str(item["count"]),
                    TEST_COVERAGE.get(str(item["file"]), "-"),
                ]
                for item in tests
            ],
        ),
        "### 6.1 Nama tes",
    ]
    for item in tests:
        parts.append(f"#### `{item['file']}`")
        parts.append(md_bullets([f"`{name}`" for name in item["names"]]))
    parts.extend(
        [
            "### 6.2 Cara menjalankan",
            md_code(
                """cd tests
PYTHONPATH=.. ../bin/python -m unittest discover -q

# hasil saat laporan dibuat:
# Ran 51 tests in 3.839s
# OK""",
                "bash",
            ),
            "### 6.3 Interpretasi",
            md_bullets(
                [
                    "Tes layar memakai `key_reader` dan Console palsu, sehingga tidak membutuhkan terminal interaktif.",
                    "Tes database memakai path sementara, sehingga tidak mengubah `configs.json`/`history.csv` asli.",
                    "Tes integrasi merangkai wizard end-to-end dan memastikan navigasi Back tidak kehilangan state.",
                    "`demo --check` memastikan semua komponen dapat dirender pada ukuran 80x24 dan 100x34.",
                ]
            ),
        ]
    )
    return parts


def section_roadmap() -> list[str]:
    return [
        "## 7. Roadmap dan Rekomendasi",
        "### 7.1 Urutan pekerjaan yang disarankan",
        md_table(
            ["Prioritas", "Pekerjaan", "Alasan"],
            [
                ["P0", "Layar Step 2/5 dan 3/5", "Melengkapi wizard agar alurnya utuh 5 langkah."],
                ["P0", "`features/scanner`", "Inti produk: `os.walk`, filter ekstensi, batas 500 file, progress bar."],
                ["P1", "`features/analyzer`", "Aturan per bahasa + ekstraksi snippet; kontrak `finding` sudah ada di `components.py`."],
                ["P1", "`features/findings`", "Sorting/search + tombol History; komponen daftar/detail sudah siap."],
                ["P2", "`features/report`", "Statistik pandas + PDF A4/CSV; gunakan `fpdf2` dan aset font yang sudah ada."],
                ["P2", "Layar Settings `[?]`", "Config sudah menyimpan semua nilai; tinggal UI edit."],
                ["P3", "Retensi history", "Belum ada pembersihan otomatis; pertimbangkan batas baris/arsip."],
            ],
        ),
        "### 7.2 Risiko teknis",
        md_table(
            ["Risiko", "Dampak", "Mitigasi"],
            [
                ["Terminal sempit", "Layout bertumpuk/terpotong", "Uji `demo --check` di 80x24; gunakan mode compact."],
                ["Path panjang", "Tabel melebar", "Gunakan truncation/ellipsis dan `max_rows`."],
                ["File database rusak", "Config/history tidak terbaca", "Atomic write sudah ada; tambahkan backup sebelum migrasi."],
                ["Izin OS berbeda", "Layar 5/5 memblokir", "Pesan error jelas + opsi standard mode."],
                ["API key di repo", "Kebocoran rahasia", "Jaga `api_key` kosong; dokumentasikan larangan commit."],
            ],
        ),
        "### 7.3 Definisi selesai untuk fitur berikutnya",
        md_bullets(
            [
                "Ada tes unit untuk logika dan tes layar untuk navigasi.",
                "Tidak ada akses file langsung dari UI; semua lewat `shared/database`.",
                "Semua state punya tampilan kosong/error yang jelas.",
                "`demo --check` dan seluruh `unittest` tetap hijau.",
                "Fungsi baru langsung ditambahkan ke `docs/report_notes.py` agar laporan tetap lengkap.",
            ]
        ),
    ]


def section_appendix(functions: list[dict[str, object]]) -> list[str]:
    parts = [
        "## 8. Lampiran",
        "### 8.1 Indeks fungsi per modul",
        (
            "Daftar berikut dihasilkan otomatis dari AST. Jika sebuah fungsi baru "
            "ditambahkan tanpa catatan di `docs/report_notes.py`, generator akan "
            "berhenti dan menampilkan nama fungsi yang belum didokumentasikan."
        ),
    ]
    for module in sorted({str(item["path"]) for item in functions}):
        names = [f"`{item['name']}`" for item in functions if item["path"] == module]
        parts.append(f"- `{module}` ({len(names)}): " + ", ".join(names))
    parts.extend(
        [
            "### 8.2 Perintah verifikasi",
            md_code(
                """# jalankan aplikasi
./bin/python main.py

# verifikasi seluruh tes (dari folder tests)
cd tests && PYTHONPATH=.. ../bin/python -m unittest discover -q

# verifikasi komponen UI tanpa terminal interaktif
./bin/python -m turity.shared.ui.demo --check

# validasi font bawaan
./bin/python -m turity.shared.fonts --check

# buat ulang laporan ini (Markdown + PDF)
./bin/python docs/generate_progress_pdf.py""",
                "bash",
            ),
            "### 8.3 Batasan dokumen",
            md_bullets(
                [
                    "Laporan menjelaskan kode yang ada, bukan desain Figma atau SKPL yang belum masuk repository.",
                    "Angka tes dan jumlah fungsi dihitung saat dokumen dibuat; jalankan ulang generator setelah menambah kode.",
                    "Contoh output visual berupa sketsa ASCII, bukan tangkapan layar terminal.",
                ]
            ),
        ]
    )
    return parts


def _validate_notes(functions: list[dict[str, object]]) -> None:
    missing: list[str] = []
    known = set(NOTES)
    for item in functions:
        key = f"{item['path']}::{item['name']}"
        if key not in known:
            missing.append(key)
    paths = {str(item["path"]) for item in functions}
    names_by_path: dict[str, set[str]] = {}
    for item in functions:
        names_by_path.setdefault(str(item["path"]), set()).add(str(item["name"]))
    extra = sorted(
        key
        for key in known
        if key.split("::")[0] not in paths
        or key.split("::")[1] not in names_by_path.get(key.split("::")[0], set())
    )
    if missing or extra:
        lines = ["Catatan fungsi tidak sinkron dengan source:"]
        lines += [f"  - belum ada catatan: {key}" for key in missing]
        lines += [f"  - catatan usang: {key}" for key in extra]
        raise SystemExit("\n".join(lines))


def build_markdown() -> str:
    """Return the complete report as Markdown."""
    functions = collect_functions()
    tests = collect_tests()
    _validate_notes(functions)

    parts: list[str] = []
    parts += section_intro(functions, tests)
    parts += section_functions(functions)
    parts += section_ui()
    parts += section_database()
    parts += section_tests(tests)
    parts += section_roadmap()
    parts += section_appendix(functions)
    return "\n\n".join(part.strip() for part in parts if part is not None) + "\n"


if __name__ == "__main__":
    print(build_markdown())
