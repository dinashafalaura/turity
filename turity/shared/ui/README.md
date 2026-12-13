# Shared UI

Library TUI untuk semua fitur Turity. Semua layar harus memakai komponen di
sini supaya warna, jarak, header, footer, dan perilaku keyboard tetap konsisten.

> **Satu sumber kebenaran:** palette, style `t.*`, dan `resolve_theme_key()`
> berada di `theme.py`. Jangan membuat dict palette atau pembaca tombol mentah
> (`termios`/`tty`) di masing-masing layar fitur.

## Lihat semua komponen

```bash
python -m turity.shared.ui.demo            # interaktif, ←/→ pindah halaman
python -m turity.shared.ui.demo --check    # render semua halaman lalu keluar
python -m turity.shared.ui.demo --check --theme light --width 80 --height 24
```

`--check` tidak butuh terminal interaktif, jadi aman dijalankan sebelum commit
atau di CI.

## Import

```python
from turity.shared.ui import components as c
from turity.shared.ui import doto, keys, layout, theme

theme_key = theme.resolve_theme_key("Dark")
console = theme.make_console(theme_key)
```

API publik: `theme`, `layout`, `components`, `keys`, `doto`, dan `UI_VERSION`.

## Struktur modul

- `palettes.py` & `theme.py` — palet hex 4 tema + builder style `t.*`, `resolve_theme_key()`, `make_console()`
- `layout/` — paket frame layar (`chrome.py`, `header.py`, `footer.py`, `screens.py`), dire-ekspor via `layout/__init__.py`
- `keys.py` — pembaca tombol POSIX TTY / fallback non-TTY dan helper navigasi
- `doto.py` — bitmap `5x7` dan encoder `halfblock` / `quadrant` / `braille`
- `components/` — paket widget terpecah per tanggung jawab (`text.py`, `feedback.py`, `controls.py`, `containers.py`, `selectors.py`, `findings.py`, `progress_history.py`), dire-ekspor via `components/__init__.py`
- `demo/` — galeri komponen (`fixtures.py`, `pages.py`, `__init__.py`, `__main__.py`)

## Aturan wajib

1. **Jangan hardcode warna.** Pakai style token `t.*`: `t.text`, `t.text.secondary`,
   `t.muted`, `t.faint`, `t.title`, `t.label`, `t.accent`, `t.info`,
   `t.border.subtle`, `t.border`, `t.border.strong`, `t.panel.header`,
   `t.summary.strip`, `t.button.primary`, `t.button.secondary`, `t.badge.required`,
   `t.badge.elevated`, `t.sev.crit`, dan seterusnya.
2. **Jangan `print()` langsung.** Susun renderable, masukkan ke
   `layout.screen(...)` / `layout.wizard_screen(...)` / `layout.main_screen(...)`,
   lalu gambar dengan `layout.show(console, frame)`.
3. **Satu frame per layar:** header (`TOP_BAR_BOX`) dengan garis bawah tunggal,
   body, footer (`BOTTOM_BAR_BOX`) dengan garis atas tunggal.
4. **Gunakan komponen yang ada** sebelum membuat widget baru.
5. **Data lewat `shared/database`**, bukan akses file langsung dari UI.

## Template layar

```python
from turity.shared.ui import components as c, layout, theme

console = theme.make_console("dark")

body = c.card(
    c.doto_title("INPUT DIRECTORY", "Pilih folder proyek yang akan discan"),
    c.input_field("/workspace/app", heading="DIRECTORY PATH TO SCAN"),
    c.button_row([c.button("Start", "Enter", variant="primary")]),
)

frame = layout.main_screen(
    body,
    "/workspace/app",
    history_disabled=False,
    hints=[("Enter", "Start"), ("Tab", "Model"), ("H", "History")],
    center_body=True,
    width=console.width,
    height=console.height,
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
    width=console.width,
    height=console.height,
)
```

## Komponen yang tersedia

### Teks dan container

| Komponen                                                                                    | Kegunaan                                                                                   |
| ------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------ |
| `doto_title(text, subtitle=None, max_width=..., mode="auto")`                               | Judul display besar bergaya pixel-matrix `Doto` (`5x7` Half-Block / Quadrant) sesuai Figma |
| `title(text, subtitle=None, spaced=True, trailing_blank=True)`                              | Judul teks 1 baris di tengah (`spaced=False` untuk uppercase rapat)                        |
| `label(text, extra=None)`                                                                   | Label bagian kecil                                                                         |
| `section_header(left, right=None)`                                                          | Label kiri + hint kanan                                                                    |
| `card(*body, heading=None, hint=None, header_title=None, header_hint=None, padding=(1, 2))` | Panel monokrom utama; mendukung header strip penuh `#222224` (`header_title`)              |
| `modal(heading, *body, buttons=None)`                                                       | Dialog di tengah                                                                           |
| `kv_grid(pairs, columns=2)`                                                                 | Grid label/value untuk metadata                                                            |
| `banner(message, tone=..., title=..., hint=..., flat=False)`                                | Strip status info/success/warning/error (`flat=True` tanpa border)                         |
| `empty_state(message, hint=None)`                                                           | Pesan kosong di tengah                                                                     |

### Input, tombol, dan pemilih

| Komponen                                                                                 | Kegunaan                                                                                   |
| ---------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------ |
| `input_field(value, heading=..., masked=..., placeholder=..., state=..., max_width=...)` | Kotak input 4 state (`default`, `focused`, `disabled`, `error`) dengan left-truncation `…` |
| `button(text, key=None, primary=False, disabled=False, variant=None, compact=False)`     | Tombol Primary (solid `#FF0000`) / Secondary (border `#8A8A90`)                            |
| `button_row(buttons, note=None)`                                                         | Baris tombol rata kanan + catatan opsional di kiri                                         |
| `theme_preview(theme_key, selected=False)`                                               | Kartu mini preview tema dalam warna tema aslinya                                           |
| `theme_grid(selected_key, compact=False)`                                                | Grid 2×2 preview tema (otomatis fallback ke `choice_row` saat `compact=True`)              |
| `permission_row(heading, description, tag="REQUIRED", ok=None)`                          | Baris izin setup step 5 dengan flat pill badge                                             |
| `summary_bar(items, tag=None, label_text="SUMMARY", tone="info", boxed=True)`            | Ringkasan satu baris (dengan kotak `#141416` saat `boxed=True`)                            |
| `choice_row(options, selected)`                                                          | Pilihan horizontal                                                                         |
| `numbered_choice(options, selected)`                                                     | `1: LOW  2: MEDIUM ✓ ...`                                                                  |
| `radio(text, active, sub=None)`                                                          | Radio button                                                                               |
| `checkbox_item(heading, description, tag, checked)`                                      | Baris izin dengan checkbox                                                                 |
| `option_row(option, selected=False)`                                                     | Satu baris model/provider                                                                  |
| `option_list(options, selected_index=..., max_rows=..., heading=...)`                    | Daftar model yang bisa scroll                                                              |
| `setting_row(label, control, description=..., selected=...)`                             | Satu baris Settings                                                                        |
| `provider_tabs(providers, selected_index=0)`                                             | Tab Claude/ChatGPT/DeepSeek/Gemini                                                         |

### Severity, status, dan temuan

| Komponen                                                | Kegunaan                                                                                        |
| ------------------------------------------------------- | ----------------------------------------------------------------------------------------------- |
| `badge(label_text, long=False, variant=None)`           | Flat borderless pill (`REQUIRED`, `ELEVATED`, `DONE`, `PASS`, `IDLE`, `ERR`, `CRITICAL`..`LOW`) |
| `severity_summary(counts)`                              | `2 CRIT · 4 HIGH · ...`                                                                         |
| `count_severities(findings)`                            | Hitung per severity                                                                             |
| `finding_row(finding, selected=False)`                  | Satu baris daftar temuan                                                                        |
| `finding_list(findings, selected_index, max_rows=...)`  | Panel kiri layar 03                                                                             |
| `code_block(lines, start_line, flagged=..., fixed=...)` | Snippet dengan nomor baris                                                                      |
| `finding_detail(finding, theme_key)`                    | Panel kanan layar 03                                                                            |

### Progress dan history

| Komponen                                                              | Kegunaan                                                      |
| --------------------------------------------------------------------- | ------------------------------------------------------------- |
| `make_progress()`                                                     | Progress bar untuk layar 02                                   |
| `scan_label(language, path)`                                          | Teks `Analyzing [PYTHON] ...`                                 |
| `history_table(records, selected_index, max_rows=..., compact=False)` | Tabel History; `compact=True` menyembunyikan kolom durasi/PDF |
| `format_duration(seconds)`                                            | `222` -> `03m 42s`                                            |
| `scroll_window(selected, count, max_rows)`                            | Hitung `(start, end)` list yang scroll                        |

## Keyboard (`keys.py`)

`keys.read_key(key_reader=None, *, lowercase=True)` membaca input terminal secara
aman (atomic CSI/SS3/mouse/bracketed-paste/UTF-8 pada POSIX TTY, plus fallback
`sys.stdin.readline()` saat non-TTY) dan mengembalikan nama ternormalisasi:

`enter`, `esc`, `up`, `down`, `left`, `right`, `tab`, `space`, `backspace`,
`page_up`, `page_down`, `home`, `end`, `ctrl_c`, `ctrl_u`, atau satu karakter
(gunakan `lowercase=False` untuk input teks yang mempertahankan huruf besar/spasi).
Konstanta tersedia langsung di modul (`keys.ENTER`) maupun namespace `keys.Keys`.

Helper:

- `keys.raw_terminal()` — context manager mode `cbreak` untuk loop input teks.
- `keys.read_line()` — baca satu baris penuh pada mode non-TTY.
- `keys.normalize_key(raw, *, lowercase=True, raise_on_ctrl_c=True)` — normalisasi raw key.
- `keys.move_grid_selection(index, key, cols=2, total=4)` — navigasi grid 2D (mis. 2×2 theme).
- `keys.move_selection(key, index, count)` — panah naik/turun/kiri/kanan, wrap.
- `keys.move_selection_vertical(key, index, count)` — khusus daftar vertikal.
- `keys.move_selection_horizontal(key, index, count)` — khusus tab horizontal.
- `keys.is_confirm(key)` — `True` untuk Enter/Space.
- `keys.ask_text(console, prompt)` — baca satu baris penuh lewat Rich console.

## Checklist sebelum merge

- [ ] Layar memakai `layout.main_screen` / `wizard_screen` / `modal_screen` dan `theme.resolve_theme_key()`.
- [ ] Tidak ada hex color, custom palette dict, raw `termios`, atau `print()` langsung di fitur.
- [ ] Header dan footer memakai single-edge chrome dan terisi shortcut yang berfungsi.
- [ ] List panjang memakai `max_rows` + `scroll_window`.
- [ ] Data diambil lewat `turity.shared.database`.
- [ ] `python -m turity.shared.ui.demo --check` lulus di minimal 80×24 dan 100×34.
