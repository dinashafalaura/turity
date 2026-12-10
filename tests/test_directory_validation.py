import tempfile
import unittest
from pathlib import Path

from turity.features.homepage.logic.directory_validation import (
    DirectoryValidationResult,
    validate_directory_path,
)


class DirectoryValidationTests(unittest.TestCase):
    def test_empty_input(self):
        result = validate_directory_path(" \t ")

        self.assertIsInstance(result, DirectoryValidationResult)
        self.assertFalse(result.is_valid)
        self.assertIsNone(result.path)
        self.assertEqual(result.message, "Directory path cannot be empty.")

    def test_nonexistent_path(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            missing_path = Path(temp_dir) / "missing"
            result = validate_directory_path(str(missing_path))

        self.assertFalse(result.is_valid)
        self.assertIsNone(result.path)
        self.assertEqual(result.message, "Directory does not exist.")

    def test_file_path(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            file_path = Path(temp_dir) / "source.py"
            file_path.write_text("", encoding="utf-8")
            result = validate_directory_path(str(file_path))

        self.assertFalse(result.is_valid)
        self.assertIsNone(result.path)
        self.assertEqual(result.message, "Path is not a directory.")

    def test_existing_directory_and_trimmed_input(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            directory = Path(temp_dir)
            result = validate_directory_path(f"  {directory}  ")

        self.assertTrue(result.is_valid)
        self.assertEqual(result.path, directory)
        self.assertEqual(result.message, "")


if __name__ == "__main__":
    unittest.main()
