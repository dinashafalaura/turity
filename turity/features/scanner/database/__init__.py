"""Database repository exports for the Scanning feature."""

from turity.features.scanner.database.scan_repository import (
    load_scan_config,
    record_scan_history,
)

__all__ = ["load_scan_config", "record_scan_history"]
