"""Read and write the two shared data files.

configs.json  app settings from the setup wizard and [?] Settings
history.csv   one row per scan session, shown in [H] History

Features must go through these functions instead of opening the files
themselves, so the file format only lives in one place.

The `theme` value is owned by the theme module and is stored here as-is;
this module does not interpret or normalize it.
"""

import copy
import csv
import json
import os
import re
from datetime import datetime
from pathlib import Path

from turity.shared.constants import MAX_FILES, SCAN_TIMEOUT_SECONDS, SEVERITIES

DATABASE_DIR = Path(__file__).resolve().parent
CONFIG_PATH = DATABASE_DIR / "configs.json"
HISTORY_PATH = DATABASE_DIR / "history.csv"

SCHEMA_VERSION = 1

# Full default config. New keys added here are merged into older files
# automatically by load_config().
DEFAULT_CONFIG = {
    "schema_version": SCHEMA_VERSION,
    "username": "Dina",
    # Owned by the theme module. Kept as the current display value.
    "theme": "Dark",
    "ai_engine": "local",  # "local" or "api"
    "model": "qwen2.5-coder-0.5b",
    "api_provider": "claude",  # claude | chatgpt | deepseek | gemini
    "api_key": "",
    "min_severity": "MEDIUM",
    "pdf_export_dir": "~/turity-reports",
    "languages": {
        ".py": {"name": "Python", "enabled": True},
        ".js": {"name": "JavaScript", "enabled": True},
        ".ts": {"name": "TypeScript", "enabled": True},
        ".go": {"name": "Go", "enabled": True},
        ".java": {"name": "Java", "enabled": True},
        ".php": {"name": "PHP", "enabled": True},
        ".rb": {"name": "Ruby", "enabled": True},
        ".rs": {"name": "Rust", "enabled": True},
        ".c": {"name": "C", "enabled": False},
        ".cpp": {"name": "C++", "enabled": False},
        ".html": {"name": "HTML", "enabled": True},
        ".css": {"name": "CSS", "enabled": True},
    },
    "scan": {
        "max_files": MAX_FILES,
        "timeout_seconds": SCAN_TIMEOUT_SECONDS,
    },
}

HISTORY_COLUMNS = [
    "scan_id",           # "TR-001"
    "date",              # "2026-12-01 19:24"
    "username",
    "directory",
    "status",            # "DONE" or "ERR"
    "total_files",
    "languages",         # "Python;JavaScript" in the file, a list after reading
    "critical",
    "high",
    "medium",
    "low",
    "total_findings",
    "duration_seconds",
    "pdf_path",          # empty until the report is exported
    "note",              # error reason when status is "ERR"
]

INT_COLUMNS = [
    "total_files", "critical", "high", "medium", "low",
    "total_findings", "duration_seconds",
]

PROVIDERS = ["claude", "chatgpt", "deepseek", "gemini"]


# Paths and helpers

def _path(value, default):
    return Path(value) if value is not None else default


def _atomic_write(path, writer):
    """Write through a temporary file in the same folder, then replace."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    with open(temporary, "w", encoding="utf-8", newline="") as file:
        writer(file)
    os.replace(temporary, path)


def _merge(defaults, values):
    """Return a deep copy of `defaults` with `values` merged on top."""
    result = copy.deepcopy(defaults)
    for key, value in values.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = _merge(result[key], value)
        else:
            result[key] = value
    return result


# configs.json

def load_config(path=None):
    """Load configs.json, filling in any keys missing from an older file.

    The merged file is written back so every feature always sees the same
    complete schema.
    """
    path = _path(path, CONFIG_PATH)
    if not path.exists():
        save_config(copy.deepcopy(DEFAULT_CONFIG), path)
    with open(path, "r", encoding="utf-8") as file:
        saved = json.load(file)
    if not isinstance(saved, dict):
        raise ValueError(f"{path} must contain a JSON object")
    config = _merge(DEFAULT_CONFIG, saved)
    if config != saved:
        save_config(config, path)
    return config


def save_config(config, path=None):
    """Write the whole config back to disk."""
    path = _path(path, CONFIG_PATH)

    def write(file):
        json.dump(config, file, indent=2, ensure_ascii=False)
        file.write("\n")

    _atomic_write(path, write)


def update_config(changes):
    """Merge `changes` into the saved config and write it back.

    Nested dicts are merged recursively, so
    update_config({"languages": {".css": {"name": "CSS", "enabled": False}}})
    only replaces the .css entry and keeps the other languages.
    """
    config = _merge(load_config(), changes)
    save_config(config)
    return config


def enabled_languages(config=None):
    """{".py": "Python", ...} for the extensions the user left switched on."""
    config = config or load_config()
    result = {}
    for extension, info in config.get("languages", {}).items():
        if info.get("enabled"):
            result[extension] = info["name"]
    return result


def validate_config(config=None):
    """Return a list of human-readable problems; an empty list means valid."""
    config = config or load_config()
    problems = []
    if not isinstance(config, dict):
        return ["config must be a JSON object"]
    if config.get("ai_engine") not in ("local", "api"):
        problems.append("ai_engine must be 'local' or 'api'")
    if config.get("api_provider") not in PROVIDERS:
        problems.append(f"api_provider must be one of {PROVIDERS}")
    if config.get("min_severity") not in SEVERITIES:
        problems.append(f"min_severity must be one of {SEVERITIES}")
    if not isinstance(config.get("languages"), dict):
        problems.append("languages must be an object keyed by extension")
    scan = config.get("scan")
    if not isinstance(scan, dict):
        problems.append("scan must be an object")
    else:
        if not isinstance(scan.get("max_files"), int) or scan["max_files"] <= 0:
            problems.append("scan.max_files must be a positive integer")
        if not isinstance(scan.get("timeout_seconds"), int) or scan["timeout_seconds"] <= 0:
            problems.append("scan.timeout_seconds must be a positive integer")
    return problems


# history.csv

def _ensure_history_file(path=None):
    path = _path(path, HISTORY_PATH)
    if not path.exists() or path.stat().st_size == 0:
        def write(file):
            csv.writer(file).writerow(HISTORY_COLUMNS)

        _atomic_write(path, write)


def read_history(newest_first=True, path=None):
    """All scan records as dicts, with numbers converted to int.

    Missing columns from older files are filled with empty strings, and
    `languages` is always returned as a list.
    """
    path = _path(path, HISTORY_PATH)
    _ensure_history_file(path)
    records = []
    with open(path, "r", encoding="utf-8", newline="") as file:
        for raw in csv.DictReader(file):
            row = {
                column: (raw.get(column) or "")
                for column in HISTORY_COLUMNS
            }
            for column in INT_COLUMNS:
                try:
                    row[column] = int(row[column])
                except (TypeError, ValueError):
                    row[column] = 0
            row["languages"] = [
                name for name in str(row["languages"]).split(";") if name
            ]
            records.append(row)
    if newest_first:
        records.reverse()
    return records


def _write_history(records, path=None):
    path = _path(path, HISTORY_PATH)

    def write(file):
        writer = csv.DictWriter(file, fieldnames=HISTORY_COLUMNS)
        writer.writeheader()
        for record in records:
            row = {column: record.get(column, "") for column in HISTORY_COLUMNS}
            if not isinstance(row["languages"], str):
                row["languages"] = ";".join(sorted(row["languages"]))
            writer.writerow(row)

    _atomic_write(path, write)


def next_scan_id(path=None):
    """Next free TR-### id based on the highest id already in history."""
    highest = 0
    for record in read_history(newest_first=False, path=path):
        match = re.fullmatch(r"TR-(\d+)", str(record["scan_id"]))
        if match:
            highest = max(highest, int(match.group(1)))
    return f"TR-{highest + 1:03d}"


def append_history(record, path=None):
    """Add one scan to history.csv. Missing columns are written as empty.

    `languages` may be a list or a set; it is stored joined by ';'.
    `date` defaults to now and `scan_id` to the next free number.
    """
    path = _path(path, HISTORY_PATH)
    _ensure_history_file(path)
    row = {column: record.get(column, "") for column in HISTORY_COLUMNS}
    if not row["scan_id"]:
        row["scan_id"] = next_scan_id(path)
    if not row["date"]:
        row["date"] = datetime.now().strftime("%Y-%m-%d %H:%M")
    if not isinstance(row["languages"], str):
        row["languages"] = ";".join(sorted(row["languages"]))
    with open(path, "a", encoding="utf-8", newline="") as file:
        csv.DictWriter(file, fieldnames=HISTORY_COLUMNS).writerow(row)
    return row["scan_id"]


def find_history(scan_id, path=None):
    """Return one record by id, or None when it does not exist."""
    for record in read_history(newest_first=False, path=path):
        if record["scan_id"] == scan_id:
            return record
    return None


def set_history_pdf(scan_id, pdf_path, path=None):
    """Store the exported PDF path on an existing scan row."""
    records = read_history(newest_first=False, path=path)
    found = False
    for record in records:
        if record["scan_id"] == scan_id:
            record["pdf_path"] = str(pdf_path)
            found = True
    if found:
        _write_history(records, path)
    return found


# Database lifecycle

def ensure_database():
    """Create the folder and both files, and upgrade an older config schema."""
    DATABASE_DIR.mkdir(parents=True, exist_ok=True)
    load_config()
    _ensure_history_file()


def reset_database():
    """Restore configs.json to defaults and empty history.csv (header kept)."""
    save_config(copy.deepcopy(DEFAULT_CONFIG))
    def write(file):
        csv.writer(file).writerow(HISTORY_COLUMNS)

    _atomic_write(HISTORY_PATH, write)
