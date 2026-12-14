"""Validation for the directory path entered on the Homepage."""

from __future__ import annotations

from pathlib import Path

# (is_valid, path, message)
DirectoryValidationResult = tuple[bool, Path | None, str]


def validate_directory_path(directory_path: str) -> DirectoryValidationResult:
    """Trim and validate a path for an existing directory.

    Args:
        directory_path: Raw path typed by the user.

    Returns:
        ``(is_valid, path, message)``. ``path`` is ``None`` when invalid;
        ``message`` is empty when valid.
    """
    cleaned_path = directory_path.strip()
    if not cleaned_path:
        return False, None, "Directory path cannot be empty."

    path = Path(cleaned_path)
    if not path.exists():
        return False, None, "Directory does not exist."
    if not path.is_dir():
        return False, None, "Path is not a directory."

    return True, path, ""
