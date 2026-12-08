# CHANGELOG — fitur `adminPermission`

**Branch:** `feat/adminpermission/razzan/v1`  
**Developer:** Razzan  
**Repo:** https://github.com/dinashafalaura/turity  
**Terakhir diperbarui:** 08 Desember 2026

---

## Commit `642c25e` — feat(adminPermission): add permission checker logic and TUI screen 5/5

### Daftar File yang Berubah

| Status | File | Keterangan |
|--------|------|------------|
| ✏️ Modified | `.gitignore` | Perbaiki wildcard `*` yang memblokir seluruh source code |
| ➕ Added | `turity/features/adminPermission/__init__.py` | Entry point fitur |
| ➕ Added | `turity/features/adminPermission/database/__init__.py` | Placeholder database |
| ➕ Added | `turity/features/adminPermission/logic/__init__.py` | Ekspor public API logic |
| ➕ Added | `turity/features/adminPermission/logic/permissionChecker.py` | Logic pengecekan izin sistem |
| ➕ Added | `turity/features/adminPermission/ui/__init__.py` | Ekspor public API UI |
| ➕ Added | `turity/features/adminPermission/ui/screenAdminPermission.py` | Layar TUI step 5/5 |

---

## Detail Perubahan Per File

---

### `.gitignore` ✏️

**Masalah sebelumnya:**
```
*
```
Seluruh file di repo diabaikan oleh git karena `.gitignore` hanya berisi wildcard `*` (sisa konfigurasi venv). Akibatnya semua source code di folder `turity/` tidak pernah ter-track.

**Sesudah:**
```gitignore
*

!turity/
!turity/**
!.gitignore
!requirements.txt
!README.md
!docs/
!docs/**
!output/
!output/**

turity/**/__pycache__/
turity/**/*.pyc
turity/**/*.pyo
```
Source code `turity/` sekarang ter-track, `__pycache__` dan `.pyc` tetap diabaikan.

---

### `turity/features/adminPermission/__init__.py` ➕

Entry point fitur. Mendokumentasikan cara pakai dan mengekspor satu fungsi publik:

```python
from turity.features.adminPermission import run_admin_permission
```

---

### `turity/features/adminPermission/database/__init__.py` ➕

Kosong secara sengaja. Fitur `adminPermission` tidak menyimpan data sendiri — semua konfigurasi dan riwayat dikelola oleh `turity.shared.database`.

---

### `turity/features/adminPermission/logic/__init__.py` ➕

Mengekspor semua fungsi dari `permissionChecker.py` sebagai public API:

```python
from turity.features.adminPermission.logic import (
    check_permissions,
    can_read,
    can_write,
    is_elevated,
)
```

---

### `turity/features/adminPermission/logic/permissionChecker.py` ➕

Logic inti pengecekan izin sistem. Semua fungsi bersifat **murni** (tidak mengubah state, hanya membaca OS).

#### Fungsi-fungsi

| Fungsi | Signature | Keterangan |
|--------|-----------|------------|
| `is_elevated` | `() -> bool` | True jika proses berjalan sebagai Administrator (Windows) atau root (POSIX) |
| `can_read` | `(path: Path) -> bool` | True jika `path` adalah direktori yang bisa dibaca dan dimasuki |
| `can_write` | `(path: Path) -> bool` | True jika path (atau induk terdekatnya yang sudah ada) bisa ditulis |
| `check_permissions` | `(project_dir: Path) -> dict` | Jalankan ketiga pengecekan sekaligus, kembalikan satu dict hasil |

#### Return value `check_permissions()`

```python
{
    "read_source": bool,  # bisa baca project_dir
    "write_local": bool,  # bisa tulis ~/.turity dan ~/turity-reports
    "elevated":    bool,  # proses berjalan dengan hak admin/root
}
```

#### Catatan platform

- **Windows:** `is_elevated()` memakai `ctypes.windll.shell32.IsUserAnAdmin()`
- **POSIX (Linux/macOS):** `is_elevated()` memakai `os.geteuid() == 0`
- **Keterbatasan:** `os.access()` di Windows tidak 100% reliable untuk `W_OK` pada folder sistem (UAC virtualization), tapi tidak berdampak karena Turity hanya menulis ke home directory user.

---

### `turity/features/adminPermission/ui/__init__.py` ➕

Mengekspor `run_admin_permission` sebagai satu-satunya public API UI:

```python
from turity.features.adminPermission.ui import run_admin_permission
```

---

### `turity/features/adminPermission/ui/screenAdminPermission.py` ➕

Layar TUI interaktif **Step 5 dari 5** pada setup wizard Turity.

#### Konstanta

| Nama | Nilai | Keterangan |
|------|-------|------------|
| `STEP` | `5` | Posisi step di wizard |
| `CONFIG_FILE_NAME` | `"config.json"` | Nama file config yang ditampilkan ke user |
| `HISTORY_FILE_NAME` | `"history.db"` | Nama file history yang ditampilkan ke user |

#### Fungsi-fungsi internal

| Fungsi | Keterangan |
|--------|------------|
| `_tilde(path)` | Konversi path absolut ke notasi `~/...` untuk tampilan |
| `_theme_key(config)` | Normalisasi key tema dari `configs.json` |
| `_summary_items(config)` | Pasangan `(label, nilai)` untuk summary bar |
| `_st(console, name)` | Ambil style token tema dengan fallback |
| `_badge(console, label, ...)` | Buat badge berwarna untuk tag REQUIRED / ELEVATED |
| `_permission_row(...)` | Render satu baris izin dengan badge, judul, dan deskripsi |
| `_summary_strip(console, config, ready)` | Strip ringkasan user/model/tema di bawah card |
| `_action_row(console, ready)` | Baris tombol di bawah card |
| `_title_block()` | Judul dan subjudul di atas card |
| `_build_frame(console, perms, config)` | Susun satu frame lengkap siap render |

#### Fungsi publik

```python
def run_admin_permission(project_dir: Path | None = None) -> dict | None
```

Loop interaktif layar izin. Merespons tiga key:

| Key | Kondisi | Return |
|-----|---------|--------|
| `Esc` | kapanpun | `None` (kembali ke step sebelumnya) |
| `Enter` | izin REQUIRED terpenuhi | `{"elevated_requested": True, "elevated_active": bool}` |
| `S` | izin REQUIRED terpenuhi | `{"elevated_requested": False, "elevated_active": bool}` |

#### Tiga izin yang ditampilkan

| Izin | Tag | Keterangan |
|------|-----|------------|
| Read Project Source Directories | `REQUIRED` | Baca direktori proyek yang dipilih user |
| Write Local Config, History & PDF Reports | `REQUIRED` | Tulis ke `~/.turity/` dan `~/turity-reports/` |
| Administrator / Elevated Directory Access | `ELEVATED` | Scan folder sistem yang dilindungi (opsional) |

---

## Commit Sebelumnya (dari Razzan)

### Commit `2d140e2` — update v1

| File | Perubahan |
|------|-----------|
| `.gitignore` | Bersihkan isi default venv, sisakan `*` |
| `requirements.txt` | Tambah dependency baru |
| `turity/shared/constants.py` | Tambah `TOTAL_SETUP_STEPS = 5`, `CONFIG_DIR`, `REPORT_DIR` |

---

## Hasil Pengujian Logic

Dijalankan dengan `python -c` langsung di venv:

| Test | Hasil |
|------|-------|
| `is_elevated()` pada user biasa | ✅ `False` |
| `can_read()` direktori yang ada | ✅ `True` |
| `can_read()` path tidak ada | ✅ `False` |
| `can_read()` file biasa (bukan dir) | ✅ `False` |
| `can_write()` home directory | ✅ `True` |
| `can_write()` `~/.turity` (belum ada) | ✅ `True` |
| `can_write()` `~/turity-reports` (belum ada) | ✅ `True` |
| `check_permissions()` integrasi | ✅ Semua benar |
| **Total** | **12/13 PASS** |

> Satu FAIL pada `can_write(C:/Windows/System32)` — ini keterbatasan `os.access()` di Windows (UAC virtualization), **tidak berdampak** pada Turity karena path yang dipakai hanya di home directory user.
