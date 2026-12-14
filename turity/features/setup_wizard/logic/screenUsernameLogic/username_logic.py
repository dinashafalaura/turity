"""Pure sanitization, validation, and initial-state helpers for Setup 1/5 (Username)."""

from __future__ import annotations

import random
from pathlib import Path

from turity.shared import database
from turity.shared.ui.theme import load_saved_theme_key

# Daftar nama-nama default dari suku sunda dan jawa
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


# Function untuk menghasilkan angka random agar bisa menemukan nilai dari tupple nama-nama default
def random_default_username(rng: random.Random | None = None) -> str:
    chooser = rng if rng is not None else random
    return chooser.choice(SUNDANESE_JAVANESE_NAMES)


# Function yang gunanya untuk melakukan sanitasi username
def sanitize_username(raw: str | None) -> str:
    """Strip leading and trailing whitespace from a username string."""
    if raw is None:
        return ""
    return str(raw).strip()


# Function yang gunanya untuk melakukan validasi terhadap username
def validate_username(raw: str | None) -> tuple[bool, str, str]:

    cleaned = sanitize_username(raw)
    if not cleaned:
        return True, random_default_username(), ""
    if any(ord(ch) < 32 or ord(ch) == 127 or 0x80 <= ord(ch) <= 0x9F for ch in cleaned):
        return False, cleaned, "Username cannot contain control characters."
    return True, cleaned, ""


# Fucntion yang gunanya untuk menyajikan nilai awal dari data yang akan diisi oleh pengguna
def load_initial_state(
    config_path: Path | None = None,
    rng: random.Random | None = None,
) -> tuple[str, str]:
    """Load initial editable username and normalized theme key.

    If the stored username is empty or the legacy placeholder ``"Dina"``,
    selects a random Sundanese/Javanese name instead.
    """
    config = database.load_config(config_path)

    theme_key = load_saved_theme_key(config_path)

    raw_username = sanitize_username(config.get("username"))

    ok, cleaned, _ = validate_username(raw_username)
    if not ok or cleaned.lower() == "dina":
        return random_default_username(rng=rng), theme_key
    return cleaned, theme_key
