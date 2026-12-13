"""Pure sanitization, validation, and initial-state helpers for Setup 1/5 (Username)."""

from __future__ import annotations

import random
from pathlib import Path

from turity.shared import database
from turity.shared.constants import THEMES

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


def load_initial_state(
    config_path: Path | None = None,
    rng: random.Random | None = None,
) -> tuple[str, str]:
    """Load initial editable username and normalized theme key.

    If the stored username is empty or the legacy placeholder ``"Dina"``,
    selects a random Sundanese/Javanese name instead.
    """
    config = database.load_config(config_path)

    theme_value = config.get("theme")
    theme_key = resolve_theme_key(theme_value)

    raw_username = sanitize_username(config.get("username"))

    ok, cleaned, _ = validate_username(raw_username)
    if not ok or cleaned.lower() == "dina":
        return random_default_username(rng=rng), theme_key
    return cleaned, theme_key
