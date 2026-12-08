"""Read and write the selected theme through the shared application config."""

from turity.shared import database as shared_database


def load_theme():
    """Return the saved theme display name."""
    config = shared_database.load_config()
    return config.get("theme", "Dark")


def save_theme(theme_name):
    """Persist the selected theme in the shared application config."""
    return shared_database.update_config({"theme": theme_name})
