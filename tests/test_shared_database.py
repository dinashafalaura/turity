"""Unit tests for turity.shared.database."""

from __future__ import annotations

import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from turity.shared import database
from turity.shared.constants import CONFIG_DIR
from turity.shared.database import common, lifecycle


class TestSharedDatabase(unittest.TestCase):
    def test_database_dir_uses_dotfolder_config_dir(self) -> None:
        self.assertEqual(common.DATABASE_DIR, CONFIG_DIR)
        self.assertEqual(common.CONFIG_PATH, CONFIG_DIR / "configs.json")
        self.assertEqual(common.HISTORY_PATH, CONFIG_DIR / "history.csv")

    def test_atomic_write_cleans_up_tmp_on_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            target = Path(tmpdir) / "data.json"

            def failing_writer(_file) -> None:
                raise RuntimeError("boom")

            with self.assertRaises(RuntimeError):
                common._atomic_write(target, failing_writer)

            self.assertFalse(target.exists())
            self.assertFalse(target.with_name(target.name + ".tmp").exists())

    def test_load_and_update_config_with_custom_path(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            cfg_path = Path(tmpdir) / "configs.json"
            loaded = database.load_config(cfg_path)
            self.assertEqual(loaded["theme"], database.DEFAULT_CONFIG["theme"])
            self.assertTrue(cfg_path.exists())

            updated = database.update_config(
                {"username": "Asep", "scan": {"max_files": 250}},
                path=cfg_path,
            )
            self.assertEqual(updated["username"], "Asep")
            self.assertEqual(updated["scan"]["max_files"], 250)
            self.assertEqual(
                updated["scan"]["timeout_seconds"],
                database.DEFAULT_CONFIG["scan"]["timeout_seconds"],
            )

            persisted = json.loads(cfg_path.read_text(encoding="utf-8"))
            self.assertEqual(persisted["username"], "Asep")

    def test_validate_config_and_enabled_languages(self) -> None:
        valid = copy.deepcopy(database.DEFAULT_CONFIG)
        self.assertEqual(database.validate_config(valid), [])

        langs = database.enabled_languages(valid)
        self.assertIn(".py", langs)
        self.assertNotIn(".c", langs)

        broken = copy.deepcopy(valid)
        broken["ai_engine"] = "invalid"
        broken["scan"]["max_files"] = 0
        problems = database.validate_config(broken)
        self.assertEqual(len(problems), 2)

    def test_history_crud_and_pdf_update(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            hist_path = Path(tmpdir) / "history.csv"
            self.assertEqual(database.read_history(path=hist_path), [])
            self.assertEqual(database.next_scan_id(path=hist_path), "TR-001")

            scan_id = database.append_history(
                {
                    "project_path": "/tmp/app",
                    "languages": {".py", ".js"},
                    "total_findings": 3,
                    "critical": 1,
                },
                path=hist_path,
            )
            self.assertEqual(scan_id, "TR-001")
            self.assertEqual(database.next_scan_id(path=hist_path), "TR-002")

            found = database.find_history("TR-001", path=hist_path)
            self.assertIsNotNone(found)
            self.assertEqual(found["languages"], [".js", ".py"])
            self.assertEqual(found["critical"], 1)

            self.assertTrue(
                database.set_history_pdf("TR-001", "/tmp/report.pdf", path=hist_path)
            )
            self.assertFalse(
                database.set_history_pdf("TR-999", "/tmp/none.pdf", path=hist_path)
            )
            self.assertEqual(
                database.find_history("TR-001", path=hist_path)["pdf_path"],
                "/tmp/report.pdf",
            )

    def test_reset_database_restores_defaults_and_empties_history(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            cfg_path = Path(tmpdir) / "configs.json"
            hist_path = Path(tmpdir) / "history.csv"
            with (
                patch("turity.shared.database.config_storage.CONFIG_PATH", cfg_path),
                patch("turity.shared.database.history_storage.HISTORY_PATH", hist_path),
                patch("turity.shared.database.lifecycle.HISTORY_PATH", hist_path),
            ):
                database.update_config({"username": "Custom"})
                database.mark_setup_complete()
                self.assertFalse(database.setup_required())
                database.append_history({"project_path": "/tmp/app"})
                lifecycle.reset_database()

                self.assertEqual(
                    database.load_config()["username"],
                    database.DEFAULT_CONFIG["username"],
                )
                self.assertTrue(database.setup_required())
                self.assertEqual(database.read_history(), [])

    def test_setup_marker_round_trip(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "configs.json"
            self.assertTrue(database.setup_required(path))
            database.mark_setup_complete(path)
            self.assertFalse(database.setup_required(path))
            self.assertIs(database.load_config(path)["setup_complete"], True)

    def test_old_config_upgrades_setup_complete_to_false(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "configs.json"
            path.write_text(json.dumps({"username": "Asep"}), encoding="utf-8")

            loaded = database.load_config(path)
            self.assertEqual(loaded["username"], "Asep")
            self.assertIs(loaded["setup_complete"], False)
            self.assertTrue(database.setup_required(path))


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
