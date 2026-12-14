import copy

from turity.shared.database.common import DATABASE_DIR, HISTORY_PATH
from turity.shared.database.config_storage import (
    DEFAULT_CONFIG,
    load_config,
    save_config,
)
from turity.shared.database.history_storage import (
    _ensure_history_file,
    _write_history,
)

# Database lifecycle


def ensure_database():
    """Create the folder and both files, and upgrade an older config schema."""
    DATABASE_DIR.mkdir(parents=True, exist_ok=True)
    load_config()
    _ensure_history_file()


def reset_database():
    """Restore configs.json to defaults and empty history.csv (header kept)."""
    save_config(copy.deepcopy(DEFAULT_CONFIG))
    _write_history([], HISTORY_PATH)
