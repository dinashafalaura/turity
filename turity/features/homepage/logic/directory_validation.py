"""Validation for the directory path entered on the Homepage."""

from pathlib import Path
from typing import NamedTuple, Optional


class DirectoryValidationResult(NamedTuple):
    is_valid: bool
    path: Optional[Path]
    message: str


def validate_directory_path(directory_path: str) -> DirectoryValidationResult:
    """Trim and validate a path for an existing directory."""
    cleaned_path = directory_path.strip()
    if not cleaned_path:
        return DirectoryValidationResult(
            False, None, "Directory path cannot be empty."
        )

    path = Path(cleaned_path)
    if not path.exists():
        return DirectoryValidationResult(
            False, None, "Directory does not exist."
        )
    if not path.is_dir():
        return DirectoryValidationResult(
            False, None, "Path is not a directory."
        )

    return DirectoryValidationResult(True, path, "")
