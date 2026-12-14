# Turity

Scanner kode statis berbasis terminal (TUI) untuk berbagai bahasa pemrograman — **local-first**, tanpa API key, dan tanpa dependensi ML.

---

## 1. Instalasi & Menjalankan

Setelah terpasang, kamu cukup mengetik `turity` di terminal dari direktori mana saja untuk langsung membuka aplikasi.

### A. Instalasi Cepat (via `curl` / PowerShell)

> **Catatan:** Script installer (`install.sh` / `install.ps1`) akan membuat environment terisolasi, menginstal dependensi & font bawaan, lalu mendaftarkan perintah `turity` ke `PATH`.

**Linux / macOS:**
```bash
curl -fsSL https://raw.githubusercontent.com/dinashafalaura/turity/main/install.sh | bash
```

**Windows (PowerShell):**
```powershell
irm https://raw.githubusercontent.com/dinashafalaura/turity/main/install.ps1 | iex
```

Jika perintah `turity` belum langsung terbaca, buka ulang terminal atau pastikan `~/.local/bin` (Linux/macOS) sudah masuk ke `PATH`.

### B. Instalasi Manual (Development / Dari Source)

```bash
git clone https://github.com/dinashafalaura/turity.git turityEnv
cd turityEnv
python3 -m venv .
source bin/activate          # Windows: Scripts\activate
pip install -r requirements.txt
python -m turity.shared.fonts --install   # Instal font Doto & JetBrains Mono
```

Agar bisa langsung mengetik `turity` dari mana saja (Linux/macOS):
```bash
mkdir -p ~/.local/bin
printf '#!/usr/bin/env bash\nexec "%s/bin/python" -m turity "$@"\n' "$(pwd)" > ~/.local/bin/turity
chmod +x ~/.local/bin/turity
```

> **Tips Terminal:** Atur font terminal (atau `terminal.integrated.fontFamily` di VS Code) ke **`JetBrains Mono`** agar TUI dan banner `Doto` tampil rapi sesuai desain.

### C. Menjalankan Aplikasi

```bash
turity            # Jalankan setup saat pertama kali, lalu masuk ke Homepage
turity --setup    # Jalankan ulang Setup Wizard 5 langkah
```

*(Atau `python -m turity` / `python -m turity --setup` jika menjalankan dari dalam virtualenv repo.)*

**Alur penggunaan singkat:**
1. **Setup Wizard** (sekali di awal) — atur username, tema (`Dark`, `Light`, `Dark Inverted`, `Light Inverted`), dan izin akses direktori.
2. **Homepage** — ketik path direktori lalu tekan `Enter` untuk langsung memindai; tekan `H` untuk **History** atau `?` untuk **Settings** (saat input kosong).
3. **Scanning** — menampilkan progres file dan deteksi tech stack; tekan `Esc` 2× (atau `Ctrl+C`) untuk membatalkan.
4. **Scan Result** — menampilkan ringkasan jumlah file dan breakdown per bahasa; tekan `Enter` / `Esc` untuk kembali ke Homepage.

---

## 2. Arsitektur File & Modul

Setiap fitur di dalam `turity/features/` dipisahkan menjadi tiga layer yang jelas:

- `logic/`: aturan bisnis, validasi, dan pemrosesan data (tanpa print/render TUI).
- `database/`: adaptor penyimpanan khusus fitur; config global dan riwayat scan tetap terpusat di `turity/shared/database/`.
- `ui/`: rendering Rich dan loop input keyboard.

```text
turity/
├── __main__.py               # Entry point CLI (`turity` / `python -m turity`, flag `--setup`)
├── features/
│   ├── homepage/             # Layar utama: input path, shortcut [H] History & [?] Settings
│   ├── setup_wizard/         # Wizard 5 langkah pertama kali (`setup_complete`)
│   ├── scanner/              # Traversal direktori (`os.walk`), deteksi tech stack & hitung file
│   ├── scan_result/          # Ringkasan hasil scan (total file & breakdown per bahasa)
│   ├── history/              # Layar riwayat scan [H]
│   ├── settings/             # Layar konfigurasi runtime [?] (username, severity, export dir, tema)
│   ├── analyzer/             # (Planned) Aturan analisis per bahasa
│   ├── findings/             # (Planned) Daftar, sortir, dan filter temuan
│   └── report/               # (Planned) Statistik pandas & ekspor laporan PDF A4
└── shared/                   # Kode & aset bersama untuk seluruh fitur
    ├── assets/fonts/         # Font SIL OFL Doto & JetBrains Mono (.ttf)
    ├── constants.py          # Nama app, tema, severities, daftar ekstensi, EXCLUDED_DIRS, manifest stack
    ├── fonts.py              # Path font bersama & CLI `--install`
    ├── database/             # Storage API terpusat (configs.json & history.csv di ~/.turity/)
    └── ui/                   # Design system: palettes, theme, layout, components, keys, doto, demo
tests/                        # Suite unit & integrasi (`unittest`)
docs/                         # Dokumen SKPL, desain UI/UX, dan catatan implementasi
```

### Penyimpanan Data Runtime

Data pengguna disimpan di luar folder proyek agar konfigurasi tetap aman saat update:

- `~/.turity/configs.json` — konfigurasi dari Setup Wizard & `[?] Settings`.
- `~/.turity/history.csv` — catatan riwayat setiap sesi scan, dibaca oleh `[H] History`.
- `~/turity-reports/` — direktori default untuk output laporan PDF.

Semua fitur **wajib** mengakses data tersebut melalui `turity.shared.database` (jangan membuka file `~/.turity/` secara langsung).

---

## 3. Panduan Kontribusi

### Alur Branch & Pull Request

1. Buat branch baru dari `main` dengan format `feat/<fitur>/<nama>/v1` (atau `fix/<topik>`).
2. Kerjakan perubahan hanya pada ruang lingkup fitur/modul terkait.
3. Pastikan seluruh tes dan pengecekan lulus sebelum membuka PR.

### Konvensi Kode & UI

- **Penamaan:** gunakan `snake_case` untuk paket, modul, fungsi, dan variabel; `PascalCase` untuk class; `UPPER_SNAKE_CASE` untuk konstanta.
- **Typing:** gunakan `from __future__ import annotations` dan built-in generics (`list[str]`, `dict[str, int]`, `str | None`).
- **Ekspor paket:** setiap paket/subpaket memakai import eksplisit dan `__all__` di `__init__.py` (hindari lazy `__getattr__`).
- **Shared UI:** bangun layar menggunakan `turity.shared.ui` (`components as c`, `layout`, `keys`, `theme`) dan token warna `t.*` — jangan hardcode warna hex di fitur. Lihat [turity/shared/ui/README.md](turity/shared/ui/README.md) dan [turity/shared/database/README.md](turity/shared/database/README.md).
- **Konstanta bersama:** tambahkan daftar ekstensi, `EXCLUDED_DIRS`, manifest stack, atau konstanta lintas-fitur di `turity/shared/constants.py`.

### Verifikasi Sebelum Commit / PR

Jalankan perintah berikut di root repo:

```bash
python -m compileall -q turity
python -m unittest discover -s tests -v
python -m turity.shared.ui.demo --check
git diff --check
```
