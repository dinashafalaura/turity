"""Render and interactive tests for Setup 5/5 — Admin & File Permission (00e)."""

from __future__ import annotations

import io
import unittest
from pathlib import Path
from unittest.mock import patch

from rich.cells import cell_len
from rich.console import Console

from turity.features import adminPermission
from turity.features.adminPermission.ui import screenAdminPermission
from turity.shared.ui import theme
from turity.shared.ui.doto import doto_lines


SAMPLE_CONFIG = {
    "username": "luthfi.dev",
    "model": "qwen2.5-coder-0.5b",
    "api_provider": "claude",
    "theme": "Dark",
}


class TestAdminPermissionMetadataAndRender(unittest.TestCase):
    def test_package_docstring_states_step_5_of_5(self) -> None:
        doc = adminPermission.__doc__ or ""
        self.assertIn("Step 5 dari 5", doc)
        self.assertIn("Step      : 5 / 5", doc)
        self.assertNotIn("Step 3 dari 5", doc)
        self.assertNotIn("Step      : 3 / 5", doc)

    def _render(
        self,
        perms: dict,
        *,
        theme_key: str = "dark",
        width: int = 100,
        height: int = 34,
    ) -> tuple[str, str]:
        cfg = dict(SAMPLE_CONFIG)
        cfg["theme"] = "Light" if theme_key == "light" else "Dark"
        console = theme.make_console(
            theme_key,
            width=width,
            height=height,
            record=True,
            color_system="truecolor",
            file=io.StringIO(),
        )
        frame = screenAdminPermission.build_admin_permission_screen(
            perms,
            cfg,
            width=width,
            height=height,
        )
        console.print(frame, height=height)
        return console.export_text(clear=False), console.export_html(inline_styles=True)

    def test_ready_and_blocked_renders_at_100x34_and_80x24_dark_and_light(self) -> None:
        perms_ready = {"read_source": True, "write_local": True, "elevated": False}
        perms_blocked = {"read_source": False, "write_local": True, "elevated": False}

        for theme_key in ("dark", "light"):
            for width, height in ((100, 34), (80, 24)):
                for ready, perms in ((True, perms_ready), (False, perms_blocked)):
                    text, html = self._render(
                        perms,
                        theme_key=theme_key,
                        width=width,
                        height=height,
                    )
                    lines = text.splitlines()
                    self.assertEqual(len(lines), height)
                    self.assertTrue(all(cell_len(line) <= width for line in lines))

                    if width == 100:
                        for row in doto_lines(screenAdminPermission.HERO_TITLE, max_width=width - 4):
                            self.assertIn(row.strip(), text)
                        self.assertIn("Read-only on source files.", text)
                    else:
                        self.assertIn(screenAdminPermission.HERO_TITLE, text)

                    for expected in (
                        "FIRST-TIME SETUP  ·  STEP 5 / 5",
                        "■ TURITY · v1.0",
                        "SYSTEM PERMISSION SCOPE",
                        "Windows UAC / POSIX sudo prompt",
                        "REQUIRED",
                        "ELEVATED",
                        "Read Project Source Directories",
                        "Write Local Config, History & PDF Reports",
                        "Administrator / Elevated Directory Access",
                        "SUMMARY:",
                        "luthfi.dev",
                        "[READY]" if ready else "[BLOCKED]",
                        "Standard Mode  [S]",
                        "Allow Admin & Finish  [Enter]",
                        "Esc Back",
                    ):
                        self.assertIn(
                            expected,
                            text,
                            f"Missing {expected!r} in {theme_key} {width}x{height} ready={ready}",
                        )

                    if height >= 34:
                        # Open Decision #2 filenames (displayed in descriptions on 100x34)
                        self.assertIn("configs.json", text)
                        self.assertIn("history.csv", text)
                        self.assertNotIn("history.db", text)

                    if not ready:
                        self.assertIn("PERMISSION DENIED", text)

                    if theme_key == "dark":
                        expected_hex = ["#121212", "#222224", "#ff0000", "#082f49", "#271c04"]
                        if height >= 34:
                            expected_hex.append("#141416")
                        for hex_color in expected_hex:
                            self.assertIn(hex_color, html.lower())
                    else:
                        for hex_color in ("#f4f4f5", "#ffffff", "#e4e4e7", "#0369a1"):
                            self.assertIn(hex_color, html.lower())


class TestAdminPermissionInteractive(unittest.TestCase):
    def test_enter_and_s_and_esc_when_ready(self) -> None:
        perms_ready = {"read_source": True, "write_local": True, "elevated": True}
        with (
            patch("turity.features.adminPermission.ui.screenAdminPermission.load_config", return_value=SAMPLE_CONFIG),
            patch("turity.features.adminPermission.ui.screenAdminPermission.check_permissions", return_value=perms_ready),
            patch("turity.features.adminPermission.ui.screenAdminPermission.layout.show"),
        ):
            con = Console(width=100, height=34, record=True, file=io.StringIO())
            res_enter = screenAdminPermission.run_admin_permission(
                Path("."),
                console=con,
                key_reader=lambda: "\r",
            )
            self.assertEqual(res_enter, {"elevated_requested": True, "elevated_active": True})

            res_std = screenAdminPermission.run_admin_permission(
                Path("."),
                console=con,
                key_reader=lambda: "S",
            )
            self.assertEqual(res_std, {"elevated_requested": False, "elevated_active": True})

            res_esc = screenAdminPermission.run_admin_permission(
                Path("."),
                console=con,
                key_reader=lambda: "\x1b",
            )
            self.assertIsNone(res_esc)

    def test_blocked_state_ignores_enter_and_s_until_esc(self) -> None:
        perms_blocked = {"read_source": False, "write_local": True, "elevated": False}
        pressed = iter(["\r", "s", "\x1b"])
        con = Console(width=100, height=34, record=True, file=io.StringIO())
        with (
            patch("turity.features.adminPermission.ui.screenAdminPermission.load_config", return_value=SAMPLE_CONFIG),
            patch("turity.features.adminPermission.ui.screenAdminPermission.check_permissions", return_value=perms_blocked),
        ):
            res = screenAdminPermission.run_admin_permission(
                Path("."),
                console=con,
                key_reader=lambda: next(pressed),
            )
        self.assertIsNone(res)
        rendered = con.export_text()
        self.assertIn("PERMISSION DENIED", rendered)
        self.assertIn("[BLOCKED]", rendered)

    def test_ctrl_c_and_eof_return_none_cleanly(self) -> None:
        perms_ready = {"read_source": True, "write_local": True, "elevated": False}
        con = Console(width=100, height=34, record=True, file=io.StringIO())
        with (
            patch("turity.features.adminPermission.ui.screenAdminPermission.load_config", return_value=SAMPLE_CONFIG),
            patch("turity.features.adminPermission.ui.screenAdminPermission.check_permissions", return_value=perms_ready),
            patch("turity.features.adminPermission.ui.screenAdminPermission.layout.show"),
        ):
            self.assertIsNone(
                screenAdminPermission.run_admin_permission(
                    Path("."),
                    console=con,
                    key_reader=lambda: "\x03",
                )
            )
            self.assertIsNone(
                screenAdminPermission.run_admin_permission(
                    Path("."),
                    console=con,
                    key_reader=lambda: (_ for _ in ()).throw(EOFError()),
                )
            )


if __name__ == "__main__":
    unittest.main()
