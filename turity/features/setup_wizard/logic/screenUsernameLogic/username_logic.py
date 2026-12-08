"""Pure sanitization, validation, and dual persistence for Setup 1/5 (Username)."""

from __future__ import annotations

import json
import os
import random
from pathlib import Path
from typing import Any

from turity.shared import database
from turity.shared.constants import THEMES

SETUP_WIZARD_DB_PATH = (
    Path(__file__).resolve().parents[2] / "database" / "setupWizard.json"
)

SUNDANESE_JAVANESE_NAMES: tuple[str, ...] = (
    "Asep",
    "Ujang",
    "Neng",
    "Euis",
    "Cecep",
    "Dedi",
    "Budi",
    "Joko",
    "Sri",
    "Siti",
    "Slamet",
    "Bagus",
    "Raka",
    "Dewi",
)


def random_default_username(rng: random.Random | None = None) -> str:
    """Return a randomly chosen Sundanese or Javanese default username."""
    chooser = rng if rng is not None else random
    return chooser.choice(SUNDANESE_JAVANESE_NAMES)


def sanitize_username(raw: str | None) -> str:
    """Strip leading and trailing whitespace from a username string."""
    if raw is None:
        return ""
    return str(raw).strip()


def validate_username(raw: str | None) -> tuple[bool, str, str]:
    """Validate and sanitize a username input.

    Returns ``(ok, cleaned_username, error_message)``.
    """
    cleaned = sanitize_username(raw)
    if not cleaned:
        return False, "", "Username cannot be empty."
    if any(
        ord(ch) < 32 or ord(ch) == 127 or 0x80 <= ord(ch) <= 0x9F
        for ch in cleaned
    ):
        return False, cleaned, "Username cannot contain control characters."
    return True, cleaned, ""


def resolve_theme_key(theme_value: str | None) -> str:
    """Normalize a stored theme display name or key into a `THEMES` key."""
    if not theme_value:
        return "dark"
    normalized = str(theme_value).strip().lower()
    if normalized in THEMES:
        return normalized
    for key, (display_name, _) in THEMES.items():
        if display_name.lower() == normalized:
            return key
    underscored = normalized.replace(" ", "_").replace("-", "_")
    if underscored in THEMES:
        return underscored
    return "dark"


def _atomic_write_json(path: Path, payload: dict[str, Any]) -> None:
    """Atomically write JSON to ``path`` using a sibling temp file + os.replace."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    try:
        with open(temporary, "w", encoding="utf-8", newline="") as handle:
            json.dump(payload, handle, indent=2, ensure_ascii=False)
            handle.write("\n")
        os.replace(temporary, path)
    except Exception:
        if temporary.exists():
            temporary.unlink()
        raise


def load_wizard_data(wizard_path: Path | None = None) -> dict[str, Any]:
    """Read ``setupWizard.json`` if present, returning an empty dict if missing."""
    target = Path(wizard_path) if wizard_path is not None else SETUP_WIZARD_DB_PATH
    if not target.exists():
        return {}
    with open(target, "r", encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError(f"{target} must contain a JSON object")
    return data


def load_initial_state(
    config_path: Path | None = None,
    wizard_path: Path | None = None,
    rng: random.Random | None = None,
) -> tuple[str, str]:
    """Load initial editable username and normalized theme key.

    If the stored username is empty or the legacy placeholder ``"Dina"``,
    selects a random Sundanese/Javanese name instead.
    """
    config = database.load_config(config_path)
    wizard_data = load_wizard_data(wizard_path)

    theme_value = config.get("theme") or wizard_data.get("theme")
    theme_key = resolve_theme_key(theme_value)

    raw_username = sanitize_username(config.get("username"))
    if not raw_username:
        raw_username = sanitize_username(wizard_data.get("username"))

    ok, cleaned, _ = validate_username(raw_username)
    if not ok or cleaned.lower() == "dina":
        return random_default_username(rng=rng), theme_key
    return cleaned, theme_key


def save_username(
    username: str | None,
    config_path: Path | None = None,
    wizard_path: Path | None = None,
) -> str:
    """Validate, sanitize, and persist ``username`` to both repo JSON stores.

    Updates ``configs.json`` via ``turity.shared.database`` and atomically
    updates ``setupWizard.json`` while preserving all other fields.
    """
    ok, cleaned, error = validate_username(username)
    if not ok:
        raise ValueError(error)

    if config_path is None:
        updated_config = database.update_config({"username": cleaned})
    else:
        target_config = Path(config_path)
        current_config = database.load_config(target_config)
        current_config["username"] = cleaned
        database.save_config(current_config, target_config)
        updated_config = current_config

    target_wizard = (
        Path(wizard_path) if wizard_path is not None else SETUP_WIZARD_DB_PATH
    )
    wizard_data = load_wizard_data(target_wizard)
    if "theme" not in wizard_data:
        wizard_data["theme"] = updated_config.get("theme", "Dark")
    wizard_data["username"] = cleaned
    _atomic_write_json(target_wizard, wizard_data)

    return cleaned
