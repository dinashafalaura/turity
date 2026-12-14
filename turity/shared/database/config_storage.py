import copy
import json

from turity.shared.constants import MAX_FILES, SCAN_TIMEOUT_SECONDS, SEVERITIES
from turity.shared.database.common import (
    CONFIG_PATH,
    _atomic_write,
    _merge,
    _path,
)

SCHEMA_VERSION = 1

# Full default config. New keys added here are merged into older files
# automatically by load_config().
DEFAULT_CONFIG = {
    "schema_version": SCHEMA_VERSION,
    "setup_complete": False,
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

PROVIDERS = ["claude", "chatgpt", "deepseek", "gemini"]


# configs.json


def load_config(path=None):
    """Load config from ``path``, creating or upgrading it with defaults."""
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
    """Atomically write ``config`` as formatted JSON to ``path``."""
    path = _path(path, CONFIG_PATH)

    def write(file):
        json.dump(config, file, indent=2, ensure_ascii=False)
        file.write("\n")

    _atomic_write(path, write)


def update_config(changes, path=None):
    """Deep-merge ``changes`` into the stored config and persist it."""
    config = _merge(load_config(path), changes)
    save_config(config, path)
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
        if (
            not isinstance(scan.get("timeout_seconds"), int)
            or scan["timeout_seconds"] <= 0
        ):
            problems.append("scan.timeout_seconds must be a positive integer")
    return problems


def setup_required(path=None):
    """Return True until the setup wizard has completed successfully."""
    return not bool(load_config(path).get("setup_complete"))


def mark_setup_complete(path=None):
    """Persist that the setup wizard finished successfully."""
    return update_config({"setup_complete": True}, path)
