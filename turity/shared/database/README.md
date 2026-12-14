# Shared Database

Satu tempat penyimpanan data untuk semua fitur Turity. **Fitur tidak boleh
membuka `configs.json` atau `history.csv` secara langsung** — selalu lewat
`turity.shared.database`, supaya format file hanya diubah di satu lokasi.

```
turity/shared/database/
├── common.py           path (~/.turity/) dan helper tulis atomik/merge
├── config_storage.py   implementasi baca/tulis configs.json
├── history_storage.py  implementasi baca/tulis history.csv
├── lifecycle.py        pembuatan dan reset database
└── __init__.py         API publik

~/.turity/              (dibuat otomatis saat runtime oleh ensure_database())
├── configs.json        pengaturan aplikasi
└── history.csv         satu baris per sesi scan
```

## Mulai cepat

```python
from turity.shared import database

config = database.load_config()
database.update_config({"min_severity": "HIGH"})
database.update_config({"scan": {"timeout_seconds": 300}})   # merge nested

scan_id = database.append_history({
    "username": config["username"],
    "directory": "/workspace/app",
    "status": "DONE",
    "total_files": 142,
    "languages": {"Python", "HTML"},   # list/set -> "HTML;Python"
    "critical": 2,
    "high": 4,
    "medium": 7,
    "low": 5,
    "total_findings": 18,
    "duration_seconds": 222,
})

for record in database.read_history():     # terbaru lebih dulu
    print(record["scan_id"], record["directory"], record["total_findings"])

database.set_history_pdf(scan_id, "~/turity-reports/app_TR001.pdf")
```

## API publik

| Fungsi | Kegunaan |
|---|---|
| `load_config()` | Baca config + isi otomatis key yang belum ada |
| `save_config(config)` | Tulis seluruh config (atomik) |
| `update_config(changes)` | Merge perubahan ke config, termasuk nested dict |
| `enabled_languages(config=None)` | `{".py": "Python"}` untuk bahasa yang aktif |
| `validate_config(config=None)` | Daftar masalah; kosong berarti valid |
| `ensure_database()` | Buat folder/file dan upgrade skema config lama |
| `reset_database()` | Kembalikan config ke default, kosongkan history |
| `read_history(newest_first=True)` | Semua record; angka sudah `int`, `languages` list |
| `next_scan_id()` | `TR-001`, `TR-002`, ... berdasarkan nomor tertinggi |
| `append_history(record)` | Tambah satu scan, kembalikan `scan_id` |
| `find_history(scan_id)` | Satu record atau `None` |
| `set_history_pdf(scan_id, path)` | Simpan lokasi PDF hasil export |

## Skema `configs.json`

| Key | Tipe | Default | Catatan |
|---|---|---|---|
| `schema_version` | int | `1` | Versi skema |
| `username` | str | `"Dina"` | Dipakai di history & PDF |
| `theme` | str | `"Dark"` | **Dikelola modul tema**, database menyimpan apa adanya |
| `ai_engine` | str | `"local"` | `local` atau `api` |
| `model` | str | `"qwen2.5-coder-0.5b"` | Model lokal terpilih |
| `api_provider` | str | `"claude"` | `claude`, `chatgpt`, `deepseek`, `gemini` |
| `api_key` | str | `""` | Disimpan lokal, jangan di-commit |
| `min_severity` | str | `"MEDIUM"` | `CRITICAL`, `HIGH`, `MEDIUM`, `LOW` |
| `pdf_export_dir` | str | `"~/turity-reports"` | Folder export PDF |
| `languages` | object | 12 ekstensi | `{ext: {"name": str, "enabled": bool}}` |
| `scan.timeout_seconds` | int | `480` | Batas waktu per scan (detik) |
| `scan.timeout_seconds` | int | `480` | Auto-timeout (08:00) |

Key baru di `DEFAULT_CONFIG` otomatis ditambahkan ke file lama saat
`load_config()` dipanggil. Key yang tidak dikenal tetap dipertahankan.

## Kolom `history.csv`

| Kolom | Contoh | Catatan |
|---|---|---|
| `scan_id` | `TR-001` | Otomatis jika kosong |
| `date` | `2026-12-01 19:24` | Otomatis jika kosong |
| `username` | `luthfi.dev` | Operator saat scan |
| `directory` | `/workspace/app` | Satu direktori per sesi |
| `status` | `DONE` / `ERR` | |
| `total_files` | `142` | |
| `languages` | `Python;HTML` | Di file dipisah `;`, dibaca sebagai list |
| `critical` / `high` / `medium` / `low` | `2` | Jumlah temuan |
| `total_findings` | `18` | |
| `duration_seconds` | `222` | |
| `pdf_path` | `~/turity-reports/...pdf` | Kosong sampai export |
| `note` | `Timeout limit (08:00)` | Alasan error saat `status=ERR` |

## Aturan untuk kontributor

1. Jangan `open("configs.json")` / `open("history.csv")` di fitur.
2. Jangan menulis `configs.json` langsung; pakai `update_config()`.
3. Untuk scan baru, cukup panggil `append_history()`; id dan tanggal diisi otomatis.
4. Field `theme` bukan milik modul ini — jangan menormalisasi nilainya di sini.
5. File ditulis secara atomik (`.tmp` lalu `os.replace`), jadi aman dari file setengah jadi.
6. `configs.json` dan `history.csv` disimpan di `~/.turity/` (`CONFIG_DIR`), dibuat otomatis oleh `ensure_database()`. Export PDF ke `~/turity-reports/` (`REPORT_DIR`).
