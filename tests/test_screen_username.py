"""Unit, rendering, persistence, and E2E tests for Setup 1/5 — Input Username."""

from __future__ import annotations

import copy
import fcntl
import io
import json
import os
import pty
import random
import select
import subprocess
import sys
import tempfile
import termios
import unittest
from pathlib import Path
from unittest.mock import patch

from rich.cells import cell_len
from rich.console import Console

from turity.features.setup_wizard.ui.screenUsernameInput.logic.screenUsernameLogic.username_logic import (
    SUNDANESE_JAVANESE_NAMES,
    load_initial_state,
    random_default_username,
    resolve_theme_key,
    sanitize_username,
    save_username,
    validate_username,
)
from turity.features.setup_wizard.ui.screenUsernameInput.screenUsername import (
    BOTTOM_BAR_LEFT,
    CARD_FOOTER_NOTE,
    HERO_SUBTITLE,
    HERO_TITLE,
    INPUT_HINT,
    INPUT_LABEL,
    TOP_BAR_LEFT,
    build_screen,
    run_screen_username,
)
from turity.shared.database import DEFAULT_CONFIG
from turity.shared.fonts import (
    FONT_FILES,
    check_bundled_fonts,
    get_font_path,
    install_user_fonts,
    main as fonts_cli_main,
)
from turity.shared.ui import components
from turity.shared.ui.doto import doto_lines, resolve_doto_mode
from turity.shared.ui.layout import WIZARD_FOOTER_RIGHT
from turity.shared.ui.theme import make_console


class TempDatabaseMixin:
    """Create isolated temporary copies of configs.json and setupWizard.json."""

    def make_temp_dbs(
        self,
        *,
        config_username: str = "Dina",
        wizard_username: str = "Dina",
        theme: str = "Dark",
    ) -> tuple[tempfile.TemporaryDirectory[str], Path, Path]:
        tmpdir = tempfile.TemporaryDirectory()
        root = Path(tmpdir.name)
        config_path = root / "configs.json"
        wizard_path = root / "setupWizard.json"

        config_payload = copy.deepcopy(DEFAULT_CONFIG)
        config_payload["username"] = config_username
        config_payload["theme"] = theme
        config_path.write_text(json.dumps(config_payload, indent=2), encoding="utf-8")

        wizard_payload = {"username": wizard_username, "theme": theme, "extra": 42}
        wizard_path.write_text(json.dumps(wizard_payload, indent=2), encoding="utf-8")
        return tmpdir, config_path, wizard_path


class TestUsernameLogic(TempDatabaseMixin, unittest.TestCase):
    def test_random_default_username_uses_sundanese_javanese_pool_not_dina(self) -> None:
        rng = random.Random(12345)
        picks = {random_default_username(rng=rng) for _ in range(40)}
        self.assertTrue(picks.issubset(set(SUNDANESE_JAVANESE_NAMES)))
        self.assertNotIn("Dina", picks)
        self.assertGreater(len(picks), 1)

    def test_load_initial_state_replaces_dina_or_empty_with_sundanese_javanese(self) -> None:
        for legacy in ("Dina", "dina", "", "   "):
            tmpdir, cfg, wiz = self.make_temp_dbs(
                config_username=legacy,
                wizard_username=legacy,
                theme="Dark",
            )
            with tmpdir:
                username, theme_key = load_initial_state(
                    config_path=cfg,
                    wizard_path=wiz,
                    rng=random.Random(7),
                )
                self.assertIn(username, SUNDANESE_JAVANESE_NAMES)
                self.assertNotEqual(username.lower(), "dina")
                self.assertEqual(theme_key, "dark")

    def test_load_initial_state_whitespace_in_config_falls_back_to_wizard(self) -> None:
        tmpdir, cfg, wiz = self.make_temp_dbs(
            config_username="   ",
            wizard_username="Joko",
            theme="Dark",
        )
        with tmpdir:
            username, theme_key = load_initial_state(config_path=cfg, wizard_path=wiz)
            self.assertEqual(username, "Joko")
            self.assertEqual(theme_key, "dark")

    def test_load_initial_state_preserves_valid_existing_username(self) -> None:
        tmpdir, cfg, wiz = self.make_temp_dbs(
            config_username="Budi",
            wizard_username="Budi",
            theme="Light",
        )
        with tmpdir:
            username, theme_key = load_initial_state(config_path=cfg, wizard_path=wiz)
            self.assertEqual(username, "Budi")
            self.assertEqual(theme_key, "light")

    def test_resolve_theme_key_maps_display_names_and_fallbacks(self) -> None:
        self.assertEqual(resolve_theme_key("Dark"), "dark")
        self.assertEqual(resolve_theme_key("Light"), "light")
        self.assertEqual(resolve_theme_key("Dark Inverted"), "dark_inverted")
        self.assertEqual(resolve_theme_key("Light Inverted"), "light_inverted")
        self.assertEqual(resolve_theme_key("unknown"), "dark")
        self.assertEqual(resolve_theme_key(None), "dark")

    def test_sanitize_and_validate_username(self) -> None:
        self.assertEqual(sanitize_username("  Asep  "), "Asep")
        self.assertEqual(sanitize_username(None), "")

        for valid_raw, expected in [
            ("Asep", "Asep"),
            ("  Budi  ", "Budi"),
            ("  luthfi.dev\t", "luthfi.dev"),
            ("Reza_01", "Reza_01"),
            ("user-name", "user-name"),
        ]:
            ok, cleaned, err = validate_username(valid_raw)
            self.assertTrue(ok, valid_raw)
            self.assertEqual(cleaned, expected)
            self.assertEqual(err, "")

        for invalid_raw in ("", "   ", "\t\n", None):
            ok, cleaned, err = validate_username(invalid_raw)
            self.assertFalse(ok)
            self.assertEqual(cleaned, "")
            self.assertEqual(err, "Username cannot be empty.")

        for ctrl_raw in ("bad\x00name", "asep\x85budi", "budi\x9bname", "asep\x7f"):
            ok, _, err = validate_username(ctrl_raw)
            self.assertFalse(ok, repr(ctrl_raw))
            self.assertIn("control characters", err)

    def test_save_username_persists_both_json_files_and_preserves_other_keys(self) -> None:
        tmpdir, cfg, wiz = self.make_temp_dbs(
            config_username="Dina",
            wizard_username="Dina",
            theme="Dark",
        )
        with tmpdir:
            fake_home = Path(tmpdir.name) / "fake_home"
            with patch("pathlib.Path.home", return_value=fake_home):
                saved = save_username("  Asep  ", config_path=cfg, wizard_path=wiz)

            self.assertEqual(saved, "Asep")
            self.assertFalse((fake_home / ".turity").exists())

            cfg_data = json.loads(cfg.read_text(encoding="utf-8"))
            wiz_data = json.loads(wiz.read_text(encoding="utf-8"))
            self.assertEqual(cfg_data["username"], "Asep")
            self.assertEqual(cfg_data["theme"], "Dark")
            self.assertEqual(cfg_data["ai_engine"], "local")
            self.assertIn(".py", cfg_data["languages"])
            self.assertEqual(wiz_data["username"], "Asep")
            self.assertEqual(wiz_data["theme"], "Dark")
            self.assertEqual(wiz_data["extra"], 42)
            self.assertFalse(cfg.with_name(cfg.name + ".tmp").exists())
            self.assertFalse(wiz.with_name(wiz.name + ".tmp").exists())

    def test_save_username_rejects_invalid_without_modifying_files(self) -> None:
        tmpdir, cfg, wiz = self.make_temp_dbs(
            config_username="Ujang",
            wizard_username="Ujang",
        )
        with tmpdir:
            before_cfg = cfg.read_text(encoding="utf-8")
            before_wiz = wiz.read_text(encoding="utf-8")
            with self.assertRaises(ValueError):
                save_username("   ", config_path=cfg, wizard_path=wiz)
            self.assertEqual(cfg.read_text(encoding="utf-8"), before_cfg)
            self.assertEqual(wiz.read_text(encoding="utf-8"), before_wiz)


class TestScreenRendering(unittest.TestCase):
    def _render(
        self,
        username: str,
        *,
        error: str | None = None,
        width: int = 100,
        height: int = 34,
        theme_key: str = "dark",
    ) -> tuple[str, str]:
        # Updated for R2 shared-UI consolidation: use shared theme.make_console.
        console = make_console(
            theme_key,
            width=width,
            height=height,
            record=True,
            color_system="truecolor",
            file=io.StringIO(),
        )
        console.print(
            build_screen(
                username,
                error=error,
                focused=True,
                width=width,
                height=height,
                theme_key=theme_key,
            ),
            height=height,
        )
        return console.export_text(clear=False), console.export_html(inline_styles=True)

    def test_figma_checklist_100x34_and_80x24(self) -> None:
        for width, height in ((100, 34), (80, 24)):
            text, html = self._render("Asep", width=width, height=height)
            lines = text.splitlines()
            self.assertEqual(len(lines), height)

            for expected in (
                TOP_BAR_LEFT,
                "■ TURITY · v1.0",
                "■ ■ ■ ■ ■",
                HERO_SUBTITLE,
                INPUT_LABEL,
                "> Asep █",
                INPUT_HINT,
                "  Next  [Enter]  ",
                BOTTOM_BAR_LEFT,
                WIZARD_FOOTER_RIGHT,
                "┌",
                "└",
            ):
                self.assertIn(expected, text, f"Missing {expected!r} at {width}x{height}")

            expected_mode = "halfblock" if width >= 95 else "quadrant"
            self.assertEqual(
                resolve_doto_mode(HERO_TITLE, max_width=width - 4),
                expected_mode,
            )
            for banner_row in doto_lines(HERO_TITLE, max_width=width - 4):
                self.assertIn(
                    banner_row.strip(),
                    text,
                    f"Missing Doto row {banner_row!r} at {width}x{height}",
                )

            # Updated per R3 Open Decision #2: actual codebase filename (configs.json)
            # replaces Figma's ~/.turity/config.json and fits on 1 row at 100x34 & 80x24.
            self.assertIn(CARD_FOOTER_NOTE, text)
            self.assertIn("configs.json", text)

            # Literal hero title (not letter-spaced)
            self.assertNotIn("W E L C O M E", text)
            # No extra controls on 00a
            for forbidden in ("[H]", "[?]", "[S]", "[Esc]"):
                self.assertNotIn(forbidden, text)

            # Full-width single dividers (no end gap)
            divider_line = "─" * width
            self.assertEqual(text.count(divider_line), 2)

            # Verify exact Figma dark hex palette in HTML styles
            for hex_color in (
                "#121212",
                "#181819",
                "#1b1b1d",
                "#333336",
                "#3f3f44",
                "#8a8a90",
                "#ff0000",
                "#ffffff",
                "#8a8a8a",
                "#38383c",
            ):
                self.assertIn(hex_color, html.lower())

        # At 100x34, note and Next [Enter] sit on one single row
        text_100, _ = self._render("Asep", width=100, height=34)
        footer_rows = [
            line
            for line in text_100.splitlines()
            if CARD_FOOTER_NOTE in line and "Next  [Enter]" in line
        ]
        self.assertEqual(len(footer_rows), 1)

    def test_error_state_and_light_mode_and_long_username(self) -> None:
        err_text, err_html = self._render(
            "",
            error="Username cannot be empty.",
            width=80,
            height=24,
        )
        self.assertIn("Username cannot be empty.", err_text)
        self.assertIn("> █", err_text)
        self.assertIn("#fca5a5", err_html.lower())
        self.assertIn("#2d0a0a", err_html.lower())

        light_text, light_html = self._render(
            "Dewi",
            width=100,
            height=34,
            theme_key="light",
        )
        self.assertIn("> Dewi █", light_text)
        self.assertIn("#f4f4f5", light_html.lower())
        self.assertIn("#141414", light_html.lower())

        long_name = "sangat_panjang_" + ("x" * 70) + "_end"
        long_text, _ = self._render(long_name, width=100, height=34)
        self.assertIn("…", long_text)
        self.assertIn("_end █", long_text)
        self.assertIn(INPUT_HINT, long_text)

    def test_compact_60x20_dark_and_light_and_inverted_themes(self) -> None:
        for theme_key in ("dark", "light", "dark_inverted", "light_inverted"):
            text, _ = self._render(
                "Asep",
                error="Username cannot be empty.",
                width=60,
                height=20,
                theme_key=theme_key,
            )
            lines = text.splitlines()
            self.assertEqual(len(lines), 20, theme_key)
            self.assertTrue(all(cell_len(line) <= 60 for line in lines), theme_key)
            for expected in (
                HERO_TITLE,
                "Username cannot be empty.",
                "Next  [Enter]",
                "Ctrl+C Exit Setup",
                WIZARD_FOOTER_RIGHT,
                "└",
                "┘",
            ):
                self.assertIn(expected, text, f"Missing {expected!r} in {theme_key} 60x20")

        _, dark_inv_html = self._render("Asep", width=100, height=34, theme_key="dark_inverted")
        self.assertIn("#000000", dark_inv_html.lower())
        self.assertIn("#ffffff", dark_inv_html.lower())

        _, light_inv_html = self._render("Asep", width=100, height=34, theme_key="light_inverted")
        self.assertIn("#ffffff", light_inv_html.lower())
        self.assertIn("#000000", light_inv_html.lower())

    def test_wide_cjk_and_emoji_truncation_keeps_caret_and_hint(self) -> None:
        for wide_name in ("漢字" * 30, "🔥" * 30):
            for width, height in ((80, 24), (60, 20)):
                text, _ = self._render(wide_name, width=width, height=height)
                lines = text.splitlines()
                self.assertEqual(len(lines), height)
                self.assertTrue(all(cell_len(line) <= width for line in lines))
                self.assertIn("…", text)
                self.assertIn("█", text)
                self.assertIn(INPUT_HINT, text)


class TestInteractiveE2E(TempDatabaseMixin, unittest.TestCase):
    def test_keystroke_flow_invalid_then_valid_case_preserved(self) -> None:
        tmpdir, cfg, wiz = self.make_temp_dbs(
            config_username="Dina",
            wizard_username="Dina",
        )
        with tmpdir:
            # Clear pre-filled "Asep" via 4 backspaces, hit Enter (invalid),
            # ignore arrow escape sequence, type "  Budi_01  ", hit Enter.
            keys = iter(
                [
                    "\x7f",
                    "\x7f",
                    "\x7f",
                    "\x7f",
                    "\r",
                    "\x1b[A",
                    " ",
                    " ",
                    "B",
                    "u",
                    "d",
                    "i",
                    "_",
                    "0",
                    "1",
                    " ",
                    "\n",
                ]
            )
            console = Console(width=100, height=34, record=True, file=io.StringIO())
            result = run_screen_username(
                console=console,
                config_path=cfg,
                wizard_path=wiz,
                initial_username="Asep",
                key_reader=lambda: next(keys),
            )
            self.assertEqual(result, "Budi_01")
            rendered = console.export_text()
            self.assertIn("Username cannot be empty.", rendered)

            cfg_data = json.loads(cfg.read_text(encoding="utf-8"))
            wiz_data = json.loads(wiz.read_text(encoding="utf-8"))
            self.assertEqual(cfg_data["username"], "Budi_01")
            self.assertEqual(wiz_data["username"], "Budi_01")

    def test_ctrl_c_aborts_without_modifying_json(self) -> None:
        tmpdir, cfg, wiz = self.make_temp_dbs(
            config_username="Joko",
            wizard_username="Joko",
        )
        with tmpdir:
            before_cfg = cfg.read_text(encoding="utf-8")
            before_wiz = wiz.read_text(encoding="utf-8")
            keys = iter(["X", "\x03"])
            console = Console(width=100, height=34, record=True, file=io.StringIO())
            result = run_screen_username(
                console=console,
                config_path=cfg,
                wizard_path=wiz,
                key_reader=lambda: next(keys),
            )
            self.assertIsNone(result)
            self.assertEqual(cfg.read_text(encoding="utf-8"), before_cfg)
            self.assertEqual(wiz.read_text(encoding="utf-8"), before_wiz)

    def test_non_tty_fallback_invalid_then_valid_and_eof(self) -> None:
        tmpdir, cfg, wiz = self.make_temp_dbs(
            config_username="Dina",
            wizard_username="Dina",
        )
        with tmpdir:
            console = Console(width=80, height=24, record=True, file=io.StringIO())
            fake_stdin = io.StringIO("\n   \n  luthfi.dev  \n")
            with patch.object(sys, "stdin", fake_stdin):
                result = run_screen_username(
                    console=console,
                    config_path=cfg,
                    wizard_path=wiz,
                )
            self.assertEqual(result, "luthfi.dev")
            self.assertIn("Username cannot be empty.", console.export_text())
            self.assertEqual(
                json.loads(cfg.read_text(encoding="utf-8"))["username"],
                "luthfi.dev",
            )
            self.assertEqual(
                json.loads(wiz.read_text(encoding="utf-8"))["username"],
                "luthfi.dev",
            )

            # EOF leaves JSON untouched and returns None
            eof_console = Console(width=80, height=24, record=True, file=io.StringIO())
            with patch.object(sys, "stdin", io.StringIO("")):
                eof_res = run_screen_username(
                    console=eof_console,
                    config_path=cfg,
                    wizard_path=wiz,
                )
            self.assertIsNone(eof_res)
            self.assertEqual(
                json.loads(cfg.read_text(encoding="utf-8"))["username"],
                "luthfi.dev",
            )

    def test_real_pty_subprocess_e2e(self) -> None:
        import time

        tmpdir, cfg, wiz = self.make_temp_dbs(
            config_username="Dina",
            wizard_username="Dina",
        )
        with tmpdir:
            repo_root = Path(__file__).resolve().parents[1]
            master_fd, slave_fd = pty.openpty()
            script = (
                "from pathlib import Path; "
                "from turity.features.setup_wizard.ui.screenUsernameInput.screenUsername import run_screen_username; "
                f"res = run_screen_username(config_path=Path({str(cfg)!r}), wizard_path=Path({str(wiz)!r})); "
                "print('RESULT=' + repr(res))"
            )
            proc = subprocess.Popen(
                [sys.executable, "-c", script],
                cwd=str(repo_root),
                stdin=slave_fd,
                stdout=slave_fd,
                stderr=slave_fd,
                close_fds=True,
            )
            os.close(slave_fd)

            output_chunks: list[bytes] = []

            def drain(wait_seconds: float) -> None:
                end = time.monotonic() + wait_seconds
                while time.monotonic() < end:
                    rlist, _, _ = select.select([master_fd], [], [], 0.05)
                    if not rlist:
                        continue
                    try:
                        chunk = os.read(master_fd, 65536)
                    except OSError:
                        break
                    if not chunk:
                        break
                    output_chunks.append(chunk)

            try:
                # Wait for initial render, clear field (Ctrl+U) and submit empty -> error
                rlist, _, _ = select.select([master_fd], [], [], 5.0)
                self.assertTrue(rlist, "PTY did not emit initial render")
                drain(0.25)

                os.write(master_fd, b"\x15\r")
                drain(0.25)

                os.write(master_fd, b"  Cecep  \r")
                deadline = time.monotonic() + 5.0
                while time.monotonic() < deadline:
                    rlist, _, _ = select.select([master_fd], [], [], 0.05)
                    if rlist:
                        try:
                            chunk = os.read(master_fd, 65536)
                        except OSError:
                            break
                        if chunk:
                            output_chunks.append(chunk)
                    if proc.poll() is not None:
                        drain(0.1)
                        break

                self.assertEqual(proc.wait(timeout=2), 0)
            finally:
                os.close(master_fd)
                if proc.poll() is None:
                    proc.kill()

            pty_text = b"".join(output_chunks).decode("utf-8", errors="replace")
            self.assertIn(doto_lines(HERO_TITLE, max_width=76)[0].strip(), pty_text)
            self.assertIn(HERO_SUBTITLE, pty_text)
            self.assertIn("Username cannot be empty.", pty_text)
            self.assertIn("RESULT='Cecep'", pty_text)
            self.assertEqual(
                json.loads(cfg.read_text(encoding="utf-8"))["username"],
                "Cecep",
            )
            self.assertEqual(
                json.loads(wiz.read_text(encoding="utf-8"))["username"],
                "Cecep",
            )

    def test_real_pty_ignores_modified_csi_mouse_and_bracketed_paste(self) -> None:
        import time

        tmpdir, cfg, wiz = self.make_temp_dbs(
            config_username="Dina",
            wizard_username="Dina",
        )
        with tmpdir:
            repo_root = Path(__file__).resolve().parents[1]
            master_fd, slave_fd = pty.openpty()
            script = (
                "from pathlib import Path; "
                "from turity.features.setup_wizard.ui.screenUsernameInput.screenUsername import run_screen_username; "
                f"res = run_screen_username(config_path=Path({str(cfg)!r}), wizard_path=Path({str(wiz)!r})); "
                "print('RESULT=' + repr(res))"
            )
            proc = subprocess.Popen(
                [sys.executable, "-c", script],
                cwd=str(repo_root),
                stdin=slave_fd,
                stdout=slave_fd,
                stderr=slave_fd,
                close_fds=True,
            )
            os.close(slave_fd)

            output_chunks: list[bytes] = []

            def drain(wait_seconds: float) -> None:
                end = time.monotonic() + wait_seconds
                while time.monotonic() < end:
                    rlist, _, _ = select.select([master_fd], [], [], 0.05)
                    if not rlist:
                        continue
                    try:
                        chunk = os.read(master_fd, 65536)
                    except OSError:
                        break
                    if not chunk:
                        break
                    output_chunks.append(chunk)

            try:
                rlist, _, _ = select.select([master_fd], [], [], 5.0)
                self.assertTrue(rlist, "PTY did not emit initial render")
                drain(0.2)

                # Clear, type Re, send Ctrl+Right, Shift+Right, SGR mouse, SS3 F1,
                # Alt+x, bracketed paste marker wrapping "Za", then Enter.
                os.write(master_fd, b"\x15Re")
                drain(0.1)
                os.write(master_fd, b"\x1b[1;5C")
                drain(0.1)
                os.write(master_fd, b"\x1b[1;2C")
                drain(0.1)
                os.write(master_fd, b"\x1b[<0;10;5M")
                drain(0.1)
                os.write(master_fd, b"\x1bOP\x1bx")
                drain(0.1)
                os.write(master_fd, b"\x1b[200~Za\x1b[201~\r")

                deadline = time.monotonic() + 5.0
                while time.monotonic() < deadline:
                    rlist, _, _ = select.select([master_fd], [], [], 0.05)
                    if rlist:
                        try:
                            chunk = os.read(master_fd, 65536)
                        except OSError:
                            break
                        if chunk:
                            output_chunks.append(chunk)
                    if proc.poll() is not None:
                        drain(0.1)
                        break

                self.assertEqual(proc.wait(timeout=2), 0)
            finally:
                os.close(master_fd)
                if proc.poll() is None:
                    proc.kill()

            pty_text = b"".join(output_chunks).decode("utf-8", errors="replace")
            self.assertIn("RESULT='ReZa'", pty_text)
            self.assertEqual(
                json.loads(cfg.read_text(encoding="utf-8"))["username"],
                "ReZa",
            )
            self.assertEqual(
                json.loads(wiz.read_text(encoding="utf-8"))["username"],
                "ReZa",
            )

    def test_prethemed_shared_console_receives_figma_styles_and_filters_c1(self) -> None:
        tmpdir, cfg, wiz = self.make_temp_dbs(
            config_username="Dina",
            wizard_username="Dina",
        )
        with tmpdir:
            con = make_console("dark")
            con.record = True
            con.file = io.StringIO()
            con.width = 100
            con.height = 34
            keys = iter(["\x15", "\x85", "\x9b", "A", "s", "e", "p", "\r"])
            result = run_screen_username(
                console=con,
                config_path=cfg,
                wizard_path=wiz,
                key_reader=lambda: next(keys),
            )
            self.assertEqual(result, "Asep")
            html = con.export_html(inline_styles=True)
            self.assertIn("#181819", html.lower())
            self.assertIn("#8a8a90", html.lower())

    def test_keyboard_interrupt_inside_layout_show_returns_none_without_writing_json(
        self,
    ) -> None:
        tmpdir, cfg, wiz = self.make_temp_dbs(
            config_username="Joko",
            wizard_username="Joko",
        )
        with tmpdir:
            before_cfg = cfg.read_text(encoding="utf-8")
            before_wiz = wiz.read_text(encoding="utf-8")

            # 1) Interactive key loop
            con_key = Console(width=100, height=34, record=True, file=io.StringIO())
            with patch(
                "turity.features.setup_wizard.ui.screenUsernameInput.screenUsername.layout.show",
                side_effect=KeyboardInterrupt,
            ):
                res_key = run_screen_username(
                    console=con_key,
                    config_path=cfg,
                    wizard_path=wiz,
                    key_reader=lambda: "a",
                )
            self.assertIsNone(res_key)

            # 2) Non-TTY line fallback
            con_line = Console(width=80, height=24, record=True, file=io.StringIO())
            with (
                patch.object(sys, "stdin", io.StringIO("Asep\n")),
                patch(
                    "turity.features.setup_wizard.ui.screenUsernameInput.screenUsername.layout.show",
                    side_effect=KeyboardInterrupt,
                ),
            ):
                res_line = run_screen_username(
                    console=con_line,
                    config_path=cfg,
                    wizard_path=wiz,
                )
            self.assertIsNone(res_line)
            self.assertEqual(cfg.read_text(encoding="utf-8"), before_cfg)
            self.assertEqual(wiz.read_text(encoding="utf-8"), before_wiz)

    def test_controlling_pty_rapid_typing_and_ctrl_c_exits_130_without_traceback(
        self,
    ) -> None:
        import time

        tmpdir, cfg, wiz = self.make_temp_dbs(
            config_username="Joko",
            wizard_username="Joko",
        )
        with tmpdir:
            repo_root = Path(__file__).resolve().parents[1]
            before_cfg = cfg.read_text(encoding="utf-8")
            before_wiz = wiz.read_text(encoding="utf-8")

            script = (
                "from pathlib import Path; "
                "from turity.features.setup_wizard.ui.screenUsernameInput.screenUsername import run_screen_username; "
                f"res = run_screen_username(config_path=Path({str(cfg)!r}), wizard_path=Path({str(wiz)!r})); "
                "raise SystemExit(0 if res is not None else 130)"
            )

            for trial in range(15):
                master_fd, slave_fd = pty.openpty()

                def _set_ctty() -> None:
                    os.setsid()
                    fcntl.ioctl(slave_fd, termios.TIOCSCTTY, 0)

                proc = subprocess.Popen(
                    [sys.executable, "-c", script],
                    cwd=str(repo_root),
                    stdin=slave_fd,
                    stdout=slave_fd,
                    stderr=slave_fd,
                    preexec_fn=_set_ctty,
                    close_fds=True,
                )
                os.close(slave_fd)

                output_chunks: list[bytes] = []
                try:
                    rlist, _, _ = select.select([master_fd], [], [], 5.0)
                    self.assertTrue(rlist, f"Trial {trial}: PTY did not emit initial render")
                    os.write(master_fd, b"\x15" + (b"a" * 50) + b"\x03")

                    deadline = time.monotonic() + 5.0
                    while time.monotonic() < deadline:
                        rlist, _, _ = select.select([master_fd], [], [], 0.05)
                        if rlist:
                            try:
                                chunk = os.read(master_fd, 65536)
                            except OSError:
                                break
                            if chunk:
                                output_chunks.append(chunk)
                        if proc.poll() is not None:
                            break
                    rc = proc.wait(timeout=2)
                finally:
                    os.close(master_fd)
                    if proc.poll() is None:
                        proc.kill()

                out = b"".join(output_chunks).decode("utf-8", errors="replace")
                self.assertEqual(rc, 130, f"Trial {trial} rc={rc}, out={out[-400:]!r}")
                self.assertNotIn("Traceback", out, f"Trial {trial} had traceback")
                self.assertNotIn("KeyboardInterrupt", out, f"Trial {trial} leaked KeyboardInterrupt")
                self.assertEqual(cfg.read_text(encoding="utf-8"), before_cfg)
                self.assertEqual(wiz.read_text(encoding="utf-8"), before_wiz)

    def test_real_pty_ignores_invalid_non_utf8_byte_and_long_csi_sequence(self) -> None:
        import time

        tmpdir, cfg, wiz = self.make_temp_dbs(
            config_username="Dina",
            wizard_username="Dina",
        )
        with tmpdir:
            repo_root = Path(__file__).resolve().parents[1]
            master_fd, slave_fd = pty.openpty()
            script = (
                "from pathlib import Path; "
                "from turity.features.setup_wizard.ui.screenUsernameInput.screenUsername import run_screen_username; "
                f"res = run_screen_username(config_path=Path({str(cfg)!r}), wizard_path=Path({str(wiz)!r})); "
                "print('RESULT=' + repr(res))"
            )
            proc = subprocess.Popen(
                [sys.executable, "-c", script],
                cwd=str(repo_root),
                stdin=slave_fd,
                stdout=slave_fd,
                stderr=slave_fd,
                close_fds=True,
            )
            os.close(slave_fd)

            output_chunks: list[bytes] = []

            def drain(wait_seconds: float) -> None:
                end = time.monotonic() + wait_seconds
                while time.monotonic() < end:
                    rlist, _, _ = select.select([master_fd], [], [], 0.05)
                    if not rlist:
                        continue
                    try:
                        chunk = os.read(master_fd, 65536)
                    except OSError:
                        break
                    if not chunk:
                        break
                    output_chunks.append(chunk)

            try:
                rlist, _, _ = select.select([master_fd], [], [], 5.0)
                self.assertTrue(rlist, "PTY did not emit initial render")
                drain(0.2)

                long_csi = b"\x1b[" + (b"1;" * 70) + b"C"
                os.write(master_fd, b"\x15Asep")
                drain(0.1)
                os.write(master_fd, b"\x9b")
                drain(0.1)
                os.write(master_fd, long_csi)
                drain(0.1)
                os.write(master_fd, b"_ok\r")

                deadline = time.monotonic() + 5.0
                while time.monotonic() < deadline:
                    rlist, _, _ = select.select([master_fd], [], [], 0.05)
                    if rlist:
                        try:
                            chunk = os.read(master_fd, 65536)
                        except OSError:
                            break
                        if chunk:
                            output_chunks.append(chunk)
                    if proc.poll() is not None:
                        drain(0.1)
                        break

                self.assertEqual(proc.wait(timeout=2), 0)
            finally:
                os.close(master_fd)
                if proc.poll() is None:
                    proc.kill()

            pty_text = b"".join(output_chunks).decode("utf-8", errors="replace")
            self.assertIn("RESULT='Asep_ok'", pty_text)
            self.assertEqual(
                json.loads(cfg.read_text(encoding="utf-8"))["username"],
                "Asep_ok",
            )
            self.assertEqual(
                json.loads(wiz.read_text(encoding="utf-8"))["username"],
                "Asep_ok",
            )


class TestTypographyAndFonts(unittest.TestCase):
    def test_bundled_fonts_valid_and_loadable_by_fpdf2(self) -> None:
        from fpdf import FPDF

        status = check_bundled_fonts()
        self.assertEqual(set(status.keys()), set(FONT_FILES.keys()))
        self.assertTrue(all(status.values()), f"Invalid bundled fonts: {status}")
        self.assertEqual(fonts_cli_main(["--check"]), 0)

        with tempfile.TemporaryDirectory() as tmp:
            installed = install_user_fonts(Path(tmp), refresh_cache=False)
            self.assertEqual(len(installed), 5)
            for font_file in installed:
                self.assertTrue(font_file.is_file())
                self.assertGreater(font_file.stat().st_size, 10_000)

        pdf = FPDF()
        pdf.add_page()
        pdf.add_font("Doto", style="B", fname=str(get_font_path("display")))
        pdf.add_font("JetBrainsMono", style="", fname=str(get_font_path("mono_regular")))
        pdf.add_font("JetBrainsMono", style="B", fname=str(get_font_path("mono_bold")))
        pdf.set_font("Doto", style="B", size=20)
        pdf.cell(0, 10, "WELCOME TO TURITY", new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("JetBrainsMono", style="", size=11)
        pdf.cell(0, 8, "Step 1 of 5 — Input Username", new_x="LMARGIN", new_y="NEXT")
        raw_pdf = pdf.output()
        self.assertGreater(len(raw_pdf), 1000)

    def test_doto_renderer_modes_uniform_row_widths_and_full_charset(self) -> None:
        self.assertEqual(resolve_doto_mode("WELCOME TO TURITY", max_width=96), "halfblock")
        self.assertEqual(resolve_doto_mode("WELCOME TO TURITY", max_width=76), "quadrant")
        self.assertEqual(resolve_doto_mode("WELCOME TO TURITY", max_width=40), "plain")

        for mode in ("halfblock", "quadrant", "braille"):
            rows = doto_lines("WELCOME TO TURITY", mode=mode)
            self.assertEqual(len(rows), 4, mode)
            self.assertEqual(len({len(r) for r in rows}), 1, f"Non-uniform row widths in {mode}")

        full_charset = "ABCDEFGHIJKLMNOPQRSTUVWXYZ 0123456789 .-/:?[]()+&'!#·"
        charset_rows = doto_lines(full_charset, mode="halfblock")
        self.assertEqual(len(charset_rows), 4)
        self.assertTrue(any("█" in r or "▀" in r for r in charset_rows))

        console = make_console("dark")
        console.width = 80
        with console.capture() as capture:
            console.print(
                components.doto_title(
                    "TURITY",
                    "Open-Source Code Vulnerability Checker",
                    max_width=76,
                )
            )
        rendered = capture.get()
        self.assertIn("Open-Source Code Vulnerability Checker", rendered)


if __name__ == "__main__":
    unittest.main()
