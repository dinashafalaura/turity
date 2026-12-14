import copy
import os
from pathlib import Path

from turity.shared.constants import CONFIG_DIR

DATABASE_DIR = CONFIG_DIR
CONFIG_PATH = DATABASE_DIR / "configs.json"
HISTORY_PATH = DATABASE_DIR / "history.csv"


# Shared paths and helpers


def _path(value, default):
    """Return ``Path(value)`` when provided, otherwise ``default``."""
    return Path(value) if value is not None else default


def _atomic_write(path, writer):
    """Write ``path`` via a sibling ``.tmp`` file and replace atomically."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    try:
        with open(temporary, "w", encoding="utf-8", newline="") as file:
            writer(file)
        os.replace(temporary, path)
    except Exception:
        if temporary.exists():
            temporary.unlink()
        raise


def _merge(defaults, values):
    """Deep-merge ``values`` over a copy of ``defaults``."""
    result = copy.deepcopy(defaults)
    for key, value in values.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = _merge(result[key], value)
        else:
            result[key] = value
    return result
