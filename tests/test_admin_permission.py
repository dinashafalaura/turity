"""Unit tests for Setup 5/5 (adminPermission logic and screen)."""

from __future__ import annotations

import copy
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from turity.features.setup_wizard.adminPermission import run_admin_permission
from turity.features.setup_wizard.adminPermission.ui.screenAdminPermission import (
    HERO_TITLE,
    build_admin_permission_screen,
)
from turity.features.setup_wizard.logic.adminPermissionLogic import (
    can_read,
    can_write,
    check_permissions,
)
from turity.shared.database import DEFAULT_CONFIG
from turity.shared.ui import theme


class TestAdminPermission(unittest.TestCase):
    def test_can_read_and_can_write_and_check_permissions(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            missing_child = root / "nested" / "new_dir"
            regular_file = root / "plain_file.txt"
            regular_file.write_text("x", encoding="utf-8")

            self.assertTrue(can_read(root))
            self.assertFalse(can_read(root / "nonexistent"))
            self.assertTrue(can_write(missing_child))
            self.assertFalse(can_write(regular_file))
            self.assertFalse(can_write(regular_file / "child"))

            with (
                patch(
                    "turity.features.setup_wizard.logic.adminPermissionLogic.permissionChecker.CONFIG_DIR",
                    root / ".turity",
                ),
                patch(
                    "turity.features.setup_wizard.logic.adminPermissionLogic.permissionChecker.REPORT_DIR",
                    root / "turity-reports",
                ),
            ):
                perms = check_permissions(root)
                self.assertIsInstance(perms, tuple)
                self.assertEqual(len(perms), 3)
                read_source, write_local, elevated = perms
                self.assertTrue(read_source)
                self.assertTrue(write_local)
                self.assertIsInstance(elevated, bool)

    def test_build_screen_ready_blocked_and_elevated_states(self) -> None:
        self.assertEqual(HERO_TITLE, "WHAT WE'LL DO")
        config = copy.deepcopy(DEFAULT_CONFIG)
        config["username"] = "Asep"
        config["theme"] = "Dark"
        target_dir = Path("/tmp/turity-target")

        for width, height in ((100, 34), (80, 24)):
            con = theme.make_console(
                "dark", width=width, height=height, record=True, file=io.StringIO()
            )
            frame = build_admin_permission_screen(
                (True, True, False),
                config,
                target_dir,
                width=width,
                height=height,
            )
            con.print(frame, height=height)
            text = con.export_text()
            self.assertIn("ACCESS CHECK SCOPE", text)
            self.assertIn("/tmp/turity-target", text)
            self.assertIn("configs.json", text)
            self.assertIn("history.csv", text)
            self.assertIn("[READY]", text)
            self.assertIn("Asep", text)
            self.assertNotIn("FILE ACCESS CHECK", text)
            if height <= 24:
                self.assertIn("WHAT WE'LL DO", text)
            for forbidden in ("UAC", "sudo prompt", "Grant Admin", "Standard Mode"):
                self.assertNotIn(forbidden, text)

        blocked_con = theme.make_console(
            "dark", width=100, height=34, record=True, file=io.StringIO()
        )
        blocked_frame = build_admin_permission_screen(
            (False, True, False),
            config,
            target_dir,
            width=100,
            height=34,
        )
        blocked_con.print(blocked_frame, height=34)
        blocked_text = blocked_con.export_text()
        self.assertIn("PERMISSION DENIED", blocked_text)
        self.assertIn("[BLOCKED]", blocked_text)

        elevated_con = theme.make_console(
            "dark", width=100, height=34, record=True, file=io.StringIO()
        )
        elevated_frame = build_admin_permission_screen(
            (True, True, True),
            config,
            target_dir,
            width=100,
            height=34,
        )
        elevated_con.print(elevated_frame, height=34)
        elevated_text = elevated_con.export_text()
        self.assertIn("ELEVATED SESSION", elevated_text)
        self.assertIn("[BLOCKED]", elevated_text)
        self.assertNotIn("PERMISSION DENIED", elevated_text)

    def test_run_admin_permission_enter_esc_blocked_and_elevated(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            cfg_path = Path(tmpdir) / "configs.json"
            cfg_path.write_text(json.dumps(DEFAULT_CONFIG), encoding="utf-8")

            ready_perms = (True, True, False)
            blocked_perms = (False, True, False)
            elevated_perms = (True, True, True)

            with (
                patch(
                    "turity.features.setup_wizard.adminPermission.ui.screenAdminPermission.check_permissions",
                    return_value=ready_perms,
                ),
                patch(
                    "turity.features.setup_wizard.adminPermission.ui.screenAdminPermission.layout.show"
                ),
            ):
                con = theme.make_console("dark", width=100, height=34, file=io.StringIO())
                res_enter = run_admin_permission(
                    Path(tmpdir),
                    console=con,
                    config_path=cfg_path,
                    key_reader=lambda: "\r",
                )
                self.assertIsNotNone(res_enter)
                read_source, write_local, elevated = res_enter
                self.assertTrue(read_source)
                self.assertTrue(write_local)
                self.assertFalse(elevated)

                res_esc = run_admin_permission(
                    Path(tmpdir),
                    console=con,
                    config_path=cfg_path,
                    key_reader=lambda: "\x1b",
                )
                self.assertIsNone(res_esc)

            # Blocked state: Enter and "s" do not return; only Esc exits with None
            blocked_keys = iter(["\r", "s", "\x1b"])
            with (
                patch(
                    "turity.features.setup_wizard.adminPermission.ui.screenAdminPermission.check_permissions",
                    return_value=blocked_perms,
                ),
                patch(
                    "turity.features.setup_wizard.adminPermission.ui.screenAdminPermission.layout.show"
                ),
            ):
                con = theme.make_console("dark", width=100, height=34, file=io.StringIO())
                res_blocked = run_admin_permission(
                    Path(tmpdir),
                    console=con,
                    config_path=cfg_path,
                    key_reader=lambda: next(blocked_keys),
                )
                self.assertIsNone(res_blocked)

            # Elevated state: Enter does not return; banner renders; Esc exits with None
            elevated_keys = iter(["\r", "\x1b"])
            with (
                patch(
                    "turity.features.setup_wizard.adminPermission.ui.screenAdminPermission.check_permissions",
                    return_value=elevated_perms,
                ),
                patch(
                    "turity.features.setup_wizard.adminPermission.ui.screenAdminPermission.layout.show"
                ) as show_mock,
            ):
                con = theme.make_console(
                    "dark", width=100, height=34, record=True, file=io.StringIO()
                )
                res_elevated = run_admin_permission(
                    Path(tmpdir),
                    console=con,
                    config_path=cfg_path,
                    key_reader=lambda: next(elevated_keys),
                )
                self.assertIsNone(res_elevated)
                self.assertEqual(show_mock.call_count, 2)
                rendered_frame = show_mock.call_args_list[0].args[1]
                con.print(rendered_frame, height=34)
                self.assertIn("ELEVATED SESSION", con.export_text())


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
