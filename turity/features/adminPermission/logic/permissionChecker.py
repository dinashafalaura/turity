"""Pengecekan izin sistem untuk fitur adminPermission.

Tiga izin yang diperiksa:
  read_source  — Turity bisa membaca direktori proyek yang dipilih user.
  write_local  — Turity bisa menulis ke CONFIG_DIR (~/.turity) dan REPORT_DIR (~/turity-reports).
  elevated     — Proses saat ini berjalan sebagai Administrator (Windows) atau root (POSIX).

Semua fungsi bersifat murni: tidak mengubah state apapun, hanya membaca OS.
"""

import os
import sys
from pathlib import Path

from turity.shared.constants import CONFIG_DIR, REPORT_DIR


def is_elevated() -> bool:
    """True bila proses berjalan sebagai Administrator (Windows) atau root (POSIX)."""
    if sys.platform == "win32":
        import ctypes
        try:
            return bool(ctypes.windll.shell32.IsUserAnAdmin())
        except Exception:
            return False
    return os.geteuid() == 0


def can_read(path: Path) -> bool:
    """True bila `path` adalah direktori yang bisa dibaca dan dimasuki."""
    return path.is_dir() and os.access(path, os.R_OK | os.X_OK)


def can_write(path: Path) -> bool:
    """True bila folder (atau induk terdekat yang sudah ada) bisa ditulis.

    Jika `path` belum ada, naik ke induk terdekat yang sudah ada agar tidak
    salah menolak direktori yang belum pernah dibuat.
    """
    target = path
    while not target.exists() and target != target.parent:
        target = target.parent
    return os.access(target, os.W_OK)


def check_permissions(project_dir: Path) -> dict:
    """Periksa semua izin yang dibutuhkan Turity sekaligus.

    Args:
        project_dir: Direktori proyek yang akan di-scan.

    Returns:
        dict dengan tiga key bool:
            {
                "read_source": bool,  # bisa baca project_dir
                "write_local": bool,  # bisa tulis CONFIG_DIR dan REPORT_DIR
                "elevated":    bool,  # proses berjalan dengan hak admin/root
            }
    """
    return {
        "read_source": can_read(project_dir),
        "write_local": can_write(CONFIG_DIR) and can_write(REPORT_DIR),
        "elevated": is_elevated(),
    }