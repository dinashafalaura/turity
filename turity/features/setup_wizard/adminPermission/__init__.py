"""Fitur adminPermission — Step 5 dari 5 Setup Wizard Turity.

Menangani tampilan dan validasi perizinan akses direktori proyek
serta izin penyimpanan file laporan dan riwayat lokal.

Developer : Razzan
Step      : 5 / 5

Cara pakai:
    from turity.features.setup_wizard.adminPermission import run_admin_permission

    result = run_admin_permission(project_dir=Path("/workspace/app"))
    if result is None:
        # user menekan Esc, kembali ke step sebelumnya
        ...
    else:
        read_source, write_local, elevated = result
        # tuple returned only when ready (read_source=True, write_local=True, elevated=False)
        ...
"""

from turity.features.setup_wizard.adminPermission.ui.screenAdminPermission import (
    run_admin_permission,
)

__all__ = ["run_admin_permission"]
