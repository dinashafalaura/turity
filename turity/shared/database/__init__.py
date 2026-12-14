"""Public data API shared by every Turity feature.

Import from here instead of opening the files directly:

    from turity.shared import database

    config = database.load_config()
    database.update_config({"min_severity": "HIGH"})
    scan_id = database.append_history({...})
    for record in database.read_history():
        ...
"""

from turity.shared.database.common import (
    CONFIG_PATH,
    DATABASE_DIR,
    HISTORY_PATH,
)
from turity.shared.database.config_storage import (
    DEFAULT_CONFIG,
    PROVIDERS,
    enabled_languages,
    load_config,
    mark_setup_complete,
    save_config,
    setup_required,
    update_config,
    validate_config,
)
from turity.shared.database.history_storage import (
    HISTORY_COLUMNS,
    INT_COLUMNS,
    append_history,
    find_history,
    next_scan_id,
    read_history,
    set_history_pdf,
)
from turity.shared.database.lifecycle import ensure_database, reset_database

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
    "mark_setup_complete",
    "next_scan_id",
    "read_history",
    "reset_database",
    "save_config",
    "set_history_pdf",
    "setup_required",
    "update_config",
    "validate_config",
]
