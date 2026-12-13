"""Integration tests for the cohesive Turity setup wizard and entry points."""

from __future__ import annotations

import io
import unittest
from unittest.mock import patch

from rich.console import Console
from rich.theme import Theme

from turity import __main__ as app_main
from turity.features.setup_wizard.ui.selectTheme.ui import selectTheme
from turity.features.setup_wizard.wizard import (
    build_ready_screen,
    run_setup_wizard,
    show_ready_screen,
)
from turity.shared.ui import keys, theme
from turity.shared.ui.doto import doto_lines


class SelectThemeImportAndRenderTests(unittest.TestCase):
    def test_select_theme_module_functions(self) -> None:
        # Updated for R2 shared-UI consolidation & R3-approved Figma 2239:137 alignment:
        # selectTheme uses PEP 8 snake_case, shared theme.resolve_theme_key /
        # theme.make_console / keys.move_grid_selection, and Doto hero typography.
        self.assertEqual(theme.resolve_theme_key("Dark"), "dark")
        self.assertEqual(theme.resolve_theme_key("Light"), "light")
        self.assertEqual(keys.move_grid_selection(0, keys.RIGHT), 1)
        self.assertEqual(keys.move_grid_selection(0, keys.DOWN), 2)

        for theme_key in ("dark", "light", "dark_inverted", "light_inverted"):
            console = theme.make_console(theme_key, width=110, height=36)
            expected_styles = theme.build_styles(theme_key)
            self.assertEqual(
                str(console.get_style("t.border")),
                str(Theme(expected_styles).styles["t.border"]),
            )
            with console.capture() as capture:
                console.print(
                    selectTheme.build_select_theme_screen(
                        theme_key,
                        width=console.width,
                        height=console.height,
                    )
                )
            output = capture.get()
            for row in doto_lines("CHOOSE TERMINAL THEME", max_width=console.width - 4):
                self.assertIn(row.strip(), output)
            self.assertNotIn("C H O O S E", output)
            self.assertIn("STEP 4 / 5", output)
            self.assertIn("Back", output)
            self.assertIn("Apply Theme & Next", output)


class SetupWizardOrchestrationTests(unittest.TestCase):
    def test_happy_path_runs_username_then_theme_then_permission_then_ready(self) -> None:
        calls: list[str] = []

        def fake_username() -> str:
            calls.append("username")
            return "Reza"

        def fake_theme() -> str:
            calls.append("theme")
            return "Light"

        def fake_permission() -> dict:
            calls.append("permission")
            return {"elevated_requested": False, "elevated_active": False}

        def fake_ready() -> str:
            calls.append("ready")
            return "exit"

        result = run_setup_wizard(
            username_runner=fake_username,
            theme_runner=fake_theme,
            permission_runner=fake_permission,
            ready_runner=fake_ready,
        )

        self.assertEqual(calls, ["username", "theme", "permission", "ready"])
        self.assertEqual(result, {"username": "Reza", "theme": "Light"})

    def test_esc_on_theme_goes_back_to_username(self) -> None:
        calls: list[str] = []
        theme_results: list[str | None] = [None, "Dark Inverted"]

        def fake_username() -> str:
            calls.append("username")
            return "Dina"

        def fake_theme() -> str | None:
            calls.append("theme")
            return theme_results.pop(0)

        def fake_permission() -> dict:
            calls.append("permission")
            return {"elevated_requested": True, "elevated_active": False}

        def fake_ready() -> str:
            calls.append("ready")
            return "exit"

        result = run_setup_wizard(
            username_runner=fake_username,
            theme_runner=fake_theme,
            permission_runner=fake_permission,
            ready_runner=fake_ready,
        )

        self.assertEqual(
            calls,
            ["username", "theme", "username", "theme", "permission", "ready"],
        )
        self.assertEqual(result, {"username": "Dina", "theme": "Dark Inverted"})

    def test_esc_on_permission_goes_back_to_theme(self) -> None:
        calls: list[str] = []
        theme_results: list[str | None] = ["Light", "Dark"]
        perm_results: list[dict | None] = [
            None,
            {"elevated_requested": False, "elevated_active": False},
        ]

        def fake_username() -> str:
            calls.append("username")
            return "Razzan"

        def fake_theme() -> str | None:
            calls.append("theme")
            return theme_results.pop(0)

        def fake_permission() -> dict | None:
            calls.append("permission")
            return perm_results.pop(0)

        def fake_ready() -> str:
            calls.append("ready")
            return "exit"

        result = run_setup_wizard(
            username_runner=fake_username,
            theme_runner=fake_theme,
            permission_runner=fake_permission,
            ready_runner=fake_ready,
        )

        self.assertEqual(
            calls,
            ["username", "theme", "permission", "theme", "permission", "ready"],
        )
        self.assertEqual(result, {"username": "Razzan", "theme": "Dark"})

    def test_rerun_from_ready_screen_restarts_wizard(self) -> None:
        calls: list[str] = []
        ready_actions = ["rerun", "exit"]

        def fake_username() -> str:
            calls.append("username")
            return "Razzan"

        def fake_theme() -> str:
            calls.append("theme")
            return "Dark"

        def fake_permission() -> dict:
            calls.append("permission")
            return {"elevated_requested": False, "elevated_active": False}

        def fake_ready() -> str:
            calls.append("ready")
            return ready_actions.pop(0)

        result = run_setup_wizard(
            username_runner=fake_username,
            theme_runner=fake_theme,
            permission_runner=fake_permission,
            ready_runner=fake_ready,
        )

        self.assertEqual(
            calls,
            [
                "username",
                "theme",
                "permission",
                "ready",
                "username",
                "theme",
                "permission",
                "ready",
            ],
        )
        self.assertEqual(result, {"username": "Razzan", "theme": "Dark"})

    def test_cancel_on_username_exits_early(self) -> None:
        result = run_setup_wizard(
            username_runner=lambda: None,
            theme_runner=lambda: self.fail("theme_runner should not be called"),
            permission_runner=lambda: self.fail("permission_runner should not be called"),
            ready_runner=lambda: self.fail("ready_runner should not be called"),
        )
        self.assertIsNone(result)


class ReadyScreenAndEntryPointTests(unittest.TestCase):
    def test_ready_screen_renders_and_handles_keys(self) -> None:
        console = Console(
            theme=Theme(theme.build_styles("dark")),
            file=io.StringIO(),
            width=100,
            height=34,
        )
        with patch("turity.features.setup_wizard.wizard.layout.show"):
            action_rerun = show_ready_screen(console=console, key_reader=lambda: "r")
            action_exit = show_ready_screen(
                console=console, key_reader=lambda: keys.ENTER
            )
            action_eof = show_ready_screen(
                console=console,
                key_reader=lambda: (_ for _ in ()).throw(EOFError()),
            )

        self.assertEqual(action_rerun, "rerun")
        self.assertEqual(action_exit, "exit")
        self.assertEqual(action_eof, "exit")

        frame = build_ready_screen(
            {"username": "Reza", "theme": "Light", "ai_engine": "local", "model": "qwen2.5-coder-0.5b"}
        )
        with console.capture() as capture:
            console.print(frame)
        rendered = capture.get()
        self.assertIn("Reza", rendered)
        self.assertIn("Light", rendered)

    def test_main_exit_codes(self) -> None:
        with patch(
            "turity.features.setup_wizard.run_setup_wizard",
            return_value={"username": "Reza", "theme": "Dark"},
        ):
            self.assertEqual(app_main.main(), 0)

        with patch("turity.features.setup_wizard.run_setup_wizard", return_value=None):
            self.assertEqual(app_main.main(), 130)

        with patch(
            "turity.features.setup_wizard.run_setup_wizard",
            side_effect=KeyboardInterrupt,
        ):
            self.assertEqual(app_main.main(), 130)


if __name__ == "__main__":
    unittest.main()
