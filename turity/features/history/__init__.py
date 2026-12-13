"""Fitur History [H] — riwayat semua sesi scan Turity.

Menampilkan tabel seluruh scan yang pernah dilakukan, dilengkapi
perbandingan jumlah temuan dengan scan sebelumnya pada direktori yang sama.

Cara pakai:

    from turity.features.history import run_history

    result = run_history()
    if result is None:
        # user menekan Esc
        ...
    else:
        # result = dict record scan yang dipilih user
        scan_id   = result["scan_id"]
        directory = result["directory"]
        ...
"""

from turity.features.history.ui.screenHistory import run_history

__all__ = ["run_history"]
