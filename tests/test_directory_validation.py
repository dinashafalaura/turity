"""Unit tests for Homepage directory validation."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from turity.features.homepage.logic.directory_validation import (
    validate_directory_path,
)


class DirectoryValidationTests(unittest.TestCase):
    def test_empty_input(self) -> None:
        is_valid, path, message = validate_directory_path(" \t ")

        self.assertFalse(is_valid)
        self.assertIsNone(path)
        self.assertEqual(message, "Directory path cannot be empty.")

    def test_nonexistent_path(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            missing_path = Path(temp_dir) / "missing"
            is_valid, path, message = validate_directory_path(str(missing_path))

        self.assertFalse(is_valid)
        self.assertIsNone(path)
        self.assertEqual(message, "Directory does not exist.")

    def test_file_path(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            file_path = Path(temp_dir) / "source.py"
            file_path.write_text("", encoding="utf-8")
            is_valid, path, message = validate_directory_path(str(file_path))

        self.assertFalse(is_valid)
        self.assertIsNone(path)
        self.assertEqual(message, "Path is not a directory.")

    def test_existing_directory_and_trimmed_input(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            directory = Path(temp_dir)
            is_valid, path, message = validate_directory_path(f"  {directory}  ")

        self.assertTrue(is_valid)
        self.assertEqual(path, directory)
        self.assertEqual(message, "")


if __name__ == "__main__":
    unittest.main()
