"""Pengecekan izin sistem untuk fitur adminPermission.

Dua izin akses file dan satu status privilege yang diperiksa:
  read_source  — Turity bisa membaca direktori proyek yang dipilih user.
  write_local  — Turity bisa menulis ke CONFIG_DIR (~/.turity) dan REPORT_DIR (~/turity-reports).
  elevated     — Proses saat ini berjalan sebagai Administrator (Windows) atau root (POSIX).

Semua fungsi bersifat read-only terhadap OS (tidak mengubah state atau izin file).
"""

import os
import sys
from pathlib import Path

from turity.shared.constants import CONFIG_DIR, REPORT_DIR

# (read_source, write_local, elevated)
PermissionResult = tuple[bool, bool, bool]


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
    salah menolak direktori yang belum pernah dibuat. Menolak file biasa.
    """
    target = path
    while not target.exists() and target != target.parent:
        target = target.parent
    return target.is_dir() and os.access(target, os.W_OK)


def check_permissions(project_dir: Path) -> PermissionResult:
    """Periksa semua izin yang dibutuhkan Turity sekaligus.

    Args:
        project_dir: Direktori proyek yang akan di-scan.

    Returns:
        (read_source, write_local, elevated)
    """
    target = project_dir.resolve(strict=False)
    return (
        can_read(target),
        can_write(CONFIG_DIR) and can_write(REPORT_DIR),
        is_elevated(),
    )
