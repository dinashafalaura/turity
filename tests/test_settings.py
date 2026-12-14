"""Unit and integration tests for the Settings [?] feature."""

from __future__ import annotations

import io
import tempfile
import unittest
from pathlib import Path

from turity.features.settings import run_settings
from turity.features.settings.logic.settingsManager import (
    validate_pdf_dir,
    validate_username,
)
from turity.features.settings.ui.screenSettings import State, render
from turity.shared import database
from turity.shared.ui import theme


class SettingsTests(unittest.TestCase):
    def test_render_settings_screen_across_viewports(self) -> None:
        cfg = dict(database.DEFAULT_CONFIG)
        state = State(
            {
                "operator": "Asep",
                "severity": 2,
                "export_dir": "~/turity-reports",
                "theme": "dark",
            }
        )
        for width, height in ((100, 34), (80, 24)):
            con = theme.make_console(
                "dark", width=width, height=height, record=True, file=io.StringIO()
            )
            con.print(render(state, con), height=height)
            txt = con.export_text()
            self.assertIn("SETTINGS [?]", txt)
            self.assertIn("Asep", txt)

    def test_validate_username_and_pdf_dir(self) -> None:
        self.assertIsNone(validate_username("Asep_01"))
        self.assertIsNotNone(validate_username("   "))
        with tempfile.TemporaryDirectory() as tmpdir:
            self.assertIsNone(validate_pdf_dir(str(Path(tmpdir) / "reports")))
        self.assertIsNotNone(validate_pdf_dir(""))

    def test_run_settings_esc_discards_and_enter_saves(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            cfg_path = Path(tmpdir) / "configs.json"
            export_dir = str(Path(tmpdir) / "reports")
            cfg_init = dict(database.DEFAULT_CONFIG)
            cfg_init["pdf_export_dir"] = export_dir
            database.save_config(cfg_init, cfg_path)
            con = theme.make_console("dark", width=100, height=34, file=io.StringIO())

            # Esc closes without saving
            esc_keys = iter(["x", "\x1b"])
            res_esc = run_settings(
                console=con,
                key_reader=lambda: next(esc_keys),
                config_path=cfg_path,
            )
            self.assertIsNone(res_esc)
            self.assertEqual(database.load_config(cfg_path)["username"], "Dina")

            # Clear operator ("Dina"), type "Raka", navigate to theme, switch to Light, Enter saves
            save_keys = iter(
                [
                    "\x7f",
                    "\x7f",
                    "\x7f",
                    "\x7f",
                    *"Raka",
                    "\x1b[B",  # severity
                    "\x1b[C",  # MEDIUM -> HIGH
                    "\x1b[B",  # export_dir
                    "\x1b[B",  # theme
                    "\x1b[C",  # Dark -> Light
                    "\r",
                ]
            )
            res_save = run_settings(
                console=con,
                key_reader=lambda: next(save_keys),
                config_path=cfg_path,
            )
            self.assertIsNotNone(res_save)
            assert res_save is not None
            self.assertEqual(res_save["username"], "Raka")
            self.assertEqual(res_save["min_severity"], "HIGH")
            self.assertEqual(res_save["theme"], "Light")
            reloaded = database.load_config(cfg_path)
            self.assertEqual(reloaded["username"], "Raka")
            self.assertEqual(reloaded["theme"], "Light")


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
