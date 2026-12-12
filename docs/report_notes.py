"""Indonesian notes and grouping for the Turity progress report.

Every function collected from the source tree must have an entry in ``NOTES``.
The generator fails loudly when a new function is added without a note, so the
report can never silently skip part of the codebase.
"""

from __future__ import annotations

MAIN = "main.py"
DUNDER_MAIN = "turity/__main__.py"
WIZARD = "turity/features/setup_wizard/wizard.py"
USERNAME_LOGIC = (
    "turity/features/setup_wizard/logic/screenUsernameLogic/username_logic.py"
)
USERNAME_UI = (
    "turity/features/setup_wizard/ui/screenUsernameInput/screenUsername.py"
)
THEME_DB = "turity/features/setup_wizard/ui/selectTheme/database/storage.py"
THEME_UI = "turity/features/setup_wizard/ui/selectTheme/ui/selectTheme.py"
PERMISSION_LOGIC = (
    "turity/features/adminPermission/logic/permissionChecker.py"
)
PERMISSION_UI = (
    "turity/features/adminPermission/ui/screenAdminPermission.py"
)
DATABASE = "turity/shared/database/storage.py"
THEME = "turity/shared/ui/theme.py"
LAYOUT = "turity/shared/ui/layout.py"
COMPONENTS = "turity/shared/ui/components.py"
KEYS = "turity/shared/ui/keys.py"
DOTO = "turity/shared/ui/doto.py"
DEMO = "turity/shared/ui/demo.py"
FONTS = "turity/shared/fonts.py"

# ``module::function`` -> one-paragraph Indonesian explanation.
NOTES: dict[str, str] = {
    f"{MAIN}::_ensure_local_venv": (
        "Mengecek apakah `rich` dapat diimpor. Jika belum, proses dijalankan ulang "
        "memakai Python dari venv lokal (`bin/python`, `bin/python3`, atau "
        "`Scripts/python.exe`) supaya `python main.py` tetap bekerja tanpa aktivasi "
        "venv manual."
    ),
    f"{DUNDER_MAIN}::_ensure_local_venv": (
        "Versi yang sama untuk `python -m turity`; setelah re-exec, modul dijalankan "
        "ulang dengan interpreter venv agar seluruh dependency tersedia."
    ),
    f"{DUNDER_MAIN}::main": (
        "Entry point CLI: memastikan venv, menjalankan `run_setup_wizard()`, lalu "
        "mengembalikan kode 0 saat sukses atau 130 saat dibatalkan (Ctrl+C)."
    ),
    f"{WIZARD}::build_ready_screen": (
        "Menyusun layar ringkasan setelah setup: judul Doto (atau teks saat compact), "
        "`kv_grid` berisi username/tema/model/folder, banner READY, dan tombol "
        "Re-run/Finish. Lebar kartu dan padding menyesuaikan ukuran terminal."
    ),
    f"{WIZARD}::show_ready_screen": (
        "Memuat config, membuat Console sesuai tema aktif, menggambar layar siap, lalu "
        "membaca satu tombol. `r` mengembalikan `rerun`; Enter/Esc/q mengembalikan "
        "`exit`."
    ),
    f"{WIZARD}::run_setup_wizard": (
        "Orkestrator utama: Step 1 (username) -> Step 4 (tema) -> Step 5 (izin) -> "
        "Ready, dengan navigasi Back dan loop re-run. Mengembalikan dict berisi "
        "username/tema, atau `None` bila pengguna keluar."
    ),
    f"{USERNAME_LOGIC}::random_default_username": (
        "Memilih satu nama Sunda/Jawa secara acak dari `SUNDANESE_JAVANESE_NAMES`; "
        "menerima `random.Random` agar hasil bisa deterministik di tes."
    ),
    f"{USERNAME_LOGIC}::sanitize_username": (
        "Mengubah nilai menjadi string lalu memangkas spasi awal/akhir (`.strip()`); "
        "`None` menjadi string kosong."
    ),
    f"{USERNAME_LOGIC}::validate_username": (
        "Memvalidasi username: tidak boleh kosong dan tidak boleh mengandung karakter "
        "kontrol (ASCII < 32, DEL, atau C1). Mengembalikan `(ok, cleaned, error)`."
    ),
    f"{USERNAME_LOGIC}::_atomic_write_json": (
        "Menulis JSON ke file sementara `*.tmp` lalu `os.replace()` agar file tidak "
        "pernah setengah jadi; folder induk dibuat otomatis bila belum ada."
    ),
    f"{USERNAME_LOGIC}::load_wizard_data": (
        "Membaca `setupWizard.json`. File tidak ada menghasilkan `{}`; isi yang bukan "
        "objek JSON memunculkan `ValueError`."
    ),
    f"{USERNAME_LOGIC}::load_initial_state": (
        "Menggabungkan config bersama dan `setupWizard.json` untuk menentukan username "
        "awal (fallback nama acak bila kosong/placeholder `Dina`) dan theme key yang "
        "sudah dinormalisasi."
    ),
    f"{USERNAME_LOGIC}::save_username": (
        "Memvalidasi lalu menyimpan username ke dua tempat: `configs.json` lewat "
        "`database.update_config()` dan `setupWizard.json` secara atomik, sambil "
        "mempertahankan field lain."
    ),
    f"{USERNAME_UI}::make_screen_console": (
        "Membuat `rich.Console` bertema Turity; keyword tambahan diteruskan ke "
        "Console (misalnya `width`/`height`) untuk pengujian."
    ),
    f"{USERNAME_UI}::_ensure_console_theme": (
        "Jika Console yang diberikan pemanggil belum memiliki style `t.*`, tema "
        "Turity di-push agar warna tetap konsisten."
    ),
    f"{USERNAME_UI}::build_screen": (
        "Menyusun frame Setup 1/5: hero Doto, input username (state fokus/error), "
        "banner error, tombol Next, lalu `layout.wizard_screen`. Ukuran kartu dan mode "
        "judul menyesuaikan lebar/tinggi terminal."
    ),
    f"{USERNAME_UI}::run_screen_username": (
        "Loop interaktif Setup 1/5. Mode TTY membaca per tombol (Enter, Backspace, "
        "Ctrl+U, karakter); mode non-TTY membaca satu baris. Mengembalikan username "
        "tersimpan atau `None` saat Ctrl+C/EOF."
    ),
    f"{USERNAME_UI}::main": (
        "Entry point mandiri layar 1/5; mengembalikan 0 saat sukses dan 130 saat "
        "dibatalkan."
    ),
    f"{THEME_DB}::load_theme": (
        "Membaca nilai `theme` dari config bersama; default `Dark` bila belum ada."
    ),
    f"{THEME_DB}::save_theme": (
        "Menyimpan nama tema pilihan lewat `database.update_config({'theme': ...})`."
    ),
    f"{THEME_UI}::_ensure_console_theme": (
        "Memastikan Console eksternal memiliki style `t.*` dengan mem-push theme "
        "Turity bila belum ada."
    ),
    f"{THEME_UI}::build_select_theme_screen": (
        "Menyusun frame Setup 4/5: hero, grid 2x2 `theme_grid` (atau `choice_row` saat "
        "compact), tombol Back/Apply, dan footer hint."
    ),
    f"{THEME_UI}::run_select_theme": (
        "Loop pemilihan tema dengan panah pada grid 2x2. Enter menyimpan nama tema dan "
        "mengembalikannya; Esc/Ctrl+C/EOF mengembalikan `None`."
    ),
    f"{PERMISSION_LOGIC}::is_elevated": (
        "Mendeteksi hak admin: `IsUserAnAdmin()` di Windows dan `os.geteuid() == 0` "
        "di POSIX."
    ),
    f"{PERMISSION_LOGIC}::can_read": (
        "True bila path adalah direktori yang dapat dibaca dan dimasuki "
        "(`os.R_OK | os.X_OK`)."
    ),
    f"{PERMISSION_LOGIC}::can_write": (
        "True bila folder (atau induk terdekat yang sudah ada) dapat ditulis, sehingga "
        "folder yang belum dibuat tidak salah ditolak."
    ),
    f"{PERMISSION_LOGIC}::check_permissions": (
        "Mengembalikan dict `read_source`, `write_local` (config + report), dan "
        "`elevated` untuk direktori proyek yang akan dipindai."
    ),
    f"{PERMISSION_UI}::_tilde": (
        "Mengganti prefix direktori home dengan `~/` agar path lebih ringkas."
    ),
    f"{PERMISSION_UI}::_ensure_console_theme": (
        "Memastikan Console eksternal memiliki style `t.*` sebelum layar digambar."
    ),
    f"{PERMISSION_UI}::build_admin_permission_screen": (
        "Menyusun frame Setup 5/5: tiga `permission_row`, banner error bila izin wajib "
        "kurang, `summary_bar` (user/model/API/tema), tombol Standard/Admin, dan header "
        "kartu `SYSTEM PERMISSION SCOPE`."
    ),
    f"{PERMISSION_UI}::run_admin_permission": (
        "Memeriksa izin setiap loop, menggambar layar, lalu memproses Enter (admin) "
        "atau S (standard) saat izin siap; Esc/Ctrl+C/EOF menghasilkan `None`."
    ),
    f"{DATABASE}::_path": (
        "Helper kecil: memakai `Path(value)` bila path diberikan, selain itu memakai "
        "path default modul."
    ),
    f"{DATABASE}::_atomic_write": (
        "Menulis lewat file `.tmp` di folder yang sama lalu `os.replace()`, sehingga "
        "pembaca tidak pernah melihat file setengah jadi."
    ),
    f"{DATABASE}::_merge": (
        "Deep-merge `values` ke salinan `defaults`: dict bersarang digabung rekursif, "
        "nilai lain ditimpa."
    ),
    f"{DATABASE}::load_config": (
        "Membaca `configs.json`; bila belum ada, file default dibuat. Key baru dari "
        "`DEFAULT_CONFIG` otomatis ditambahkan dan file ditulis ulang."
    ),
    f"{DATABASE}::save_config": (
        "Menulis seluruh config sebagai JSON indentasi 2 secara atomik."
    ),
    f"{DATABASE}::update_config": (
        "Merge perubahan ke config tersimpan (termasuk nested dict), menyimpannya, dan "
        "mengembalikan config hasil merge."
    ),
    f"{DATABASE}::enabled_languages": (
        "Mengembalikan `{ekstensi: nama}` hanya untuk bahasa yang flag `enabled`-nya "
        "true."
    ),
    f"{DATABASE}::validate_config": (
        "Memeriksa `ai_engine`, `api_provider`, `min_severity`, `languages`, dan `scan`; "
        "mengembalikan daftar masalah (list kosong berarti valid)."
    ),
    f"{DATABASE}::_ensure_history_file": (
        "Membuat `history.csv` berisi header bila file belum ada atau masih kosong."
    ),
    f"{DATABASE}::read_history": (
        "Membaca semua baris menjadi dict; kolom angka dikonversi ke `int`, "
        "`languages` dipecah dari `;` menjadi list, dan urutan default terbaru lebih "
        "dulu."
    ),
    f"{DATABASE}::_write_history": (
        "Menulis ulang seluruh history secara atomik; list bahasa digabung dengan `;` "
        "dan diurutkan."
    ),
    f"{DATABASE}::next_scan_id": (
        "Mencari nomor `TR-` tertinggi di history lalu mengembalikan ID berikutnya "
        "dalam format tiga digit (`TR-001`, `TR-002`, ...)."
    ),
    f"{DATABASE}::append_history": (
        "Menambah satu baris scan; `scan_id` dan `date` diisi otomatis bila kosong, "
        "sedangkan `languages` list/set digabung dengan `;`."
    ),
    f"{DATABASE}::find_history": (
        "Mencari satu record berdasarkan `scan_id`; mengembalikan `None` bila tidak "
        "ada."
    ),
    f"{DATABASE}::set_history_pdf": (
        "Menyimpan path PDF hasil export ke baris scan terkait; mengembalikan `True` "
        "bila record ditemukan."
    ),
    f"{DATABASE}::ensure_database": (
        "Membuat folder dan kedua file database bila belum ada, sekaligus meningkatkan "
        "skema config lama."
    ),
    f"{DATABASE}::reset_database": (
        "Mengembalikan config ke default dan mengosongkan history (header tetap "
        "dipertahankan)."
    ),
    f"{THEME}::resolve_theme_key": (
        "Menormalkan key atau nama tampilan tema (`Dark Inverted`, `dark-inverted`, "
        "spasi, dan lain-lain) menjadi key palette; nilai tidak dikenal jatuh ke "
        "`dark`."
    ),
    f"{THEME}::get_palette": (
        "Mengembalikan dict warna untuk satu tema; key tidak dikenal memakai palette "
        "dark."
    ),
    f"{THEME}::build_styles": (
        "Membangun mapping style Rich `t.*` dari palette, termasuk border, tombol, "
        "badge severity, banner, dan style progress bar."
    ),
    f"{THEME}::make_console": (
        "Membuat Console dengan Theme hasil `build_styles()`; highlight dimatikan "
        "secara default agar kode tidak diwarnai otomatis."
    ),
    f"{LAYOUT}::brand": (
        "Menyusun teks brand `■ TURITY · v1.0` plus detail opsional (path, jumlah) "
        "memakai style token."
    ),
    f"{LAYOUT}::key_chip": (
        "Membuat chip shortcut seperti ` H  History`; mendukung state disabled dan "
        "posisi label di kiri atau kanan tombol."
    ),
    f"{LAYOUT}::step_dots": (
        "Menampilkan kotak progress wizard tiga state: langkah lampau, sekarang, dan "
        "akan datang."
    ),
    f"{LAYOUT}::header": (
        "Top bar tiga kolom (kiri/tengah/kanan) dengan garis bawah tunggal."
    ),
    f"{LAYOUT}::main_header": (
        "Header layar utama: chip History (bisa disabled) + brand + chip Settings."
    ),
    f"{LAYOUT}::wizard_header": (
        "Header wizard: caption langkah, brand, dan `step_dots`."
    ),
    f"{LAYOUT}::_join_hints": (
        "Menggabungkan pasangan `(tombol, aksi)` dengan separator muted."
    ),
    f"{LAYOUT}::_footer_needs_wrap": (
        "Menentukan apakah footer satu baris tidak muat pada lebar terminal tertentu."
    ),
    f"{LAYOUT}::_footer_size": (
        "Menghitung jumlah baris Layout yang dibutuhkan footer, termasuk saat hint "
        "harus dibungkus."
    ),
    f"{LAYOUT}::footer": (
        "Bottom bar dengan garis atas; otomatis membungkus hint pada terminal sempit."
    ),
    f"{LAYOUT}::screen": (
        "Menggabungkan header (3 baris), body, dan footer menjadi satu Layout penuh; "
        "body dapat dipusatkan dan diberi padding."
    ),
    f"{LAYOUT}::main_screen": (
        "Template layar utama: `main_header` + footer + body."
    ),
    f"{LAYOUT}::wizard_screen": (
        "Template layar wizard: `wizard_header` + footer + body."
    ),
    f"{LAYOUT}::modal_screen": (
        "Template layar modal/dialog dengan header generik dan footer hint."
    ),
    f"{LAYOUT}::show": (
        "Membersihkan terminal lalu mencetak satu frame Layout setinggi Console."
    ),
    f"{COMPONENTS}::title": (
        "Judul teks besar di tengah; `spaced=True` memberi jarak antar huruf."
    ),
    f"{COMPONENTS}::doto_title": (
        "Judul pixel-matrix Doto; otomatis memilih half-block, quadrant, atau plain "
        "sesuai lebar yang tersedia."
    ),
    f"{COMPONENTS}::label": (
        "Label kecil uppercase dengan teks tambahan opsional di kanan."
    ),
    f"{COMPONENTS}::section_header": (
        "Satu baris berisi label di kiri dan hint di kanan."
    ),
    f"{COMPONENTS}::format_duration": (
        "Mengubah jumlah detik menjadi teks `03m 42s`."
    ),
    f"{COMPONENTS}::scroll_window": (
        "Menghitung rentang `(start, end)` agar baris terpilih tetap terlihat pada "
        "daftar pendek."
    ),
    f"{COMPONENTS}::scan_label": (
        "Membuat teks progress `Analyzing [PYTHON] path`."
    ),
    f"{COMPONENTS}::card": (
        "Panel utama dengan border; mendukung header strip penuh, hint, highlight, "
        "lebar tetap, dan padding."
    ),
    f"{COMPONENTS}::modal": (
        "Dialog di tengah dengan heading, body, tag opsional, dan baris tombol."
    ),
    f"{COMPONENTS}::_truncate_left": (
        "Memotong teks dari kiri dengan `…` agar muat dalam jumlah kolom terminal."
    ),
    f"{COMPONENTS}::input_field": (
        "Kotak input dengan empat state (default/focused/disabled/error), masking, "
        "placeholder, hint, dan truncation kiri."
    ),
    f"{COMPONENTS}::button": (
        "Tombol primary (solid accent) atau secondary (border); mode compact "
        "menghasilkan teks saja."
    ),
    f"{COMPONENTS}::button_row": (
        "Baris tombol rata kanan dengan catatan opsional di kiri."
    ),
    f"{COMPONENTS}::choice_row": (
        "Pilihan horizontal dua baris: nama opsi dan subteks."
    ),
    f"{COMPONENTS}::numbered_choice": (
        "Pilihan bernomor untuk severity dengan penanda pilihan aktif."
    ),
    f"{COMPONENTS}::radio": (
        "Radio button `(●) teks` dengan subteks opsional."
    ),
    f"{COMPONENTS}::checkbox_item": (
        "Baris izin dengan checkbox `[x]`/`[ ]` dan badge."
    ),
    f"{COMPONENTS}::permission_row": (
        "Baris izin ala Figma: badge kiri, heading + deskripsi di kanan, plus tanda "
        "OK/X."
    ),
    f"{COMPONENTS}::theme_preview": (
        "Kartu mini satu tema yang digambar memakai warna tema itu sendiri."
    ),
    f"{COMPONENTS}::theme_grid": (
        "Grid 2x2 preview tema; versi compact memakai `choice_row`."
    ),
    f"{COMPONENTS}::option_row": (
        "Satu baris opsi model/provider dengan deskripsi, meta, dan tag."
    ),
    f"{COMPONENTS}::option_list": (
        "Daftar opsi vertikal yang dapat di-scroll dan tetap menjaga pilihan terlihat."
    ),
    f"{COMPONENTS}::setting_row": (
        "Baris Settings: label di kiri, kontrol di kanan, opsional deskripsi dan hint."
    ),
    f"{COMPONENTS}::provider_tabs": (
        "Tab horizontal provider Claude/ChatGPT/DeepSeek/Gemini."
    ),
    f"{COMPONENTS}::summary_bar": (
        "Strip ringkasan satu baris dengan tag status dan opsi boxed."
    ),
    f"{COMPONENTS}::banner": (
        "Strip status info/success/warning/error; `flat=True` menghasilkan versi tanpa "
        "border."
    ),
    f"{COMPONENTS}::kv_grid": (
        "Grid label/value multi-kolom untuk metadata ringkasan."
    ),
    f"{COMPONENTS}::empty_state": (
        "Pesan kosong di tengah untuk list atau hasil pencarian yang kosong."
    ),
    f"{COMPONENTS}::severity_style": (
        "Mengembalikan style `t.sev.*` berdasarkan nama severity."
    ),
    f"{COMPONENTS}::badge": (
        "Pill flat untuk severity/status; `long=True` menampilkan nama penuh."
    ),
    f"{COMPONENTS}::count_severities": (
        "Menghitung jumlah temuan untuk setiap severity."
    ),
    f"{COMPONENTS}::severity_summary": (
        "Membuat ringkasan `2 CRIT · 4 HIGH · ...` dari dict hitungan."
    ),
    f"{COMPONENTS}::finding_row": (
        "Satu baris temuan berisi badge, judul, dan lokasi `file:baris`; mendukung "
        "state selected."
    ),
    f"{COMPONENTS}::finding_list": (
        "Panel kiri daftar temuan dengan scroll dan ringkasan severity."
    ),
    f"{COMPONENTS}::code_block": (
        "Snippet kode bernomor baris; baris flagged/fixed diberi highlight berbeda."
    ),
    f"{COMPONENTS}::finding_detail": (
        "Panel kanan detail temuan: deskripsi, snippet kode, dan rekomendasi."
    ),
    f"{COMPONENTS}::make_progress": (
        "Progress bar scanning dengan jumlah file, persentase, elapsed, dan batas "
        "timeout."
    ),
    f"{COMPONENTS}::history_findings_text": (
        "Teks kolom temuan pada history; status non-DONE menampilkan note error."
    ),
    f"{COMPONENTS}::history_table": (
        "Tabel History berisi tanggal, direktori, status, temuan, durasi, dan PDF; "
        "mode compact menyembunyikan dua kolom terakhir."
    ),
    f"{COMPONENTS}::centered": (
        "Wrapper `Align.center` untuk renderable."
    ),
    f"{KEYS}::_readchar_special_keys": (
        "Membangun mapping nilai tombol dari library `readchar` ke nama Turity."
    ),
    f"{KEYS}::is_tty": (
        "True bila `stdin` terhubung ke terminal interaktif."
    ),
    f"{KEYS}::raw_terminal": (
        "Context manager cbreak agar tombol tidak echo; atribut termios lama "
        "dikembalikan saat keluar."
    ),
    f"{KEYS}::_read_exact_with_timeout": (
        "Menunggu satu byte dari file descriptor dengan batas waktu memakai `select`."
    ),
    f"{KEYS}::_read_utf8_char": (
        "Mendekode satu karakter ASCII atau UTF-8 multi-byte dari file descriptor."
    ),
    f"{KEYS}::_read_raw_key_from_fd": (
        "Membaca satu keypress atau escape sequence CSI/SS3/Alt secara atomik."
    ),
    f"{KEYS}::normalize_key": (
        "Menormalkan input mentah menjadi konstanta (`enter`, `esc`, panah, dan "
        "sebagainya) atau satu karakter; Ctrl+C dapat memunculkan `KeyboardInterrupt`."
    ),
    f"{KEYS}::read_line": (
        "Membaca satu baris penuh pada mode non-TTY; EOF memunculkan `EOFError`."
    ),
    f"{KEYS}::_read_non_tty_key": (
        "Fallback non-TTY: membaca baris, baris kosong dianggap Enter, karakter "
        "pertama dinormalisasi."
    ),
    f"{KEYS}::read_key": (
        "API utama: menunggu satu tombol dan mengembalikan nama ternormalisasi; "
        "mendukung `key_reader` untuk pengujian."
    ),
    f"{KEYS}::ask_text": (
        "Membaca satu baris lewat Console dan mengembalikan hasil `.strip()`."
    ),
    f"{KEYS}::is_confirm": (
        "True untuk tombol Enter atau Space."
    ),
    f"{KEYS}::move_selection": (
        "Navigasi indeks dengan panah (wrap) untuk daftar satu dimensi."
    ),
    f"{KEYS}::move_selection_vertical": (
        "Wrapper navigasi vertikal (atas/bawah)."
    ),
    f"{KEYS}::move_selection_horizontal": (
        "Wrapper navigasi horizontal (kiri/kanan)."
    ),
    f"{KEYS}::move_grid_selection": (
        "Navigasi grid 2D (misalnya tema 2x2) dengan wrap per baris/kolom."
    ),
    f"{DOTO}::build_bitmap": (
        "Menyusun bitmap 7 baris dari glyph Doto untuk sebuah teks, termasuk letter "
        "gap dan word gap."
    ),
    f"{DOTO}::_encode_halfblock": (
        "Mengubah bitmap 7 baris menjadi 4 baris karakter half-block (U+2580, U+2584, U+2588)."
    ),
    f"{DOTO}::_encode_quadrant": (
        "Mengubah bitmap menjadi karakter quadrant 2x2 yang lebih padat."
    ),
    f"{DOTO}::_encode_braille": (
        "Mengubah bitmap menjadi karakter Braille 2x4, mode paling padat."
    ),
    f"{DOTO}::_render_fixed_mode": (
        "Merender teks dengan mode tertentu; mode tidak dikenal memunculkan "
        "`ValueError`."
    ),
    f"{DOTO}::_max_line_len": (
        "Mengembalikan panjang baris terpanjang dari hasil render."
    ),
    f"{DOTO}::resolve_doto_mode": (
        "Memilih mode konkret: mode eksplisit, atau otomatis halfblock -> quadrant -> "
        "plain sesuai `max_width`."
    ),
    f"{DOTO}::doto_lines": (
        "API utama: mengembalikan daftar baris Unicode siap ditampilkan."
    ),
    f"{DEMO}::_foundations_page": (
        "Halaman demo tipografi, label, card, badge, dan token dasar."
    ),
    f"{DEMO}::_controls_page": (
        "Halaman demo input, tombol, radio, checkbox, dan chooser."
    ),
    f"{DEMO}::_themes_page": (
        "Halaman demo preview empat tema."
    ),
    f"{DEMO}::_models_page": (
        "Halaman demo option list dan provider tabs."
    ),
    f"{DEMO}::_findings_page": (
        "Halaman demo daftar dan detail temuan."
    ),
    f"{DEMO}::_states_page": (
        "Halaman demo banner, empty state, dan modal."
    ),
    f"{DEMO}::_history_page": (
        "Halaman demo tabel history."
    ),
    f"{DEMO}::_pages": (
        "Menggabungkan semua halaman demo menjadi daftar (nama, body, hints)."
    ),
    f"{DEMO}::_frame": (
        "Membungkus body demo dengan `layout.main_screen`."
    ),
    f"{DEMO}::run_check": (
        "Mode `--check`: merender semua halaman ke Console non-interaktif lalu keluar."
    ),
    f"{DEMO}::run_interactive": (
        "Mode interaktif: navigasi halaman dengan panah dan keluar dengan q."
    ),
    f"{DEMO}::main": (
        "Entry point `python -m turity.shared.ui.demo`; memparse `--check`, `--theme`, "
        "`--width`, dan `--height`."
    ),
    f"{FONTS}::get_font_path": (
        "Mengembalikan path `.ttf` sesuai role (`display`, `display_bold`, "
        "`mono_regular`, `mono_medium`, `mono_bold`); error bila role/file tidak ada."
    ),
    f"{FONTS}::is_valid_font_file": (
        "Memeriksa file ada, berukuran lebih dari 1 KB, dan header TrueType/OpenType-"
        "nya valid."
    ),
    f"{FONTS}::check_bundled_fonts": (
        "Mengembalikan `{role: valid}` untuk seluruh font bawaan."
    ),
    f"{FONTS}::default_user_font_dir": (
        "Menentukan folder font per pengguna: macOS, Windows, atau "
        "`~/.local/share/fonts/turity` di Linux."
    ),
    f"{FONTS}::install_user_fonts": (
        "Menyalin font bawaan ke folder pengguna dan menjalankan `fc-cache` bila "
        "tersedia."
    ),
    f"{FONTS}::main": (
        "CLI `python -m turity.shared.fonts --check|--install`; mengembalikan 0 bila "
        "semua font valid."
    ),
}


MODULE_INTROS: dict[str, str] = {
    MAIN: (
        "Pintu masuk paling luar. File ini sengaja tipis: memastikan dependency "
        "tersedia, lalu menyerahkan kendali ke paket `turity`."
    ),
    DUNDER_MAIN: (
        "Entry point paket sekaligus tempat pertama yang dijalankan saat memakai "
        "`python -m turity`."
    ),
    WIZARD: (
        "Orkestrator yang menyatukan layar-layar setup menjadi satu alur dengan "
        "navigasi maju/mundur dan layar ringkasan akhir."
    ),
    USERNAME_LOGIC: (
        "Lapisan logika murni untuk Setup 1/5: sanitasi, validasi, pemilihan nama "
        "default, dan penyimpanan ganda ke `configs.json` + `setupWizard.json`."
    ),
    USERNAME_UI: (
        "Layar Rich untuk Setup 1/5. Semua elemen visual memakai komponen bersama; "
        "file ini hanya mengatur layout, state input, dan loop tombol."
    ),
    THEME_DB: (
        "Adapter tipis antara layar pemilihan tema dan database bersama. Tidak ada "
        "format file yang diduplikasi di sini."
    ),
    THEME_UI: (
        "Layar Setup 4/5: grid preview empat tema, navigasi 2x2, dan penyimpanan "
        "pilihan ke config."
    ),
    PERMISSION_LOGIC: (
        "Pemeriksaan izin sistem yang bersifat read-only. Tidak ada state aplikasi "
        "yang diubah; hanya kondisi OS yang dibaca."
    ),
    PERMISSION_UI: (
        "Layar Setup 5/5: menampilkan tiga cakupan izin, status siap/terblokir, "
        "ringkasan config, dan pilihan mode standard/admin."
    ),
    DATABASE: (
        "Satu-satunya tempat yang boleh membuka `configs.json` dan `history.csv`. "
        "Semua fitur memakai API di `turity.shared.database`, sehingga format file "
        "hanya diubah di sini."
    ),
    THEME: (
        "Sumber kebenaran warna dan style: empat palette, resolver nama tema, dan "
        "pembangun mapping style `t.*` untuk Rich."
    ),
    LAYOUT: (
        "Kerangka layar penuh: top bar, body, bottom bar, dan helper hint. Semua "
        "layar memakai modul ini agar chrome tetap konsisten."
    ),
    COMPONENTS: (
        "Katalog widget Rich yang dipakai ulang di semua layar. Fungsi di sini hanya "
        "mengembalikan renderable; tidak ada yang mencetak langsung."
    ),
    KEYS: (
        "Pembaca keyboard lintas platform: escape sequence, UTF-8, mode non-TTY, dan "
        "helper navigasi daftar/grid."
    ),
    DOTO: (
        "Renderer judul pixel-matrix 5x7 yang meniru typeface Doto memakai karakter "
        "Unicode, tanpa gambar."
    ),
    DEMO: (
        "Galeri komponen interaktif sekaligus alat verifikasi non-interaktif untuk "
        "memastikan semua komponen dapat dirender pada berbagai ukuran terminal."
    ),
    FONTS: (
        "Utilitas font bersama: lookup aset, validasi file, instalasi font pengguna, "
        "dan CLI `--check`/`--install`."
    ),
}


GROUPS: list[tuple[str, str, list[str]]] = [
    (
        "3.1",
        "Entry point",
        [MAIN, DUNDER_MAIN],
    ),
    (
        "3.2",
        "Orkestrasi setup wizard",
        [WIZARD],
    ),
    (
        "3.3",
        "Setup 1/5 - Username",
        [USERNAME_LOGIC, USERNAME_UI],
    ),
    (
        "3.4",
        "Setup 4/5 - Tema terminal",
        [THEME_DB, THEME_UI],
    ),
    (
        "3.5",
        "Setup 5/5 - Izin admin dan file",
        [PERMISSION_LOGIC, PERMISSION_UI],
    ),
    (
        "3.6",
        "Shared database",
        [DATABASE],
    ),
    (
        "3.7",
        "Shared UI - theme",
        [THEME],
    ),
    (
        "3.8",
        "Shared UI - layout",
        [LAYOUT],
    ),
    (
        "3.9",
        "Shared UI - components",
        [COMPONENTS],
    ),
    (
        "3.10",
        "Shared UI - keys",
        [KEYS],
    ),
    (
        "3.11",
        "Shared UI - doto",
        [DOTO],
    ),
    (
        "3.12",
        "Shared UI - demo",
        [DEMO],
    ),
    (
        "3.13",
        "Font assets",
        [FONTS],
    ),
]
