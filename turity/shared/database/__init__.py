"""Public data API shared by every Turity feature.

Import from here instead of opening the files directly:

    from turity.shared import database

    config = database.load_config()
    database.update_config({"min_severity": "HIGH"})
    scan_id = database.append_history({...})
    for record in database.read_history():
        ...
"""

from turity.shared.database.storage import (
    CONFIG_PATH,
    DATABASE_DIR,
    DEFAULT_CONFIG,
    HISTORY_COLUMNS,
    HISTORY_PATH,
    INT_COLUMNS,
    PROVIDERS,
    append_history,
    enabled_languages,
    ensure_database,
    find_history,
    load_config,
    next_scan_id,
    read_history,
    reset_database,
    save_config,
    set_history_pdf,
    update_config,
    validate_config,
)

__all__ = [
    "CONFIG_PATH",
    "DATABASE_DIR",
    "DEFAULT_CONFIG",
    "HISTORY_COLUMNS",
    "HISTORY_PATH",
    "INT_COLUMNS",
    "PROVIDERS",
    "append_history",
    "enabled_languages",
    "ensure_database",
    "find_history",
    "load_config",
    "next_scan_id",
    "read_history",
    "reset_database",
    "save_config",
    "set_history_pdf",
    "update_config",
    "validate_config",
]
