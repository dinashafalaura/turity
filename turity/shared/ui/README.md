# Shared UI

Library TUI untuk semua fitur Turity. Semua layar harus memakai komponen di
sini supaya warna, jarak, header, footer, dan perilaku keyboard tetap konsisten.

> **Tema bukan milik modul ini.** `theme.py` dikelola oleh dev tema. Jangan
> mengubah palette, style token, atau nilai `theme` di `configs.json` dari sini.
> Gunakan saja API yang sudah tersedia.

## Lihat semua komponen

```bash
python -m turity.shared.ui.demo            # interaktif, ←/→ pindah halaman
python -m turity.shared.ui.demo --check    # render semua halaman lalu keluar
python -m turity.shared.ui.demo --check --width 80 --height 24
```

`--check` tidak butuh terminal interaktif, jadi aman dijalankan sebelum commit
atau di CI.

## Import

```python
from turity.shared.ui import components as c
from turity.shared.ui import layout, keys, theme

console = theme.make_console("dark")
```

API publik: `theme`, `layout`, `components`, `keys`, dan `UI_VERSION`.
Jangan mengimpor file internal selain empat modul tersebut.

## Aturan wajib

1. **Jangan hardcode warna.** Pakai style token `t.*`: `t.text`, `t.muted`,
   `t.faint`, `t.title`, `t.label`, `t.accent`, `t.info`, `t.border`,
   `t.button.primary`, `t.sev.crit`, dan seterusnya.
2. **Jangan `print()` langsung.** Susun renderable, masukkan ke
   `layout.screen(...)`, lalu gambar dengan `layout.show(console, layout)`.
3. **Satu frame per layar:** header di atas, body, footer berisi key hints.
4. **Gunakan komponen yang ada** sebelum membuat widget baru. Kalau memang
   butuh widget baru, taruh di `components.py` agar semua fitur bisa memakainya.
5. **Data lewat `shared/database`**, bukan file langsung.
6. **Jangan mengubah `theme.py`** tanpa koordinasi dengan pemilik tema.

## Template layar

```python
from turity.shared.ui import components as c, layout, theme

console = theme.make_console("dark")

body = c.card(
    c.title("INPUT DIRECTORY", "Pilih folder proyek yang akan discan"),
    c.input_field("/workspace/app", heading="DIRECTORY PATH TO SCAN"),
    c.button_row([c.button("Start", "Enter", primary=True)]),
)

frame = layout.main_screen(
    body,
    "/workspace/app",                  # detail tambahan di brand header
    history_disabled=False,
    hints=[("Enter", "Start"), ("Tab", "Model"), ("H", "History")],
    center_body=True,
)
layout.show(console, frame)
```

Untuk wizard:

```python
frame = layout.wizard_screen(
    body,
    step=1,
    total=5,
    hints=[("Enter", "Continue"), ("Ctrl+C", "Exit Setup")],
)
```

Untuk modal/konfirmasi:

```python
frame = layout.modal_screen(
    c.modal(
        "Export PDF",
        c.kv_grid([("Scan", "TR-006"), ("Findings", 18)]),
        buttons=[c.button("Cancel", "Esc"), c.button("Export", "Enter", primary=True)],
    ),
    hints=[("Esc", "Cancel"), ("Enter", "Export")],
)
```

## Komponen yang tersedia

### Teks dan container

| Komponen | Kegunaan |
|---|---|
| `doto_title(text, subtitle=None, max_width=..., mode="auto")` | Judul display besar bergaya pixel-matrix `Doto` (`5x7` Half-Block / Quadrant) sesuai Figma |
| `title(text, subtitle=None)` | Judul besar 1 baris di tengah |
| `label(text, extra=None)` | Label bagian kecil |
| `section_header(left, right=None)` | Label kiri + hint kanan |
| `card(*body, heading=None, hint=None)` | Panel utama tempat konten |
| `modal(heading, *body, buttons=None)` | Dialog di tengah |
| `kv_grid(pairs, columns=2)` | Grid label/value untuk metadata |
| `banner(message, tone=..., title=..., hint=...)` | Strip status info/success/warning/error |
| `empty_state(message, hint=None)` | Pesan kosong di tengah |

### Input dan kontrol

| Komponen | Kegunaan |
|---|---|
| `input_field(value, heading=..., masked=..., placeholder=...)` | Kotak input (hanya menggambar) |
| `button(text, key=None, primary=False, disabled=False)` | Tombol dengan shortcut |
| `button_row(buttons, note=None)` | Baris tombol rata kanan |
| `choice_row(options, selected)` | Pilihan horizontal |
| `numbered_choice(options, selected)` | `1: LOW  2: MEDIUM ✓ ...` |
| `radio(text, active, sub=None)` | Radio button |
| `checkbox_item(heading, description, tag, checked)` | Baris izin wizard |
| `option_row(option, selected=False)` | Satu baris model/provider |
| `option_list(options, selected_index=..., max_rows=..., heading=...)` | Daftar model yang bisa scroll |
| `setting_row(label, control, description=..., selected=...)` | Satu baris Settings |
| `provider_tabs(providers, selected_index=0)` | Tab Claude/ChatGPT/DeepSeek/Gemini |
| `summary_bar(items, tag=None)` | Ringkasan satu baris |

### Severity dan temuan

| Komponen | Kegunaan |
|---|---|
| `badge(severity, long=False)` | Tag severity berwarna |
| `severity_summary(counts)` | `2 CRIT · 4 HIGH · ...` |
| `count_severities(findings)` | Hitung per severity |
| `finding_row(finding, selected=False)` | Satu baris daftar temuan |
| `finding_list(findings, selected_index, max_rows=...)` | Panel kiri layar 03 |
| `code_block(lines, start_line, flagged=..., fixed=...)` | Snippet dengan nomor baris |
| `finding_detail(finding, theme_key)` | Panel kanan layar 03 |

### Progress dan history

| Komponen | Kegunaan |
|---|---|
| `make_progress()` | Progress bar untuk layar 02 |
| `scan_label(language, path)` | Teks `Analyzing [PYTHON] ...` |
| `history_table(records, selected_index, max_rows=..., compact=False)` | Tabel History; `compact=True` menyembunyikan kolom durasi/PDF di terminal sempit |
| `format_duration(seconds)` | `222` -> `03m 42s` |
| `scroll_window(selected, count, max_rows)` | Hitung `(start, end)` list yang scroll |

## Bentuk data

### `finding` (dari analyzer)

```python
{
    "id": "F-01",
    "title": "SQL Injection (f-string query)",
    "severity": "CRITICAL",              # CRITICAL | HIGH | MEDIUM | LOW
    "category": "Security Vulnerability", # lihat constants.CATEGORIES
    "language": "Python",
    "file": "src/auth/login.py",
    "line": 48,
    "description": "Raw user input ...",
    "snippet": ["def get_user(...):", "..."],
    "snippet_start": 46,                  # nomor baris snippet[0]
    "recommendation": ["Use bindings", "Select only ..."],
}
```

### `history record` (dari `database.read_history()`)

```python
{
    "scan_id": "TR-001",
    "date": "2026-12-01 19:24",
    "username": "luthfi.dev",
    "directory": "/workspace/app",
    "status": "DONE",                     # DONE | ERR
    "total_files": 142,
    "languages": ["Python", "HTML"],      # sudah list
    "critical": 2, "high": 4, "medium": 7, "low": 5,
    "total_findings": 18,
    "duration_seconds": 222,
    "pdf_path": "",
    "note": "",
}
```

## Keyboard

`keys.read_key()` mengembalikan nama ternormalisasi:

`enter`, `esc`, `up`, `down`, `left`, `right`, `tab`, `space`, `backspace`,
`page_up`, `page_down`, `home`, `end`, atau karakter lowercase seperti `h`.

Helper:

- `keys.move_selection(key, index, count)` — panah naik/turun/kiri/kanan, wrap.
- `keys.move_selection_vertical(key, index, count)` — khusus daftar vertikal.
- `keys.move_selection_horizontal(key, index, count)` — khusus tab horizontal.
- `keys.is_confirm(key)` — `True` untuk Enter/Space.
- `keys.ask_text(console, prompt)` — baca satu baris penuh.

Kalau `readchar` tidak terpasang, `read_key()` jatuh ke `input()` dan user
harus menekan Enter setelah setiap tombol.

## Checklist sebelum merge

- [ ] Layar memakai `layout.main_screen` / `wizard_screen` / `modal_screen`.
- [ ] Tidak ada hex color atau `print()` langsung.
- [ ] Header dan footer terisi (shortcut yang benar-benar berfungsi).
- [ ] List panjang memakai `max_rows` + `scroll_window`.
- [ ] Data diambil lewat `turity.shared.database`.
- [ ] `python -m turity.shared.ui.demo --check` lulus.
- [ ] Dicoba di minimal 80×24 dan 100×34.
