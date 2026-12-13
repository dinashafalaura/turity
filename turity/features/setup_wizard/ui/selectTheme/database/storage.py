from turity.shared import database as shared_database


# A function to save the selected theme
def save_theme(theme_name):
    """Persist the selected theme in the shared application config."""
    return shared_database.update_config({"theme": theme_name})
