import copy
import os
from pathlib import Path

# Menyimpan konfigurasi letak file database dan direktori induk
DATABASE_DIR = Path(__file__).resolve().parent

# Menyimpan konfigurasi letak database disimpan
CONFIG_PATH = DATABASE_DIR / "configs.json"
HISTORY_PATH = DATABASE_DIR / "history.csv"


# Paths and helpers


# Untuk menormalisasi atau menentukan nilai awal
def _path(value, default):
    return Path(value) if value is not None else default


# Untuk menciptakan direktori sementara untuk menjaga keamanan nilai di dalamnya
def _atomic_write(path, writer):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    with open(temporary, "w", encoding="utf-8", newline="") as file:
        writer(file)
    os.replace(temporary, path)


# Fungsi untuk menyatukan nilai terbaru dengan data awal
def _merge(defaults, values):
    result = copy.deepcopy(defaults)
    for key, value in values.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = _merge(result[key], value)
        else:
            result[key] = value
    return result
