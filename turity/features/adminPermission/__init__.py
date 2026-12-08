"""Fitur adminPermission — Step 3 dari 5 Setup Wizard Turity.

Menangani tampilan dan validasi perizinan akses direktori proyek
serta izin penyimpanan file laporan dan riwayat lokal.

Developer : Razzan
Step      : 3 / 5

Cara pakai:
    from turity.features.adminPermission import run_admin_permission

    result = run_admin_permission(project_dir=Path("/workspace/app"))
    if result is None:
        # user menekan Esc, kembali ke step sebelumnya
        ...
    else:
        # result = {"elevated_requested": bool, "elevated_active": bool}
        ...
"""

from turity.features.adminPermission.ui.screenAdminPermission import run_admin_permission

__all__ = ["run_admin_permission"]
