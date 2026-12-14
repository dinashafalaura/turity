"""Homepage status information sourced from the shared configuration."""

from __future__ import annotations

from turity.shared import database


def get_system_status() -> dict[str, object]:
    """Return configuration and validation status for the Homepage UI.

    Returns:
        Mapping of display status fields loaded from shared config, using
        ``None`` when a setting or section is unavailable.
    """
    config = database.load_config()
    config_errors = database.validate_config(config)

    languages = config.get("languages")
    active_language_count = None
    if isinstance(languages, dict):
        active_language_count = len(database.enabled_languages(config))

    scan_config = config.get("scan")
    if isinstance(scan_config, dict):
        max_files = scan_config.get("max_files")
        timeout_seconds = scan_config.get("timeout_seconds")
    else:
        max_files = None
        timeout_seconds = None

    return {
        "username": config.get("username"),
        "ai_engine": config.get("ai_engine"),
        "ai_model": config.get("model"),
        "active_language_count": active_language_count,
        "max_files": max_files,
        "timeout_seconds": timeout_seconds,
        "is_config_valid": not config_errors,
        "config_errors": config_errors,
    }
