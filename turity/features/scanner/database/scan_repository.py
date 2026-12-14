"""Database adapter for Scanner config loading and history persistence."""

from __future__ import annotations

import copy
from pathlib import Path

from turity.features.scanner.logic.models import STATUS_DONE, ScanConfig, ScanResult
from turity.shared import database
from turity.shared.constants import MAX_FILES, SCAN_TIMEOUT_SECONDS


def _positive_int(value: object, default: int) -> int:
    if isinstance(value, int) and not isinstance(value, bool) and value > 0:
        return value
    return default


def _extract_enabled_languages(
    config: dict[str, object],
    warnings: list[str] | None = None,
) -> dict[str, str]:
    raw_langs = config.get("languages")
    default_langs = database.DEFAULT_CONFIG.get("languages", {})
    if isinstance(raw_langs, dict):
        result: dict[str, str] = {}
        for ext, info in raw_langs.items():
            if not isinstance(ext, str) or not ext:
                continue
            ext_l = ext.lower()
            if (
                isinstance(info, dict)
                and isinstance(info.get("enabled"), bool)
                and isinstance(info.get("name"), str)
                and bool(info["name"])
            ):
                if info["enabled"] is True:
                    result[ext_l] = info["name"]
            else:
                if warnings is not None:
                    warnings.append(f"Invalid language config for {ext}; using default.")
                fallback = default_langs.get(ext_l)
                if (
                    isinstance(fallback, dict)
                    and fallback.get("enabled") is True
                    and isinstance(fallback.get("name"), str)
                ):
                    result[ext_l] = fallback["name"]
        if result:
            return result
    if warnings is not None:
        warnings.append("Invalid or empty languages config; using defaults.")
    return database.enabled_languages(database.DEFAULT_CONFIG)


def load_scan_config(
    target_dir: Path,
    *,
    config_path: Path | None = None,
    warnings: list[str] | None = None,
) -> ScanConfig:
    """Load and sanitize ScanConfig from shared configs.json with safe fallbacks."""
    try:
        config = database.load_config(config_path)
        if not isinstance(config, dict):
            raise ValueError("config must be a JSON object")
    except (OSError, ValueError, TypeError) as exc:
        if warnings is not None:
            warnings.append(f"Config load failed ({exc}); using defaults.")
        config = copy.deepcopy(database.DEFAULT_CONFIG)

    enabled_langs = _extract_enabled_languages(config, warnings=warnings)

    raw_scan = config.get("scan")
    scan_cfg = raw_scan if isinstance(raw_scan, dict) else {}
    max_files = _positive_int(scan_cfg.get("max_files"), MAX_FILES)
    timeout_seconds = _positive_int(
        scan_cfg.get("timeout_seconds"), SCAN_TIMEOUT_SECONDS
    )

    raw_user = config.get("username")
    username = raw_user if isinstance(raw_user, str) else ""

    return ScanConfig(
        target_dir=Path(target_dir),
        max_files=max_files,
        timeout_seconds=timeout_seconds,
        enabled_languages=enabled_langs,
        username=username,
    )


def record_scan_history(
    result: ScanResult,
    username: str,
    *,
    history_path: Path | None = None,
) -> str | None:
    """Persist scan outcome to history.csv (best-effort; never raises OSError)."""
    if result.status == STATUS_DONE:
        note = (
            f"Capped at {result.total_files} / {result.discovered_files} files"
            if result.truncated_by_max_files
            else result.note
        )
        history_status = "DONE"
    else:
        note = result.note
        history_status = "ERR"

    record = {
        "username": username,
        "directory": result.directory_path,
        "status": history_status,
        "total_files": result.total_files,
        "languages": result.languages,
        "critical": 0,
        "high": 0,
        "medium": 0,
        "low": 0,
        "total_findings": 0,
        "duration_seconds": result.duration_seconds,
        "pdf_path": "",
        "note": note,
    }
    try:
        scan_id = database.append_history(record, path=history_path)
    except OSError as exc:
        result.warnings.append(f"History write skipped: {exc}")
        return None
    result.scan_id = scan_id
    return scan_id
