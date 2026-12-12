# TURITY - Laporan Progress

## 0. Ringkasan Eksekutif

Dokumen ini merangkum kondisi repository **Turity 8 Desember 2026**. Isinya mencakup penjelasan setiap fungsi Python, setiap syntax UI Rich yang dipakai layar, dan setiap file database (JSON/CSV). Turity sendiri adalah pemindai kode statis berbasis terminal yang berjalan lokal (tanpa ML dan tanpa API key). Fokus versi ini adalah fondasi: setup wizard, design system TUI, dan lapisan database bersama. Fitur pemindaian inti belum diimplementasikan, sehingga laporan ini juga memetakan bagian yang masih kosong secara eksplisit.

| Metrik | Nilai | Keterangan |
|---|---|---|
| Fungsi terdokumentasi | 149 | Tersebar di 17 modul Python. |
| Tes otomatis | 51 | Semua lulus (`OK`) pada Python 3.14. |
| Layar setup selesai | 3 dari 5 | Step 1/5, 4/5, dan 5/5. |
| Tema terminal | 4 | Dark, Light, Dark Inverted, Light Inverted. |
| Bahasa terdaftar | 12 ekstensi | 10 aktif, C/C++ nonaktif secara default. |
| Kolom history | 15 | Satu baris per sesi scan. |
| Engine PDF laporan | fpdf2 2.9.0 | Sudah ada di `requirements.txt`. |

### 0.1 Yang sudah berjalan

- Setup wizard dapat dijalankan end-to-end: username, tema, izin, lalu layar READY.
- Navigasi Back berfungsi: Esc di tema kembali ke username, Esc di izin kembali ke tema.
- Database bersama memiliki API baca/tulis atomik untuk config dan history.
- Design system menyediakan 4 tema, layout layar penuh, dan puluhan komponen.
- Keyboard reader menangani TTY, non-TTY, escape sequence, dan UTF-8.
- 51 tes otomatis lulus tanpa kegagalan.

### 0.2 Yang belum ada

- `features/scanner/`, `features/analyzer/`, `features/findings/`, dan `features/report/` masih berisi `.gitkeep`.
- Step 2/5 (AI engine) dan Step 3/5 (model/provider) belum memiliki layar.
- Belum ada integrasi scan nyata, sehingga `history.csv` masih hanya header.
- Folder `output/` dan contoh `report.pdf` masih kosong (placeholder 0 byte).

### 0.3 Cara membaca laporan

- Bagian 1 menjelaskan status dan arsitektur; bagian 2 menjelaskan alur wizard.
- Bagian 3 adalah referensi fungsi. Setiap tabel memuat nama fungsi, nomor baris, dan penjelasan.
- Bagian 4 membedah syntax UI: primitif Rich, token `t.*`, komponen, layout, keyboard, dan Doto.
- Bagian 5 membedah database: `configs.json`, `history.csv`, `setupWizard.json`, dan artefak report.
- Bagian 6-8 memuat status tes, roadmap, dan indeks fungsi lengkap.

## 1. Status Progress dan Arsitektur

### 1.1 Matriks fitur

| Area | Status | Bukti / catatan |
|---|---|---|
| Setup 1/5 - Username | Selesai | `username_logic.py` + `screenUsername.py`, tervalidasi tes. |
| Setup 2/5 - AI engine | Belum | Belum ada file layar/logic. |
| Setup 3/5 - Model & provider | Belum | Belum ada file layar/logic. |
| Setup 4/5 - Tema | Selesai | `selectTheme.py` + adapter database, 4 tema. |
| Setup 5/5 - Izin admin | Selesai | `permissionChecker.py` + `screenAdminPermission.py`. |
| Layar READY | Selesai | `wizard.build_ready_screen()` dan `show_ready_screen()`. |
| Scanner | Belum | Folder berisi `.gitkeep`; parameter ada di config. |
| Analyzer | Belum | Folder berisi `.gitkeep`; kontrak `finding` sudah didokumentasikan. |
| Findings | Belum | Komponen daftar/detail sudah tersedia di shared UI. |
| Report PDF/CSV | Belum | Contoh `report.md`/`report.pdf` masih 0 byte. |
| Shared UI | Selesai | Theme, layout, components, keys, doto, demo. |
| Shared database | Selesai | API 17 fungsi + skema config/history. |
| Tes otomatis | Hijau | 51 tes lulus pada 8 Desember 2026. |

### 1.2 Struktur folder

```text
turity/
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
```

### 1.3 Kontrak tiga lapisan

| Lapisan | Tanggung jawab | Aturan |
|---|---|---|
| `logic/` | Aturan bisnis, validasi, pemeriksaan OS. | Murni sedapat mungkin; tidak menggambar UI. |
| `database/` | Baca/tulis data fitur atau cache. | Data bersama wajib lewat `turity.shared.database`. |
| `ui/` | Menyusun renderable Rich dan loop input. | Tidak membuka file langsung; tidak `print()` mentah. |
| `shared/ui/` | Design system lintas fitur. | Tidak boleh mengandung aturan bisnis fitur. |
| `shared/database/` | Kontrak data aplikasi. | Satu-satunya pemilik format `configs.json`/`history.csv`. |

### 1.4 Alur aplikasi saat ini

```text
python main.py  /  python -m turity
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
```

### 1.5 Catatan progress

- Fondasi UI dan data sudah cukup untuk mulai membangun scanner tanpa mengubah kontrak layar.
- Belum ada mekanisme migrasi skema selain penambahan key otomatis di `load_config()`.
- Belum ada layar Settings `[?]`; nilainya sudah tersedia di config, tetapi UI-nya belum dibuat.
- History sudah siap menerima record, tetapi belum ada pemanggil `append_history()` dari fitur scan.

## 2. Alur Setup Wizard

### 2.1 Dua perintah menjalankan

| Perintah | Entry point | Perilaku |
|---|---|---|
| `python main.py` | `main.py` | Cek `rich`; re-exec ke venv lokal bila perlu; panggil `turity.__main__.main()`. |
| `python -m turity` | `turity/__main__.py` | Cek `rich`; re-exec dengan `-m turity`; jalankan wizard. |
| `python -m turity.shared.ui.demo --check` | `shared/ui/demo.py` | Render semua komponen tanpa input interaktif. |
| `python -m turity.shared.fonts --check` | `shared/fonts.py` | Validasi lima file font bawaan. |

### 2.2 Urutan layar dan navigasi

```text
STEP 1/5  Username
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
```

### 2.3 Data yang berubah selama wizard

| Aksi | File | Field | Mekanisme |
|---|---|---|---|
| Simpan username | `shared/database/configs.json` | `username` | `database.update_config()` |
| Simpan username | `features/setup_wizard/database/setupWizard.json` | `username`, `theme` | `_atomic_write_json()` |
| Simpan tema | `shared/database/configs.json` | `theme` | `database.update_config()` |
| Buka database | `configs.json`, `history.csv` | seluruh skema | `ensure_database()` saat wizard mulai |

### 2.4 Transisi tombol

| Layar | Tombol | Aksi | Nilai balik |
|---|---|---|---|
| Username | Enter | Validasi lalu simpan username. | `str` username |
| Username | Backspace / Ctrl+U | Hapus satu karakter / kosongkan input. | tetap di layar |
| Username | Ctrl+C / EOF | Batalkan setup. | `None` |
| Tema | Panah | Pindah pilihan pada grid 2x2 (wrap). | tetap di layar |
| Tema | Enter | Simpan tema lalu lanjut. | nama tema (`Dark`, ...) |
| Tema | Esc / Ctrl+C | Kembali ke Step 1 / batal. | `None` |
| Izin | Enter | Mode admin (bila izin siap). | dict `elevated_requested=True` |
| Izin | S | Mode standard (bila izin siap). | dict `elevated_requested=False` |
| Izin | Esc / Ctrl+C | Kembali ke Step 4 / batal. | `None` |
| READY | R | Ulang seluruh setup. | `rerun` |
| READY | Enter / Esc / q | Selesai. | `exit` |

## 3. Penjelasan Tiap Fungsi

Bagian ini memuat **149 fungsi** dari 17 modul. Fungsi privat (berawalan `_`) tetap dijelaskan karena memegang perilaku penting seperti penulisan atomik dan rendering. Nomor baris mengacu pada source saat laporan dibuat.

| Modul | Fungsi | Baris |
|---|---|---|
| `main.py` | 1 | 35 |
| `turity/__main__.py` | 2 | 44 |
| `turity/features/adminPermission/logic/permissionChecker.py` | 4 | 64 |
| `turity/features/adminPermission/ui/screenAdminPermission.py` | 4 | 209 |
| `turity/features/setup_wizard/logic/screenUsernameLogic/username_logic.py` | 7 | 150 |
| `turity/features/setup_wizard/ui/screenUsernameInput/screenUsername.py` | 5 | 212 |
| `turity/features/setup_wizard/ui/selectTheme/database/storage.py` | 2 | 14 |
| `turity/features/setup_wizard/ui/selectTheme/ui/selectTheme.py` | 3 | 139 |
| `turity/features/setup_wizard/wizard.py` | 3 | 157 |
| `turity/shared/database/storage.py` | 17 | 314 |
| `turity/shared/fonts.py` | 6 | 169 |
| `turity/shared/ui/components.py` | 40 | 971 |
| `turity/shared/ui/demo.py` | 12 | 476 |
| `turity/shared/ui/doto.py` | 8 | 267 |
| `turity/shared/ui/keys.py` | 16 | 382 |
| `turity/shared/ui/layout.py` | 15 | 273 |
| `turity/shared/ui/theme.py` | 4 | 309 |

### 3.1 Entry point

Dua file ini adalah titik masuk aplikasi. Keduanya melakukan hal yang sama (memastikan venv), tetapi untuk perintah yang berbeda.

#### `main.py`

Pintu masuk paling luar. File ini sengaja tipis: memastikan dependency tersedia, lalu menyerahkan kendali ke paket `turity`.

| Fungsi | Baris | Penjelasan |
|---|---|---|
| `_ensure_local_venv` | 11 | Mengecek apakah `rich` dapat diimpor. Jika belum, proses dijalankan ulang memakai Python dari venv lokal (`bin/python`, `bin/python3`, atau `Scripts/python.exe`) supaya `python main.py` tetap bekerja tanpa aktivasi venv manual. |

#### `turity/__main__.py`

Entry point paket sekaligus tempat pertama yang dijalankan saat memakai `python -m turity`.

| Fungsi | Baris | Penjelasan |
|---|---|---|
| `_ensure_local_venv` | 11 | Versi yang sama untuk `python -m turity`; setelah re-exec, modul dijalankan ulang dengan interpreter venv agar seluruh dependency tersedia. |
| `main` | 31 | Entry point CLI: memastikan venv, menjalankan `run_setup_wizard()`, lalu mengembalikan kode 0 saat sukses atau 130 saat dibatalkan (Ctrl+C). |

### 3.2 Orkestrasi setup wizard

Lapisan ini tidak menggambar layar; ia hanya mengatur urutan pemanggilan, navigasi mundur, dan nilai balik antar-layar.

#### `turity/features/setup_wizard/wizard.py`

Orkestrator yang menyatukan layar-layar setup menjadi satu alur dengan navigasi maju/mundur dan layar ringkasan akhir.

| Fungsi | Baris | Penjelasan |
|---|---|---|
| `build_ready_screen` | 22 | Menyusun layar ringkasan setelah setup: judul Doto (atau teks saat compact), `kv_grid` berisi username/tema/model/folder, banner READY, dan tombol Re-run/Finish. Lebar kartu dan padding menyesuaikan ukuran terminal. |
| `show_ready_screen` | 79 | Memuat config, membuat Console sesuai tema aktif, menggambar layar siap, lalu membaca satu tombol. `r` mengembalikan `rerun`; Enter/Esc/q mengembalikan `exit`. |
| `run_setup_wizard` | 111 | Orkestrator utama: Step 1 (username) -> Step 4 (tema) -> Step 5 (izin) -> Ready, dengan navigasi Back dan loop re-run. Mengembalikan dict berisi username/tema, atau `None` bila pengguna keluar. |

### 3.3 Setup 1/5 - Username

Pemisahan logic/UI membuat aturan username dapat diuji tanpa terminal. Layar hanya memanggil fungsi logika dan menggambar hasilnya.

#### `turity/features/setup_wizard/logic/screenUsernameLogic/username_logic.py`

Lapisan logika murni untuk Setup 1/5: sanitasi, validasi, pemilihan nama default, dan penyimpanan ganda ke `configs.json` + `setupWizard.json`.

| Fungsi | Baris | Penjelasan |
|---|---|---|
| `random_default_username` | 36 | Memilih satu nama Sunda/Jawa secara acak dari `SUNDANESE_JAVANESE_NAMES`; menerima `random.Random` agar hasil bisa deterministik di tes. |
| `sanitize_username` | 42 | Mengubah nilai menjadi string lalu memangkas spasi awal/akhir (`.strip()`); `None` menjadi string kosong. |
| `validate_username` | 49 | Memvalidasi username: tidak boleh kosong dan tidak boleh mengandung karakter kontrol (ASCII < 32, DEL, atau C1). Mengembalikan `(ok, cleaned, error)`. |
| `_atomic_write_json` | 65 | Menulis JSON ke file sementara `*.tmp` lalu `os.replace()` agar file tidak pernah setengah jadi; folder induk dibuat otomatis bila belum ada. |
| `load_wizard_data` | 80 | Membaca `setupWizard.json`. File tidak ada menghasilkan `{}`; isi yang bukan objek JSON memunculkan `ValueError`. |
| `load_initial_state` | 92 | Menggabungkan config bersama dan `setupWizard.json` untuk menentukan username awal (fallback nama acak bila kosong/placeholder `Dina`) dan theme key yang sudah dinormalisasi. |
| `save_username` | 118 | Memvalidasi lalu menyimpan username ke dua tempat: `configs.json` lewat `database.update_config()` dan `setupWizard.json` secara atomik, sambil mempertahankan field lain. |

#### `turity/features/setup_wizard/ui/screenUsernameInput/screenUsername.py`

Layar Rich untuk Setup 1/5. Semua elemen visual memakai komponen bersama; file ini hanya mengatur layout, state input, dan loop tombol.

| Fungsi | Baris | Penjelasan |
|---|---|---|
| `make_screen_console` | 39 | Membuat `rich.Console` bertema Turity; keyword tambahan diteruskan ke Console (misalnya `width`/`height`) untuk pengujian. |
| `_ensure_console_theme` | 46 | Jika Console yang diberikan pemanggil belum memiliki style `t.*`, tema Turity di-push agar warna tetap konsisten. |
| `build_screen` | 54 | Menyusun frame Setup 1/5: hero Doto, input username (state fokus/error), banner error, tombol Next, lalu `layout.wizard_screen`. Ukuran kartu dan mode judul menyesuaikan lebar/tinggi terminal. |
| `run_screen_username` | 115 | Loop interaktif Setup 1/5. Mode TTY membaca per tombol (Enter, Backspace, Ctrl+U, karakter); mode non-TTY membaca satu baris. Mengembalikan username tersimpan atau `None` saat Ctrl+C/EOF. |
| `main` | 202 | Entry point mandiri layar 1/5; mengembalikan 0 saat sukses dan 130 saat dibatalkan. |

### 3.4 Setup 4/5 - Tema terminal

Pilihan tema disimpan di config bersama, sehingga layar lain otomatis memakai tema yang sama saat membuat Console baru.

#### `turity/features/setup_wizard/ui/selectTheme/database/storage.py`

Adapter tipis antara layar pemilihan tema dan database bersama. Tidak ada format file yang diduplikasi di sini.

| Fungsi | Baris | Penjelasan |
|---|---|---|
| `load_theme` | 6 | Membaca nilai `theme` dari config bersama; default `Dark` bila belum ada. |
| `save_theme` | 12 | Menyimpan nama tema pilihan lewat `database.update_config({'theme': ...})`. |

#### `turity/features/setup_wizard/ui/selectTheme/ui/selectTheme.py`

Layar Setup 4/5: grid preview empat tema, navigasi 2x2, dan penyimpanan pilihan ke config.

| Fungsi | Baris | Penjelasan |
|---|---|---|
| `_ensure_console_theme` | 31 | Memastikan Console eksternal memiliki style `t.*` dengan mem-push theme Turity bila belum ada. |
| `build_select_theme_screen` | 39 | Menyusun frame Setup 4/5: hero, grid 2x2 `theme_grid` (atau `choice_row` saat compact), tombol Back/Apply, dan footer hint. |
| `run_select_theme` | 82 | Loop pemilihan tema dengan panah pada grid 2x2. Enter menyimpan nama tema dan mengembalikannya; Esc/Ctrl+C/EOF mengembalikan `None`. |

### 3.5 Setup 5/5 - Izin admin dan file

Izin diperiksa ulang setiap loop agar perubahan hak akses langsung terlihat. Tombol aksi baru aktif setelah izin wajib terpenuhi.

#### `turity/features/adminPermission/logic/permissionChecker.py`

Pemeriksaan izin sistem yang bersifat read-only. Tidak ada state aplikasi yang diubah; hanya kondisi OS yang dibaca.

| Fungsi | Baris | Penjelasan |
|---|---|---|
| `is_elevated` | 18 | Mendeteksi hak admin: `IsUserAnAdmin()` di Windows dan `os.geteuid() == 0` di POSIX. |
| `can_read` | 29 | True bila path adalah direktori yang dapat dibaca dan dimasuki (`os.R_OK / os.X_OK`). |
| `can_write` | 34 | True bila folder (atau induk terdekat yang sudah ada) dapat ditulis, sehingga folder yang belum dibuat tidak salah ditolak. |
| `check_permissions` | 46 | Mengembalikan dict `read_source`, `write_local` (config + report), dan `elevated` untuk direktori proyek yang akan dipindai. |

#### `turity/features/adminPermission/ui/screenAdminPermission.py`

Layar Setup 5/5: menampilkan tiga cakupan izin, status siap/terblokir, ringkasan config, dan pilihan mode standard/admin.

| Fungsi | Baris | Penjelasan |
|---|---|---|
| `_tilde` | 34 | Mengganti prefix direktori home dengan `~/` agar path lebih ringkas. |
| `_ensure_console_theme` | 42 | Memastikan Console eksternal memiliki style `t.*` sebelum layar digambar. |
| `build_admin_permission_screen` | 50 | Menyusun frame Setup 5/5: tiga `permission_row`, banner error bila izin wajib kurang, `summary_bar` (user/model/API/tema), tombol Standard/Admin, dan header kartu `SYSTEM PERMISSION SCOPE`. |
| `run_admin_permission` | 158 | Memeriksa izin setiap loop, menggambar layar, lalu memproses Enter (admin) atau S (standard) saat izin siap; Esc/Ctrl+C/EOF menghasilkan `None`. |

### 3.6 Shared database

Modul database adalah kontrak data aplikasi. Seluruh fitur membaca/menulis lewat fungsi di bawah, bukan membuka file langsung.

#### `turity/shared/database/storage.py`

Satu-satunya tempat yang boleh membuka `configs.json` dan `history.csv`. Semua fitur memakai API di `turity.shared.database`, sehingga format file hanya diubah di sini.

| Fungsi | Baris | Penjelasan |
|---|---|---|
| `_path` | 90 | Helper kecil: memakai `Path(value)` bila path diberikan, selain itu memakai path default modul. |
| `_atomic_write` | 94 | Menulis lewat file `.tmp` di folder yang sama lalu `os.replace()`, sehingga pembaca tidak pernah melihat file setengah jadi. |
| `_merge` | 103 | Deep-merge `values` ke salinan `defaults`: dict bersarang digabung rekursif, nilai lain ditimpa. |
| `load_config` | 116 | Membaca `configs.json`; bila belum ada, file default dibuat. Key baru dari `DEFAULT_CONFIG` otomatis ditambahkan dan file ditulis ulang. |
| `save_config` | 135 | Menulis seluruh config sebagai JSON indentasi 2 secara atomik. |
| `update_config` | 146 | Merge perubahan ke config tersimpan (termasuk nested dict), menyimpannya, dan mengembalikan config hasil merge. |
| `enabled_languages` | 158 | Mengembalikan `{ekstensi: nama}` hanya untuk bahasa yang flag `enabled`-nya true. |
| `validate_config` | 168 | Memeriksa `ai_engine`, `api_provider`, `min_severity`, `languages`, dan `scan`; mengembalikan daftar masalah (list kosong berarti valid). |
| `_ensure_history_file` | 195 | Membuat `history.csv` berisi header bila file belum ada atau masih kosong. |
| `read_history` | 204 | Membaca semua baris menjadi dict; kolom angka dikonversi ke `int`, `languages` dipecah dari `;` menjadi list, dan urutan default terbaru lebih dulu. |
| `_write_history` | 233 | Menulis ulang seluruh history secara atomik; list bahasa digabung dengan `;` dan diurutkan. |
| `next_scan_id` | 248 | Mencari nomor `TR-` tertinggi di history lalu mengembalikan ID berikutnya dalam format tiga digit (`TR-001`, `TR-002`, ...). |
| `append_history` | 258 | Menambah satu baris scan; `scan_id` dan `date` diisi otomatis bila kosong, sedangkan `languages` list/set digabung dengan `;`. |
| `find_history` | 278 | Mencari satu record berdasarkan `scan_id`; mengembalikan `None` bila tidak ada. |
| `set_history_pdf` | 286 | Menyimpan path PDF hasil export ke baris scan terkait; mengembalikan `True` bila record ditemukan. |
| `ensure_database` | 301 | Membuat folder dan kedua file database bila belum ada, sekaligus meningkatkan skema config lama. |
| `reset_database` | 308 | Mengembalikan config ke default dan mengosongkan history (header tetap dipertahankan). |

### 3.7 Shared UI - theme

Tema adalah sumber kebenaran warna. Mengganti tema berarti membangun Console baru dengan mapping style yang berbeda.

#### `turity/shared/ui/theme.py`

Sumber kebenaran warna dan style: empat palette, resolver nama tema, dan pembangun mapping style `t.*` untuk Rich.

| Fungsi | Baris | Penjelasan |
|---|---|---|
| `resolve_theme_key` | 195 | Menormalkan key atau nama tampilan tema (`Dark Inverted`, `dark-inverted`, spasi, dan lain-lain) menjadi key palette; nilai tidak dikenal jatuh ke `dark`. |
| `get_palette` | 216 | Mengembalikan dict warna untuk satu tema; key tidak dikenal memakai palette dark. |
| `build_styles` | 221 | Membangun mapping style Rich `t.*` dari palette, termasuk border, tombol, badge severity, banner, dan style progress bar. |
| `make_console` | 305 | Membuat Console dengan Theme hasil `build_styles()`; highlight dimatikan secara default agar kode tidak diwarnai otomatis. |

### 3.8 Shared UI - layout

Layout menjaga konsistensi chrome: header tiga baris, body fleksibel, footer yang aman pada terminal sempit.

#### `turity/shared/ui/layout.py`

Kerangka layar penuh: top bar, body, bottom bar, dan helper hint. Semua layar memakai modul ini agar chrome tetap konsisten.

| Fungsi | Baris | Penjelasan |
|---|---|---|
| `brand` | 33 | Menyusun teks brand `■ TURITY · v1.0` plus detail opsional (path, jumlah) memakai style token. |
| `key_chip` | 44 | Membuat chip shortcut seperti ` H  History`; mendukung state disabled dan posisi label di kiri atau kanan tombol. |
| `step_dots` | 64 | Menampilkan kotak progress wizard tiga state: langkah lampau, sekarang, dan akan datang. |
| `header` | 80 | Top bar tiga kolom (kiri/tengah/kanan) dengan garis bawah tunggal. |
| `main_header` | 96 | Header layar utama: chip History (bisa disabled) + brand + chip Settings. |
| `wizard_header` | 105 | Header wizard: caption langkah, brand, dan `step_dots`. |
| `_join_hints` | 112 | Menggabungkan pasangan `(tombol, aksi)` dengan separator muted. |
| `_footer_needs_wrap` | 123 | Menentukan apakah footer satu baris tidak muat pada lebar terminal tertentu. |
| `_footer_size` | 132 | Menghitung jumlah baris Layout yang dibutuhkan footer, termasuk saat hint harus dibungkus. |
| `footer` | 146 | Bottom bar dengan garis atas; otomatis membungkus hint pada terminal sempit. |
| `screen` | 179 | Menggabungkan header (3 baris), body, dan footer menjadi satu Layout penuh; body dapat dipusatkan dan diberi padding. |
| `main_screen` | 205 | Template layar utama: `main_header` + footer + body. |
| `wizard_screen` | 227 | Template layar wizard: `wizard_header` + footer + body. |
| `modal_screen` | 250 | Template layar modal/dialog dengan header generik dan footer hint. |
| `show` | 270 | Membersihkan terminal lalu mencetak satu frame Layout setinggi Console. |

### 3.9 Shared UI - components

Komponen adalah blok bangunan visual. Sebagian besar layar disusun dari kombinasi fungsi di bawah ini.

#### `turity/shared/ui/components.py`

Katalog widget Rich yang dipakai ulang di semua layar. Fungsi di sini hanya mengembalikan renderable; tidak ada yang mencetak langsung.

| Fungsi | Baris | Penjelasan |
|---|---|---|
| `title` | 59 | Judul teks besar di tengah; `spaced=True` memberi jarak antar huruf. |
| `doto_title` | 70 | Judul pixel-matrix Doto; otomatis memilih half-block, quadrant, atau plain sesuai lebar yang tersedia. |
| `label` | 101 | Label kecil uppercase dengan teks tambahan opsional di kanan. |
| `section_header` | 109 | Satu baris berisi label di kiri dan hint di kanan. |
| `format_duration` | 122 | Mengubah jumlah detik menjadi teks `03m 42s`. |
| `scroll_window` | 128 | Menghitung rentang `(start, end)` agar baris terpilih tetap terlihat pada daftar pendek. |
| `scan_label` | 138 | Membuat teks progress `Analyzing [PYTHON] path`. |
| `card` | 146 | Panel utama dengan border; mendukung header strip penuh, hint, highlight, lebar tetap, dan padding. |
| `modal` | 193 | Dialog di tengah dengan heading, body, tag opsional, dan baris tombol. |
| `_truncate_left` | 213 | Memotong teks dari kiri dengan `…` agar muat dalam jumlah kolom terminal. |
| `input_field` | 234 | Kotak input dengan empat state (default/focused/disabled/error), masking, placeholder, hint, dan truncation kiri. |
| `button` | 304 | Tombol primary (solid accent) atau secondary (border); mode compact menghasilkan teks saja. |
| `button_row` | 332 | Baris tombol rata kanan dengan catatan opsional di kiri. |
| `choice_row` | 355 | Pilihan horizontal dua baris: nama opsi dan subteks. |
| `numbered_choice` | 373 | Pilihan bernomor untuk severity dengan penanda pilihan aktif. |
| `radio` | 386 | Radio button `(●) teks` dengan subteks opsional. |
| `checkbox_item` | 398 | Baris izin dengan checkbox `[x]`/`[ ]` dan badge. |
| `permission_row` | 411 | Baris izin ala Figma: badge kiri, heading + deskripsi di kanan, plus tanda OK/X. |
| `theme_preview` | 443 | Kartu mini satu tema yang digambar memakai warna tema itu sendiri. |
| `theme_grid` | 493 | Grid 2x2 preview tema; versi compact memakai `choice_row`. |
| `option_row` | 524 | Satu baris opsi model/provider dengan deskripsi, meta, dan tag. |
| `option_list` | 554 | Daftar opsi vertikal yang dapat di-scroll dan tetap menjaga pilihan terlihat. |
| `setting_row` | 570 | Baris Settings: label di kiri, kontrol di kanan, opsional deskripsi dan hint. |
| `provider_tabs` | 587 | Tab horizontal provider Claude/ChatGPT/DeepSeek/Gemini. |
| `summary_bar` | 612 | Strip ringkasan satu baris dengan tag status dan opsi boxed. |
| `banner` | 642 | Strip status info/success/warning/error; `flat=True` menghasilkan versi tanpa border. |
| `kv_grid` | 687 | Grid label/value multi-kolom untuk metadata ringkasan. |
| `empty_state` | 707 | Pesan kosong di tengah untuk list atau hasil pencarian yang kosong. |
| `severity_style` | 718 | Mengembalikan style `t.sev.*` berdasarkan nama severity. |
| `badge` | 745 | Pill flat untuk severity/status; `long=True` menampilkan nama penuh. |
| `count_severities` | 754 | Menghitung jumlah temuan untuk setiap severity. |
| `severity_summary` | 762 | Membuat ringkasan `2 CRIT · 4 HIGH · ...` dari dict hitungan. |
| `finding_row` | 772 | Satu baris temuan berisi badge, judul, dan lokasi `file:baris`; mendukung state selected. |
| `finding_list` | 790 | Panel kiri daftar temuan dengan scroll dan ringkasan severity. |
| `code_block` | 809 | Snippet kode bernomor baris; baris flagged/fixed diberi highlight berbeda. |
| `finding_detail` | 860 | Panel kanan detail temuan: deskripsi, snippet kode, dan rekomendasi. |
| `make_progress` | 900 | Progress bar scanning dengan jumlah file, persentase, elapsed, dan batas timeout. |
| `history_findings_text` | 918 | Teks kolom temuan pada history; status non-DONE menampilkan note error. |
| `history_table` | 929 | Tabel History berisi tanggal, direktori, status, temuan, durasi, dan PDF; mode compact menyembunyikan dua kolom terakhir. |
| `centered` | 970 | Wrapper `Align.center` untuk renderable. |

### 3.10 Shared UI - keys

Modul keyboard menormalisasi input terminal menjadi nama tombol yang stabil, sehingga layar tidak perlu memahami escape sequence.

#### `turity/shared/ui/keys.py`

Pembaca keyboard lintas platform: escape sequence, UTF-8, mode non-TTY, dan helper navigasi daftar/grid.

| Fungsi | Baris | Penjelasan |
|---|---|---|
| `_readchar_special_keys` | 120 | Membangun mapping nilai tombol dari library `readchar` ke nama Turity. |
| `is_tty` | 131 | True bila `stdin` terhubung ke terminal interaktif. |
| `raw_terminal` | 137 | Context manager cbreak agar tombol tidak echo; atribut termios lama dikembalikan saat keluar. |
| `_read_exact_with_timeout` | 165 | Menunggu satu byte dari file descriptor dengan batas waktu memakai `select`. |
| `_read_utf8_char` | 173 | Mendekode satu karakter ASCII atau UTF-8 multi-byte dari file descriptor. |
| `_read_raw_key_from_fd` | 199 | Membaca satu keypress atau escape sequence CSI/SS3/Alt secara atomik. |
| `normalize_key` | 233 | Menormalkan input mentah menjadi konstanta (`enter`, `esc`, panah, dan sebagainya) atau satu karakter; Ctrl+C dapat memunculkan `KeyboardInterrupt`. |
| `read_line` | 270 | Membaca satu baris penuh pada mode non-TTY; EOF memunculkan `EOFError`. |
| `_read_non_tty_key` | 278 | Fallback non-TTY: membaca baris, baris kosong dianggap Enter, karakter pertama dinormalisasi. |
| `read_key` | 290 | API utama: menunggu satu tombol dan mengembalikan nama ternormalisasi; mendukung `key_reader` untuk pengujian. |
| `ask_text` | 322 | Membaca satu baris lewat Console dan mengembalikan hasil `.strip()`. |
| `is_confirm` | 327 | True untuk tombol Enter atau Space. |
| `move_selection` | 332 | Navigasi indeks dengan panah (wrap) untuk daftar satu dimensi. |
| `move_selection_vertical` | 343 | Wrapper navigasi vertikal (atas/bawah). |
| `move_selection_horizontal` | 348 | Wrapper navigasi horizontal (kiri/kanan). |
| `move_grid_selection` | 359 | Navigasi grid 2D (misalnya tema 2x2) dengan wrap per baris/kolom. |

### 3.11 Shared UI - doto

Doto mengubah teks biasa menjadi judul pixel-matrix murni Unicode. Tidak ada gambar atau font khusus yang dibutuhkan di terminal.

#### `turity/shared/ui/doto.py`

Renderer judul pixel-matrix 5x7 yang meniru typeface Doto memakai karakter Unicode, tanpa gambar.

| Fungsi | Baris | Penjelasan |
|---|---|---|
| `build_bitmap` | 112 | Menyusun bitmap 7 baris dari glyph Doto untuk sebuah teks, termasuk letter gap dan word gap. |
| `_encode_halfblock` | 133 | Mengubah bitmap 7 baris menjadi 4 baris karakter half-block (U+2580, U+2584, U+2588). |
| `_encode_quadrant` | 158 | Mengubah bitmap menjadi karakter quadrant 2x2 yang lebih padat. |
| `_encode_braille` | 184 | Mengubah bitmap menjadi karakter Braille 2x4, mode paling padat. |
| `_render_fixed_mode` | 212 | Merender teks dengan mode tertentu; mode tidak dikenal memunculkan `ValueError`. |
| `_max_line_len` | 226 | Mengembalikan panjang baris terpanjang dari hasil render. |
| `resolve_doto_mode` | 230 | Memilih mode konkret: mode eksplisit, atau otomatis halfblock -> quadrant -> plain sesuai `max_width`. |
| `doto_lines` | 256 | API utama: mengembalikan daftar baris Unicode siap ditampilkan. |

### 3.12 Shared UI - demo

Demo bukan sekadar dokumentasi hidup; `--check` dipakai sebagai verifikasi render non-interaktif di CI.

#### `turity/shared/ui/demo.py`

Galeri komponen interaktif sekaligus alat verifikasi non-interaktif untuk memastikan semua komponen dapat dirender pada berbagai ukuran terminal.

| Fungsi | Baris | Penjelasan |
|---|---|---|
| `_foundations_page` | 165 | Halaman demo tipografi, label, card, badge, dan token dasar. |
| `_controls_page` | 206 | Halaman demo input, tombol, radio, checkbox, dan chooser. |
| `_themes_page` | 259 | Halaman demo preview empat tema. |
| `_models_page` | 277 | Halaman demo option list dan provider tabs. |
| `_findings_page` | 312 | Halaman demo daftar dan detail temuan. |
| `_states_page` | 323 | Halaman demo banner, empty state, dan modal. |
| `_history_page` | 370 | Halaman demo tabel history. |
| `_pages` | 386 | Menggabungkan semua halaman demo menjadi daftar (nama, body, hints). |
| `_frame` | 398 | Membungkus body demo dengan `layout.main_screen`. |
| `run_check` | 408 | Mode `--check`: merender semua halaman ke Console non-interaktif lalu keluar. |
| `run_interactive` | 432 | Mode interaktif: navigasi halaman dengan panah dan keluar dengan q. |
| `main` | 460 | Entry point `python -m turity.shared.ui.demo`; memparse `--check`, `--theme`, `--width`, dan `--height`. |

### 3.13 Font assets

Font adalah aset biner yang ikut repository. Modul ini memastikan file valid dan dapat dipasang ke sistem pengguna.

#### `turity/shared/fonts.py`

Utilitas font bersama: lookup aset, validasi file, instalasi font pengguna, dan CLI `--check`/`--install`.

| Fungsi | Baris | Penjelasan |
|---|---|---|
| `get_font_path` | 50 | Mengembalikan path `.ttf` sesuai role (`display`, `display_bold`, `mono_regular`, `mono_medium`, `mono_bold`); error bila role/file tidak ada. |
| `is_valid_font_file` | 65 | Memeriksa file ada, berukuran lebih dari 1 KB, dan header TrueType/OpenType-nya valid. |
| `check_bundled_fonts` | 77 | Mengembalikan `{role: valid}` untuk seluruh font bawaan. |
| `default_user_font_dir` | 82 | Menentukan folder font per pengguna: macOS, Windows, atau `~/.local/share/fonts/turity` di Linux. |
| `install_user_fonts` | 97 | Menyalin font bawaan ke folder pengguna dan menjalankan `fc-cache` bila tersedia. |
| `main` | 131 | CLI `python -m turity.shared.fonts --check/--install`; mengembalikan 0 bila semua font valid. |

## 4. Penjelasan Tiap Syntax UI

Turity tidak memakai HTML/CSS. Seluruh tampilan adalah renderable Rich yang disusun bertingkat: **Console** menggambar **Layout**, Layout berisi **Panel/Table/Group**, dan komponen bersama mengembalikan renderable kecil. Bagian ini menjelaskan setiap syntax yang muncul di layar.

### 4.1 Pipeline render satu layar

```python
from turity.shared.ui import components as c, layout, theme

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
```

| Tahap | Syntax | Peran |
|---|---|---|
| 1. Tema | `theme.resolve_theme_key(value)` | Menormalkan nama tema dari config menjadi key palette. |
| 2. Console | `theme.make_console(key)` | Membuat Console yang membawa Theme `t.*`. |
| 3. Body | `c.card(...)`, `Group(...)`, `Table.grid(...)` | Menyusun isi layar dari komponen. |
| 4. Frame | `layout.wizard_screen(...)` | Menambahkan header, footer, dan pembagian tinggi. |
| 5. Gambar | `layout.show(console, frame)` | Membersihkan terminal lalu mencetak frame. |

### 4.2 Primitif Rich yang dipakai

| Primitif | Contoh syntax | Fungsi di Turity |
|---|---|---|
| `Console` | `theme.make_console("dark")` | Objek output utama; membawa Theme dan ukuran terminal. |
| `Theme` | `Theme(theme.build_styles(key))` | Mapping nama style ke warna/atribut Rich. |
| `Layout` | `Layout(); split_column(...)` | Membagi layar menjadi header, body, dan footer. |
| `Panel` | `Panel(body, box=box.SQUARE, style="t.surface")` | Kotak berborder untuk card, input, modal. |
| `Table.grid` | `Table.grid(expand=True, padding=(0, 1))` | Tata letak kolom tanpa header tabel. |
| `Group` | `Group(hero, card, banner)` | Menggabungkan renderable secara vertikal. |
| `Align` | `Align.center(card, vertical="middle")` | Memusatkan isi secara horizontal/vertikal. |
| `Padding` | `Padding(body, (1, 2), style="t.screen")` | Menambah ruang vertikal/horizontal. |
| `Text` | `Text("READY", style="t.ok")` | Teks kaya style; bisa `append()` beberapa segmen. |
| `Rule` | `Rule(style="t.border", characters="─")` | Garis pemisah horizontal. |
| `Syntax` | `Syntax(code, "python", theme=...)` | Highlight kode pada snippet temuan. |
| `Progress` | `Progress(TextColumn(...), BarColumn(...))` | Progress bar layar scanning. |

### 4.3 Token style `t.*`

Semua layar dilarang menulis kode warna hex langsung. Warna hanya boleh diakses lewat nama semantik di bawah ini; `theme.build_styles()` yang menerjemahkannya ke palette aktif.

| Token | Dipakai pada | Efek visual |
|---|---|---|
| `t.screen` | Body/layout | Teks utama di atas warna canvas. |
| `t.bar` | Header | Teks muted di atas top bar. |
| `t.footer` | Footer | Teks muted di atas surface. |
| `t.surface` | Card/panel | Teks utama di atas surface. |
| `t.tile` | Baris izin | Teks sekunder di atas canvas. |
| `t.selected` | Baris terpilih | Background raised tanpa mengubah warna teks. |
| `t.panel.header` | Header strip card | Bold putih di atas `#222224` (dark). |
| `t.panel.header.hint` | Hint header card | Muted di atas header strip. |
| `t.summary.strip` | Summary bar | Teks sekunder di atas kotak ringkasan. |
| `t.text` | Teks umum | Warna teks primer. |
| `t.text.secondary` | Nilai metadata | Teks sedikit lebih redup. |
| `t.title` | Judul/heading | Bold teks primer. |
| `t.muted` | Keterangan | Teks muted. |
| `t.faint` | Hint sekunder | Teks paling redup. |
| `t.label` | Label kecil | Bold muted, biasanya uppercase. |
| `t.accent` | Aksen/panah | Merah `#FF0000` pada tema dark/light. |
| `t.info` | Info/lokasi file | Biru muda pada dark, biru tua pada light. |
| `t.border.subtle` | Border tipis | Garis pemisah header/footer. |
| `t.border` | Border normal | Border card dan input default. |
| `t.border.strong` | Border fokus | Border input fokus/selected. |
| `t.input` | Isi input | Bold teks primer di atas background input. |
| `t.key` | Chip shortcut | Bold teks primer di atas raised. |
| `t.button.primary` | Tombol utama | Teks on-accent di atas accent solid. |
| `t.button.secondary` | Tombol kedua | Teks primer di atas surface berborder. |
| `t.button.disabled` | Tombol nonaktif | Teks faint di atas surface. |
| `t.step.past` / `.current` / `.upcoming` | Step dots | Tiga tingkat kontras progress wizard. |
| `t.ok` | Status sukses | Bold info/accent. |
| `t.error` | Error | Bold accent merah. |
| `t.hint.error` | Hint input error | Bold flag foreground. |
| `t.banner.info` / `.warn` / `.error` | Banner flat | Foreground+background sesuai tone. |
| `t.badge.required` / `.elevated` / `.done` | Badge izin | Pill flat untuk status izin. |
| `t.badge.crit` / `.high` / `.med` / `.low` | Badge severity | Pill flat severity temuan. |
| `t.sev.crit` / `.high` / `.med` / `.low` | Teks severity | Foreground+background severity. |
| `t.line.flag` / `t.bg.flag` | Baris kode flagged | Highlight baris bermasalah. |
| `t.line.fix` / `t.bg.fix` | Baris kode fixed | Highlight baris perbaikan. |

### 4.4 Syntax komponen bersama

| Pemanggilan | Parameter penting | Hasil |
|---|---|---|
| `c.doto_title(text, subtitle)` | `max_width`, `mode`, `trailing_blank` | Judul pixel-matrix + subjudul. |
| `c.title(text, subtitle)` | `spaced`, `trailing_blank` | Judul teks besar di tengah. |
| `c.label(text, extra)` | `extra` | Label kecil uppercase. |
| `c.section_header(left, right)` | renderable/string | Baris label + hint. |
| `c.card(*body, heading=...)` | `header_title`, `header_hint`, `width`, `padding` | Panel utama. |
| `c.modal(heading, *body)` | `tag`, `buttons`, `width` | Dialog di tengah. |
| `c.input_field(value)` | `heading`, `masked`, `placeholder`, `state`, `error` | Kotak input 4 state. |
| `c.button(text, key)` | `primary`, `disabled`, `variant`, `compact` | Tombol primary/secondary. |
| `c.button_row(buttons)` | `note` | Baris tombol rata kanan. |
| `c.banner(message)` | `tone`, `title`, `hint`, `flat` | Strip status. |
| `c.permission_row(heading, description)` | `tag`, `ok`, `compact`, `show_description` | Baris izin. |
| `c.summary_bar(items)` | `tag`, `label_text`, `tone`, `boxed` | Ringkasan satu baris. |
| `c.kv_grid(pairs)` | `columns` | Grid label/value. |
| `c.theme_grid(key)` | `compact` | Grid 2x2 preview tema. |
| `c.choice_row(options, selected)` | `hint` | Pilihan horizontal. |
| `c.numbered_choice(options, selected)` | - | Pilihan bernomor. |
| `c.radio(text, active)` | `sub` | Radio button. |
| `c.checkbox_item(heading, description)` | `tag`, `checked` | Baris checkbox izin. |
| `c.option_list(options)` | `selected_index`, `max_rows`, `heading`, `hint` | Daftar model/provider. |
| `c.setting_row(label, control)` | `description`, `selected`, `hint` | Baris Settings. |
| `c.provider_tabs(providers)` | `selected_index` | Tab provider. |
| `c.badge(text)` | `long`, `variant` | Pill severity/status. |
| `c.severity_summary(counts)` | - | Ringkasan hitungan severity. |
| `c.finding_list(findings)` | `selected_index`, `heading`, `max_rows` | Panel daftar temuan. |
| `c.finding_detail(finding)` | `theme_key` | Panel detail temuan. |
| `c.code_block(lines, start_line)` | `flagged`, `fixed`, `language`, `heading` | Snippet bernomor baris. |
| `c.history_table(records)` | `selected_index`, `max_rows`, `compact` | Tabel history. |
| `c.make_progress()` | - | Progress bar scan. |
| `c.empty_state(message)` | `hint` | Pesan kosong. |

### 4.5 Syntax layout dan frame

```python
frame = layout.wizard_screen(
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
```

| Syntax | Arti parameter | Catatan |
|---|---|---|
| `layout.screen(body, top, bottom)` | Menggabungkan tiga bagian. | Dipakai oleh ketiga template. |
| `layout.main_screen(...)` | Header aplikasi + footer. | Untuk layar 01/02/03, History, Settings. |
| `layout.wizard_screen(...)` | Header wizard + step dots. | Untuk Setup 1/5 sampai 5/5. |
| `layout.modal_screen(...)` | Header generik. | Untuk dialog/konfirmasi. |
| `step`, `total` | Posisi wizard. | Menentukan caption dan step dots. |
| `hints` | List pasangan `(tombol, aksi)`. | Dirender di footer; otomatis wrap. |
| `center_body` | Pusatkan body vertikal. | Umumnya `True` untuk wizard. |
| `width`, `height` | Ukuran terminal saat ini. | Dipakai untuk mode compact dan tinggi footer. |
| `layout.show(console, frame)` | Gambar frame. | `console.clear()` lalu `console.print(..., height=...)`. |

### 4.6 Syntax keyboard

```python
from turity.shared.ui import keys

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
```

| Syntax | Kegunaan |
|---|---|
| `keys.read_key(key_reader=None, lowercase=True)` | Baca satu tombol ternormalisasi; `key_reader` dipakai tes. |
| `keys.read_line()` | Fallback non-TTY: baca satu baris penuh. |
| `keys.raw_terminal()` | Context manager cbreak + restore termios. |
| `keys.normalize_key(raw, ...)` | Ubah input mentah menjadi konstanta/nama tombol. |
| `keys.is_confirm(key)` | True untuk Enter/Space. |
| `keys.move_selection(...)` | Navigasi daftar 1D dengan wrap. |
| `keys.move_grid_selection(...)` | Navigasi grid 2D dengan wrap. |
| `keys.ask_text(console, prompt)` | Baca satu baris lewat Console. |
| `keys.ENTER`, `ESC`, `TAB`, ... | Konstanta nama tombol; juga tersedia di `keys.Keys`. |

### 4.7 Syntax Doto

```python
from turity.shared.ui.doto import doto_lines, resolve_doto_mode

resolve_doto_mode("TURITY", max_width=80)      # "halfblock"
resolve_doto_mode("TURITY", max_width=20)      # "quadrant" / "plain"
doto_lines("TURITY", max_width=80)             # list[str] siap dicetak
```

| Mode | Karakter | Kapan dipakai |
|---|---|---|
| `halfblock` | `U+2580 U+2584 U+2588` (4 baris) | Default saat terminal lebar; paling mirip Figma. |
| `quadrant` | Karakter quadrant 2x2 | Terminal medium seperti 80x24. |
| `braille` | Braille 2x4 | Tersedia untuk kebutuhan padat. |
| `plain` | Teks uppercase 1 baris | Terminal sangat sempit atau `mode="plain"`. |
| `auto` | Pilih otomatis | Coba halfblock -> quadrant -> plain sesuai `max_width`. |

### 4.8 Aturan syntax yang wajib dipatuhi

- Jangan hardcode warna: gunakan token `t.*`, bukan `#RRGGBB` di layar fitur.
- Jangan `print()` langsung: susun renderable lalu `layout.show()`.
- Satu frame per layar: header, body, footer; jangan menumpuk layar.
- Gunakan komponen yang sudah ada sebelum membuat widget baru.
- Data diambil lewat `turity.shared.database`, bukan `open()` di UI.
- List panjang memakai `max_rows` + `scroll_window` agar tidak meluap.
- Sediakan fallback compact untuk terminal 80x24 dan tinggi <= 24.

## 5. Penjelasan Tiap Database

Turity menyimpan data dalam file teks sederhana: dua file shared (`configs.json`, `history.csv`) dan satu file lokal fitur (`setupWizard.json`). Tidak ada server database; semua penulisan mengutamakan atomisitas dan format yang mudah di-commit.

### 5.1 Peta file data

| File | Pemilik | Format | Isi | Status |
|---|---|---|---|---|
| `turity/shared/database/configs.json` | `shared/database` | JSON object | Pengaturan aplikasi + daftar bahasa. | Aktif |
| `turity/shared/database/history.csv` | `shared/database` | CSV + header | Satu baris per sesi scan. | Header saja |
| `turity/features/setup_wizard/database/setupWizard.json` | setup_wizard | JSON object | Username + tema (legacy/dual-write). | Aktif |
| `turity/shared/reportResult/*/report.md` | report (rencana) | Markdown | Laporan hasil scan. | 0 byte |
| `turity/shared/reportResult/*/report.pdf` | report (rencana) | PDF | Laporan hasil scan. | 0 byte |
| `output/` | report (rencana) | PDF/CSV | Artefak export pengguna. | Kosong |

### 5.2 `configs.json`

#### Lokasi dan peran

- Path: `turity/shared/database/configs.json` (di-commit; bukan data runtime rahasia).
- Dibaca/ditulis hanya oleh `turity/shared/database/storage.py`.
- Dipakai wizard, pemilih tema, layar izin, dan nantinya scanner/report.
- Key `api_key` disimpan lokal; jangan pernah di-commit dengan nilai nyata.

#### Skema lengkap

| Key | Tipe | Default | Keterangan |
|---|---|---|---|
| `schema_version` | int | `1` | Versi skema config. |
| `username` | str | `Dina` | Nama operator; dipakai history dan PDF. |
| `theme` | str | `Dark` | Nama tampilan tema; dinormalisasi modul tema. |
| `ai_engine` | str | `local` | `local` atau `api`. |
| `model` | str | `qwen2.5-coder-0.5b` | Model lokal terpilih. |
| `api_provider` | str | `claude` | `claude`, `chatgpt`, `deepseek`, `gemini`. |
| `api_key` | str | `""` | Kunci API opsional; simpan lokal. |
| `min_severity` | str | `MEDIUM` | Ambang temuan: CRITICAL/HIGH/MEDIUM/LOW. |
| `pdf_export_dir` | str | `~/turity-reports` | Folder tujuan export PDF. |
| `languages` | object | 12 ekstensi | `{ext: {name, enabled}}`. |
| `scan.max_files` | int | `500` | Batas file per scan. |
| `scan.timeout_seconds` | int | `480` | Auto-timeout 08:00. |

#### Bahasa yang terdaftar

| Ekstensi | Nama | Aktif default |
|---|---|---|
| `.py` | Python | Ya |
| `.js` | JavaScript | Ya |
| `.ts` | TypeScript | Ya |
| `.go` | Go | Ya |
| `.java` | Java | Ya |
| `.php` | PHP | Ya |
| `.rb` | Ruby | Ya |
| `.rs` | Rust | Ya |
| `.c` | C | Tidak |
| `.cpp` | C++ | Tidak |
| `.html` | HTML | Ya |
| `.css` | CSS | Ya |

#### Contoh isi (diringkas)

```json
{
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
}
```

#### Siklus baca/tulis

```text
load_config()
  ├─ file belum ada  -> save_config(DEFAULT_CONFIG)
  ├─ baca JSON       -> _merge(DEFAULT_CONFIG, saved)
  ├─ key baru?       -> save_config(config)   # upgrade otomatis
  └─ return config lengkap

update_config({"scan": {"max_files": 200}})
  ├─ load_config()
  ├─ _merge(config, changes)   # nested dict digabung
  └─ save_config(result)       # atomic: .tmp -> os.replace
```

- `save_config()` dan `update_config()` menulis lewat `_atomic_write()`; file tidak pernah setengah jadi.
- Key yang tidak dikenal tetap dipertahankan karena merge hanya menambahkan/menimpa key yang diberikan.
- `validate_config()` berguna sebelum scan; hasil list kosong berarti config valid.

### 5.3 `history.csv`

#### Lokasi dan peran

- Path: `turity/shared/database/history.csv`.
- Satu baris = satu sesi scan; ditampilkan di layar History `[H]`.
- Header ikut di-commit; isi baris adalah data runtime pengguna.
- Ditulis lewat `append_history()` dan `set_history_pdf()`; dibaca lewat `read_history()`.

#### Skema 15 kolom

| Kolom | Contoh | Tipe setelah dibaca | Catatan |
|---|---|---|---|
| `scan_id` | `TR-001` | str | Otomatis dari `next_scan_id()` bila kosong. |
| `date` | `2026-12-08 19:24` | str | Otomatis `YYYY-MM-DD HH:MM` bila kosong. |
| `username` | `eja` | str | Operator saat scan. |
| `directory` | `/workspace/app` | str | Satu direktori per sesi. |
| `status` | `DONE` / `ERR` | str | Status akhir scan. |
| `total_files` | `142` | int | Jumlah file yang diperiksa. |
| `languages` | `Python;HTML` | list[str] | Di file dipisah `;`, dibaca sebagai list. |
| `critical` | `2` | int | Jumlah temuan CRITICAL. |
| `high` | `4` | int | Jumlah temuan HIGH. |
| `medium` | `7` | int | Jumlah temuan MEDIUM. |
| `low` | `5` | int | Jumlah temuan LOW. |
| `total_findings` | `18` | int | Total seluruh severity. |
| `duration_seconds` | `222` | int | Durasi scan dalam detik. |
| `pdf_path` | `~/turity-reports/...pdf` | str | Kosong sampai report diexport. |
| `note` | `Timeout limit (08:00)` | str | Alasan error saat status ERR. |

#### Contoh satu baris

```csv
scan_id,date,username,directory,status,total_files,languages,critical,high,medium,low,total_findings,duration_seconds,pdf_path,note
TR-001,2026-12-08 19:24,eja,/workspace/app,DONE,142,HTML;Python,2,4,7,5,18,222,~/turity-reports/app_TR001.pdf,
```

#### Siklus data

```text
append_history(record)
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
```

- `next_scan_id()` memakai nomor tertinggi, bukan jumlah baris, sehingga ID tidak bentrok setelah baris dihapus.
- Kolom yang hilang pada file lama diisi string kosong; angka yang tidak valid menjadi `0`.
- `languages` selalu berupa list setelah dibaca, walaupun di file berupa string bertitik-koma.

### 5.4 `setupWizard.json`

#### Lokasi dan peran

- Path: `turity/features/setup_wizard/database/setupWizard.json`.
- Menyimpan `username` dan `theme` khusus wizard (kompatibilitas/legacy).
- Ditulis berdampingan dengan `configs.json` saat username disimpan (dual-write).
- Dibaca sebagai fallback bila nilai di config kosong.

#### Contoh isi

```json
{
  "username": "eja",
  "theme": "Dark"
}
```

#### Hubungan dengan `configs.json`

| Field | Sumber utama | Fallback | Ditulis oleh |
|---|---|---|---|
| `username` | `configs.json` | `setupWizard.json` | `save_username()` ke keduanya |
| `theme` | `configs.json` | `setupWizard.json` | `save_theme()` + `save_username()` |

- `_atomic_write_json()` membuat folder induk dan menulis lewat `.tmp` + `os.replace`.
- Field lain di file ini tidak dihapus saat username diperbarui.
- Ke depannya file ini bisa dipensiunkan setelah semua layar membaca config bersama.

### 5.5 Artefak report dan folder `output/`

| Path | Isi saat ini | Rencana |
|---|---|---|
| `turity/shared/reportResult/turityProject/report.md` | 0 byte | Contoh laporan Markdown hasil scan proyek Turity. |
| `turity/shared/reportResult/turityProject/report.pdf` | 0 byte | Contoh PDF A4 hasil export. |
| `turity/shared/reportResult/basaProject/*` | 0 byte | Contoh proyek kedua. |
| `output/` | hanya `.gitkeep` | Tempat PDF/CSV yang dihasilkan saat runtime. |

- Report belum diimplementasikan; file contoh sengaja kosong agar struktur folder terlihat.
- Saat fitur report dibuat, path PDF akan disimpan kembali ke `history.csv` lewat `set_history_pdf()`.
- `pdf_export_dir` di config menentukan folder tujuan export pengguna (`~/turity-reports`).

### 5.6 Aturan akses data

- Jangan `open("configs.json")` atau `open("history.csv")` di fitur; gunakan `turity.shared.database`.
- Jangan menulis config langsung; pakai `update_config()` agar merge dan atomic write terjaga.
- Untuk scan baru, panggil `append_history()`; id dan tanggal diisi otomatis.
- Jangan menormalisasi nilai `theme` di database; itu tugas modul tema.
- File ditulis atomik (`.tmp` lalu `os.replace`); jangan menulis dengan mode `w` langsung.
- `configs.json` dan header `history.csv` ikut di-commit; isi history adalah data runtime.

## 6. Status Tes

Repository memiliki **51 tes** di 5 file. Semua tes dijalankan dengan `unittest` standar (tanpa pytest) dan lulus pada 8 Desember 2026.

| File | Jumlah | Cakupan |
|---|---|---|
| `tests/test_app_integration.py` | 8 | Alur wizard end-to-end, layar ready, helper venv, dan integrasi database. |
| `tests/test_screen_admin_permission.py` | 5 | Deteksi izin, state siap/terblokir, tombol Enter/S, dan navigasi Esc. |
| `tests/test_screen_username.py` | 23 | Sanitasi, validasi, persistensi ganda, state input, dan fallback non-TTY. |
| `tests/test_select_theme.py` | 5 | Navigasi grid 2x2, penyimpanan tema, mode compact, dan pembatalan. |
| `tests/test_shared_ui.py` | 10 | Komponen, layout, token tema, keyboard, Doto, dan `demo --check`. |

### 6.1 Nama tes

#### `tests/test_app_integration.py`

- `test_select_theme_module_functions`
- `test_happy_path_runs_username_then_theme_then_permission_then_ready`
- `test_esc_on_theme_goes_back_to_username`
- `test_esc_on_permission_goes_back_to_theme`
- `test_rerun_from_ready_screen_restarts_wizard`
- `test_cancel_on_username_exits_early`
- `test_ready_screen_renders_and_handles_keys`
- `test_main_exit_codes`

#### `tests/test_screen_admin_permission.py`

- `test_package_docstring_states_step_5_of_5`
- `test_ready_and_blocked_renders_at_100x34_and_80x24_dark_and_light`
- `test_enter_and_s_and_esc_when_ready`
- `test_blocked_state_ignores_enter_and_s_until_esc`
- `test_ctrl_c_and_eof_return_none_cleanly`

#### `tests/test_screen_username.py`

- `test_random_default_username_uses_sundanese_javanese_pool_not_dina`
- `test_load_initial_state_replaces_dina_or_empty_with_sundanese_javanese`
- `test_load_initial_state_whitespace_in_config_falls_back_to_wizard`
- `test_load_initial_state_preserves_valid_existing_username`
- `test_resolve_theme_key_maps_display_names_and_fallbacks`
- `test_sanitize_and_validate_username`
- `test_save_username_persists_both_json_files_and_preserves_other_keys`
- `test_save_username_rejects_invalid_without_modifying_files`
- `test_figma_checklist_100x34_and_80x24`
- `test_error_state_and_light_mode_and_long_username`
- `test_compact_60x20_dark_and_light_and_inverted_themes`
- `test_wide_cjk_and_emoji_truncation_keeps_caret_and_hint`
- `test_keystroke_flow_invalid_then_valid_case_preserved`
- `test_ctrl_c_aborts_without_modifying_json`
- `test_non_tty_fallback_invalid_then_valid_and_eof`
- `test_real_pty_subprocess_e2e`
- `test_real_pty_ignores_modified_csi_mouse_and_bracketed_paste`
- `test_prethemed_shared_console_receives_figma_styles_and_filters_c1`
- `test_keyboard_interrupt_inside_layout_show_returns_none_without_writing_json`
- `test_controlling_pty_rapid_typing_and_ctrl_c_exits_130_without_traceback`
- `test_real_pty_ignores_invalid_non_utf8_byte_and_long_csi_sequence`
- `test_bundled_fonts_valid_and_loadable_by_fpdf2`
- `test_doto_renderer_modes_uniform_row_widths_and_full_charset`

#### `tests/test_select_theme.py`

- `test_wide_render_all_themes_no_clipping_and_figma_copy`
- `test_compact_80x24_and_60x20_fallback_no_clipping`
- `test_navigation_apply_and_persist_is_isolated`
- `test_down_then_right_selects_light_inverted`
- `test_esc_ctrl_c_and_eof_return_none_without_saving`

#### `tests/test_shared_ui.py`

- `test_resolve_theme_key_handles_keys_display_names_and_fallbacks`
- `test_palettes_and_styles_match_figma_tokens`
- `test_step_dots_and_single_edge_wizard_screen`
- `test_narrow_footer_wraps_without_cropping_hints_and_compact_height`
- `test_title_default_is_not_letter_spaced_and_card_header_strip_is_two_rows`
- `test_input_field_states_masking_and_truncation`
- `test_buttons_badges_banners_summary_and_permission_row`
- `test_normalize_key_and_ctrl_c_and_case_handling`
- `test_read_key_and_non_tty_read_line`
- `test_move_grid_selection_2x2_and_ragged`

### 6.2 Cara menjalankan

```bash
cd tests
PYTHONPATH=.. ../bin/python -m unittest discover -q

# hasil saat laporan dibuat:
# Ran 51 tests in 3.839s
# OK
```

### 6.3 Interpretasi

- Tes layar memakai `key_reader` dan Console palsu, sehingga tidak membutuhkan terminal interaktif.
- Tes database memakai path sementara, sehingga tidak mengubah `configs.json`/`history.csv` asli.
- Tes integrasi merangkai wizard end-to-end dan memastikan navigasi Back tidak kehilangan state.
- `demo --check` memastikan semua komponen dapat dirender pada ukuran 80x24 dan 100x34.

## 7. Roadmap dan Rekomendasi

### 7.1 Urutan pekerjaan yang disarankan

| Prioritas | Pekerjaan | Alasan |
|---|---|---|
| P0 | Layar Step 2/5 dan 3/5 | Melengkapi wizard agar alurnya utuh 5 langkah. |
| P0 | `features/scanner` | Inti produk: `os.walk`, filter ekstensi, batas 500 file, progress bar. |
| P1 | `features/analyzer` | Aturan per bahasa + ekstraksi snippet; kontrak `finding` sudah ada di `components.py`. |
| P1 | `features/findings` | Sorting/search + tombol History; komponen daftar/detail sudah siap. |
| P2 | `features/report` | Statistik pandas + PDF A4/CSV; gunakan `fpdf2` dan aset font yang sudah ada. |
| P2 | Layar Settings `[?]` | Config sudah menyimpan semua nilai; tinggal UI edit. |
| P3 | Retensi history | Belum ada pembersihan otomatis; pertimbangkan batas baris/arsip. |

### 7.2 Risiko teknis

| Risiko | Dampak | Mitigasi |
|---|---|---|
| Terminal sempit | Layout bertumpuk/terpotong | Uji `demo --check` di 80x24; gunakan mode compact. |
| Path panjang | Tabel melebar | Gunakan truncation/ellipsis dan `max_rows`. |
| File database rusak | Config/history tidak terbaca | Atomic write sudah ada; tambahkan backup sebelum migrasi. |
| Izin OS berbeda | Layar 5/5 memblokir | Pesan error jelas + opsi standard mode. |
| API key di repo | Kebocoran rahasia | Jaga `api_key` kosong; dokumentasikan larangan commit. |

### 7.3 Definisi selesai untuk fitur berikutnya

- Ada tes unit untuk logika dan tes layar untuk navigasi.
- Tidak ada akses file langsung dari UI; semua lewat `shared/database`.
- Semua state punya tampilan kosong/error yang jelas.
- `demo --check` dan seluruh `unittest` tetap hijau.
- Fungsi baru langsung ditambahkan ke `docs/report_notes.py` agar laporan tetap lengkap.

## 8. Lampiran

### 8.1 Indeks fungsi per modul

Daftar berikut dihasilkan otomatis dari AST. Jika sebuah fungsi baru ditambahkan tanpa catatan di `docs/report_notes.py`, generator akan berhenti dan menampilkan nama fungsi yang belum didokumentasikan.

- `main.py` (1): `_ensure_local_venv`

- `turity/__main__.py` (2): `_ensure_local_venv`, `main`

- `turity/features/adminPermission/logic/permissionChecker.py` (4): `is_elevated`, `can_read`, `can_write`, `check_permissions`

- `turity/features/adminPermission/ui/screenAdminPermission.py` (4): `_tilde`, `_ensure_console_theme`, `build_admin_permission_screen`, `run_admin_permission`

- `turity/features/setup_wizard/logic/screenUsernameLogic/username_logic.py` (7): `random_default_username`, `sanitize_username`, `validate_username`, `_atomic_write_json`, `load_wizard_data`, `load_initial_state`, `save_username`

- `turity/features/setup_wizard/ui/screenUsernameInput/screenUsername.py` (5): `make_screen_console`, `_ensure_console_theme`, `build_screen`, `run_screen_username`, `main`

- `turity/features/setup_wizard/ui/selectTheme/database/storage.py` (2): `load_theme`, `save_theme`

- `turity/features/setup_wizard/ui/selectTheme/ui/selectTheme.py` (3): `_ensure_console_theme`, `build_select_theme_screen`, `run_select_theme`

- `turity/features/setup_wizard/wizard.py` (3): `build_ready_screen`, `show_ready_screen`, `run_setup_wizard`

- `turity/shared/database/storage.py` (17): `_path`, `_atomic_write`, `_merge`, `load_config`, `save_config`, `update_config`, `enabled_languages`, `validate_config`, `_ensure_history_file`, `read_history`, `_write_history`, `next_scan_id`, `append_history`, `find_history`, `set_history_pdf`, `ensure_database`, `reset_database`

- `turity/shared/fonts.py` (6): `get_font_path`, `is_valid_font_file`, `check_bundled_fonts`, `default_user_font_dir`, `install_user_fonts`, `main`

- `turity/shared/ui/components.py` (40): `title`, `doto_title`, `label`, `section_header`, `format_duration`, `scroll_window`, `scan_label`, `card`, `modal`, `_truncate_left`, `input_field`, `button`, `button_row`, `choice_row`, `numbered_choice`, `radio`, `checkbox_item`, `permission_row`, `theme_preview`, `theme_grid`, `option_row`, `option_list`, `setting_row`, `provider_tabs`, `summary_bar`, `banner`, `kv_grid`, `empty_state`, `severity_style`, `badge`, `count_severities`, `severity_summary`, `finding_row`, `finding_list`, `code_block`, `finding_detail`, `make_progress`, `history_findings_text`, `history_table`, `centered`

- `turity/shared/ui/demo.py` (12): `_foundations_page`, `_controls_page`, `_themes_page`, `_models_page`, `_findings_page`, `_states_page`, `_history_page`, `_pages`, `_frame`, `run_check`, `run_interactive`, `main`

- `turity/shared/ui/doto.py` (8): `build_bitmap`, `_encode_halfblock`, `_encode_quadrant`, `_encode_braille`, `_render_fixed_mode`, `_max_line_len`, `resolve_doto_mode`, `doto_lines`

- `turity/shared/ui/keys.py` (16): `_readchar_special_keys`, `is_tty`, `raw_terminal`, `_read_exact_with_timeout`, `_read_utf8_char`, `_read_raw_key_from_fd`, `normalize_key`, `read_line`, `_read_non_tty_key`, `read_key`, `ask_text`, `is_confirm`, `move_selection`, `move_selection_vertical`, `move_selection_horizontal`, `move_grid_selection`

- `turity/shared/ui/layout.py` (15): `brand`, `key_chip`, `step_dots`, `header`, `main_header`, `wizard_header`, `_join_hints`, `_footer_needs_wrap`, `_footer_size`, `footer`, `screen`, `main_screen`, `wizard_screen`, `modal_screen`, `show`

- `turity/shared/ui/theme.py` (4): `resolve_theme_key`, `get_palette`, `build_styles`, `make_console`

### 8.2 Perintah verifikasi

```bash
# jalankan aplikasi
./bin/python main.py

# verifikasi seluruh tes (dari folder tests)
cd tests && PYTHONPATH=.. ../bin/python -m unittest discover -q

# verifikasi komponen UI tanpa terminal interaktif
./bin/python -m turity.shared.ui.demo --check

# validasi font bawaan
./bin/python -m turity.shared.fonts --check

# buat ulang laporan ini (Markdown + PDF)
./bin/python docs/generate_progress_pdf.py
```

### 8.3 Batasan dokumen

- Laporan menjelaskan kode yang ada, bukan desain Figma atau SKPL yang belum masuk repository.
- Angka tes dan jumlah fungsi dihitung saat dokumen dibuat; jalankan ulang generator setelah menambah kode.
- Contoh output visual berupa sketsa ASCII, bukan tangkapan layar terminal.
