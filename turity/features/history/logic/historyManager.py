"""Logic untuk fitur History [H] — membaca, memfilter, dan membandingkan riwayat scan.

Semua operasi disk dilakukan melalui shared.database (storage.py).
Modul ini hanya memproses data riwayat untuk kebutuhan tampilan layar History.
"""

from pathlib import Path

from turity.shared.database import read_history, find_history, set_history_pdf
from turity.shared.constants import SEVERITIES


def get_all_records() -> list[dict]:
    """Muat semua record riwayat scan dari history.csv, diurutkan terbaru dulu.

    Dipakai saat layar History pertama kali dibuka untuk mengisi tabel.
    Kembalikan list kosong (bukan error) jika belum ada riwayat sama sekali.
    """
    return read_history(newest_first=True)


def get_record_by_id(scan_id: str) -> dict | None:
    """Cari satu record berdasarkan scan_id (misal 'TR-001').

    Dipakai saat user menekan Enter untuk membuka detail hasil scan tertentu.
    Kembalikan None jika id tidak ditemukan.
    """
    return find_history(scan_id)


def format_duration(seconds: int) -> str:
    """Konversi detik ke format '03m 42s' untuk kolom DURATION di tabel.

    Contoh: 222 → '03m 42s', 0 → '00m 00s'.
    """
    seconds = max(0, int(seconds))
    return f"{seconds // 60:02d}m {seconds % 60:02d}s"


def format_vulnerabilities(record: dict) -> str:
    """Buat string ringkasan temuan seperti '18  (2C · 4H · 7M · 5L)'.

    Format ini ditampilkan di kolom VULNERABILITIES pada tabel riwayat.
    Jika status bukan DONE, kembalikan pesan error dari field 'note'.
    """
    if record.get("status") != "DONE":
        note = record.get("note") or "Unknown error"
        return f"Timeout limit ({note})" if "timeout" in note.lower() else note

    total = record.get("total_findings", 0)
    c = record.get("critical", 0)
    h = record.get("high", 0)
    m = record.get("medium", 0)
    l = record.get("low", 0)
    return f"{total}  ({c}C · {h}H · {m}M · {l}L)"


def get_pdf_status(record: dict) -> str:
    """Kembalikan label status PDF untuk kolom PDF REPORT di tabel.

    'Exported' jika sudah diekspor, '--' jika belum.
    """
    return "Exported" if record.get("pdf_path") else "--"


def get_comparison(records: list[dict], current_index: int) -> str | None:
    """Buat string perbandingan temuan antara scan saat ini dan scan sebelumnya.

    Dipakai untuk status bar bawah: 'Improved -7 issues vs Nov 28'.
    Kembalikan None jika tidak ada scan sebelumnya atau status bukan DONE.

    Args:
        records:       list semua record (terbaru dulu).
        current_index: indeks record yang sedang dipilih di tabel.
    """
    if current_index >= len(records) - 1:
        return None   # tidak ada record yang lebih lama

    current  = records[current_index]
    previous = records[current_index + 1]

    if current.get("status") != "DONE" or previous.get("status") != "DONE":
        return None

    diff = current.get("total_findings", 0) - previous.get("total_findings", 0)

    # Ambil tanggal singkat dari previous (format: '2026-11-28 16:40' → 'Nov 28')
    try:
        from datetime import datetime
        dt   = datetime.strptime(str(previous["date"])[:10], "%Y-%m-%d")
        when = dt.strftime("%b %d")
    except (ValueError, KeyError):
        when = "previous"

    if diff < 0:
        return f"Improved {diff} issues vs {when}"
    elif diff > 0:
        return f"Regressed +{diff} issues vs {when}"
    else:
        return f"No change vs {when}"


def seed_demo_records() -> None:
    """Isi history.csv dengan data demo jika file masih kosong.

    Hanya dipakai untuk pengembangan dan demo UI. Tidak dipanggil di produksi.
    Data ini mereplikasi tampilan dari desain Figma.
    """
    existing = read_history()
    if existing:
        return   # sudah ada data, tidak perlu seed

    from turity.shared.database import append_history

    demos = [
        {
            "scan_id": "TR-006", "date": "2026-12-01 19:24",
            "username": "razzan", "directory": "/workspace/ecommerce-api",
            "status": "DONE", "total_files": 142,
            "languages": ["Python", "JavaScript"],
            "critical": 2, "high": 4, "medium": 7, "low": 5,
            "total_findings": 18, "duration_seconds": 222,
            "pdf_path": "/home/razzan/turity-reports/TR-006.pdf", "note": "",
        },
        {
            "scan_id": "TR-005", "date": "2026-11-30 14:10",
            "username": "razzan", "directory": "/workspace/payment-svc",
            "status": "DONE", "total_files": 87,
            "languages": ["Go"],
            "critical": 0, "high": 1, "medium": 3, "low": 0,
            "total_findings": 4, "duration_seconds": 138,
            "pdf_path": "/home/razzan/turity-reports/TR-005.pdf", "note": "",
        },
        {
            "scan_id": "TR-004", "date": "2026-11-29 21:05",
            "username": "razzan", "directory": "/workspace/legacy-erp",
            "status": "ERR", "total_files": 0,
            "languages": [],
            "critical": 0, "high": 0, "medium": 0, "low": 0,
            "total_findings": 0, "duration_seconds": 480,
            "pdf_path": "", "note": "08:00",
        },
        {
            "scan_id": "TR-003", "date": "2026-11-28 16:40",
            "username": "razzan", "directory": "/workspace/ecommerce-api",
            "status": "DONE", "total_files": 139,
            "languages": ["Python", "JavaScript"],
            "critical": 5, "high": 6, "medium": 9, "low": 5,
            "total_findings": 25, "duration_seconds": 245,
            "pdf_path": "/home/razzan/turity-reports/TR-003.pdf", "note": "",
        },
        {
            "scan_id": "TR-002", "date": "2026-11-26 11:22",
            "username": "razzan", "directory": "/workspace/auth-gateway",
            "status": "DONE", "total_files": 54,
            "languages": ["TypeScript"],
            "critical": 0, "high": 0, "medium": 2, "low": 0,
            "total_findings": 2, "duration_seconds": 109,
            "pdf_path": "/home/razzan/turity-reports/TR-002.pdf", "note": "",
        },
        {
            "scan_id": "TR-001", "date": "2026-11-24 09:15",
            "username": "razzan", "directory": "/workspace/mobile-bff",
            "status": "DONE", "total_files": 61,
            "languages": ["TypeScript"],
            "critical": 1, "high": 2, "medium": 4, "low": 2,
            "total_findings": 9, "duration_seconds": 171,
            "pdf_path": "", "note": "",
        },
    ]

    # append dalam urutan terlama dulu agar scan_id sesuai urutan kronologis
    for record in reversed(demos):
        append_history(record)
