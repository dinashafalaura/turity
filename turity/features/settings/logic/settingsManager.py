"""Logic untuk fitur Settings — membaca, memvalidasi, dan menyimpan perubahan konfigurasi.

Semua operasi disk dilakukan melalui shared.database (storage.py) agar format
file hanya ada di satu tempat. Modul ini hanya bertugas memproses data sebelum
dan sesudah masuk ke storage.
"""

from pathlib import Path

from turity.shared.constants import REPORT_DIR, SEVERITIES, THEMES
from turity.shared.database import load_config, update_config


# ---------------------------------------------------------------------------
# Baca konfigurasi
# ---------------------------------------------------------------------------

def get_current_settings() -> dict:
    """Muat konfigurasi lengkap dari configs.json dan kembalikan sebagai dict.

    Dipakai oleh layar Settings saat pertama kali dibuka untuk mengisi
    nilai awal setiap field (username, min_severity, pdf_export_dir, theme).
    Kunci yang belum ada di file lama akan diisi otomatis oleh load_config().
    """
    return load_config()


def get_theme_index(config: dict) -> int:
    """Kembalikan indeks tema aktif di dalam urutan THEMES.

    Dipakai untuk menentukan kolom mana yang ter-highlight pada baris pilihan
    tema di UI. Jika nilai tema di config tidak dikenali, kembalikan 0 (Dark).

    Args:
        config: dict konfigurasi dari get_current_settings().

    Returns:
        int indeks (0–3) tema yang sedang aktif.
    """
    theme_key = str(config.get("theme", "dark")).lower().replace(" ", "_")
    keys = list(THEMES.keys())
    return keys.index(theme_key) if theme_key in keys else 0


def get_severity_index(config: dict) -> int:
    """Kembalikan indeks min_severity di dalam urutan SEVERITIES.

    SEVERITIES diurutkan dari tinggi ke rendah (CRITICAL → LOW), tetapi
    di UI ditampilkan dari rendah ke tinggi (LOW → CRITICAL) agar label
    bernomor 1–4 terasa natural. Fungsi ini sudah memperhitungkan pembalikan
    tersebut.

    Args:
        config: dict konfigurasi dari get_current_settings().

    Returns:
        int indeks (0–3) di dalam urutan LOW, MEDIUM, HIGH, CRITICAL.
    """
    severity = str(config.get("min_severity", "MEDIUM")).upper()
    ordered = list(reversed(SEVERITIES))   # LOW, MEDIUM, HIGH, CRITICAL
    return ordered.index(severity) if severity in ordered else 1


# ---------------------------------------------------------------------------
# Validasi input sebelum disimpan
# ---------------------------------------------------------------------------

def validate_username(value: str) -> str | None:
    """Periksa nilai username sebelum disimpan.

    Username hanya boleh berisi huruf, angka, titik, dan tanda hubung.
    Spasi di awal/akhir dihapus otomatis (.strip()) sesuai spesifikasi Figma.

    Args:
        value: string yang diketik user di input field.

    Returns:
        Pesan error sebagai string jika tidak valid, atau None jika valid.
    """
    cleaned = value.strip()
    if not cleaned:
        return "Username tidak boleh kosong."
    if len(cleaned) > 32:
        return "Username maksimal 32 karakter."
    allowed = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.-_")
    invalid = [c for c in cleaned if c not in allowed]
    if invalid:
        return f"Karakter tidak valid: {' '.join(set(invalid))}"
    return None


def validate_pdf_dir(value: str) -> str | None:
    """Periksa nilai direktori ekspor PDF sebelum disimpan.

    Mendukung notasi tilde (~) yang akan dikonversi ke home directory.
    Direktori tidak harus sudah ada (akan dibuat saat ekspor pertama kali),
    tetapi parent-nya harus bisa ditulis.

    Args:
        value: string path yang diketik user di input field.

    Returns:
        Pesan error sebagai string jika tidak valid, atau None jika valid.
    """
    cleaned = value.strip()
    if not cleaned:
        return "Direktori tidak boleh kosong."
    try:
        resolved = Path(cleaned.replace("~", str(Path.home())))
        # Naik ke parent terdekat yang ada untuk cek writability
        target = resolved
        while not target.exists() and target != target.parent:
            target = target.parent
        import os
        if not os.access(target, os.W_OK):
            return f"Tidak punya izin tulis ke: {target}"
    except Exception as exc:
        return f"Path tidak valid: {exc}"
    return None


# ---------------------------------------------------------------------------
# Simpan perubahan
# ---------------------------------------------------------------------------

def save_settings(changes: dict, config_path: Path | None = None) -> dict:
    """Gabungkan perubahan ke dalam konfigurasi dan tulis ke disk.

    Hanya key yang ada di dalam `changes` yang diubah; key lain dibiarkan
    seperti semula. Memanggil update_config() dari shared.database sehingga
    penggabungan dict bersarang (nested) ditangani di satu tempat.

    Args:
        changes: dict berisi key-value yang ingin diperbarui, misalnya:
                 {"username": "razzan", "min_severity": "HIGH"}

    Returns:
        dict konfigurasi lengkap setelah perubahan disimpan.
    """
    # Bersihkan username jika ada
    if "username" in changes:
        changes["username"] = changes["username"].strip()

    # Pastikan pdf_export_dir memakai tilde agar portabel antar mesin
    if "pdf_export_dir" in changes:
        raw = changes["pdf_export_dir"].strip()
        try:
            resolved = Path(raw.replace("~", str(Path.home())))
            changes["pdf_export_dir"] = "~/" + resolved.relative_to(Path.home()).as_posix()
        except ValueError:
            changes["pdf_export_dir"] = raw   # path di luar home, simpan apa adanya

    return update_config(changes, path=config_path)


def build_changes(username: str, severity_index: int, pdf_dir: str, theme_index: int) -> dict:
    """Buat dict perubahan dari nilai-nilai yang dikumpulkan layar Settings.

    Memisahkan logika "kumpulkan input" dari logika "simpan", sehingga layar
    UI tidak perlu tahu nama key di configs.json.

    Args:
        username:       string yang diketik user di field Operator Identity.
        severity_index: indeks (0–3) di urutan LOW, MEDIUM, HIGH, CRITICAL.
        pdf_dir:        string path direktori ekspor PDF.
        theme_index:    indeks (0–3) di dalam urutan THEMES.keys().

    Returns:
        dict siap dikirim ke save_settings().
    """
    ordered_severities = list(reversed(SEVERITIES))   # LOW, MEDIUM, HIGH, CRITICAL
    theme_keys = list(THEMES.keys())

    return {
        "username":       username.strip(),
        "min_severity":   ordered_severities[severity_index],
        "pdf_export_dir": pdf_dir.strip(),
        "theme":          THEMES[theme_keys[theme_index]][0],  # simpan display name
    }
