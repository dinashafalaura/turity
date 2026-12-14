"""Render and interactive tests for Setup 4/5 — Choose Terminal Theme (00d)."""

from __future__ import annotations

import io
import unittest
from unittest.mock import patch

from rich.cells import cell_len
from rich.console import Console

from turity.features.setup_wizard.ui.selectTheme.ui import selectTheme
from turity.shared.ui import theme
from turity.shared.ui.doto import doto_lines


class TestSelectThemeRender(unittest.TestCase):
    def _render(
        self,
        theme_key: str,
        *,
        width: int = 100,
        height: int = 34,
    ) -> tuple[str, str]:
        console = theme.make_console(
            theme_key,
            width=width,
            height=height,
            record=True,
            color_system="truecolor",
            file=io.StringIO(),
        )
        frame = selectTheme.build_select_theme_screen(
            theme_key,
            width=width,
            height=height,
        )
        console.print(frame, height=height)
        return console.export_text(clear=False), console.export_html(inline_styles=True)

    def test_wide_render_all_themes_no_clipping_and_figma_copy(self) -> None:
        for theme_key in theme.THEME_ORDER:
            for width, height in ((100, 34), (110, 36)):
                text, html = self._render(theme_key, width=width, height=height)
                lines = text.splitlines()
                self.assertEqual(len(lines), height)
                self.assertTrue(all(cell_len(line) <= width for line in lines))
                self.assertEqual(text.count("─" * width), 2)

                for row in doto_lines(selectTheme.HERO_TITLE, max_width=width - 4):
                    self.assertIn(row.strip(), text)

                for expected in (
                    "FIRST-TIME SETUP  ·  STEP 4 / 5",
                    "■ TURITY · v1.0",
                    selectTheme.HERO_SUBTITLE,
                    "Dark",
                    "DEFAULT",
                    "Light",
                    "DAYLIGHT",
                    "Dark Inverted",
                    "HIGH CONTRAST",
                    "Light Inverted",
                    "PAPER MONO",
                    "TURITY",
                    "> /workspace/app",
                    "[OK] Ready · 0 issues",
                    "Matches Turity Color Style modes",
                    "Inverted)",
                    "Back  [Esc]",
                    "Apply Theme & Next  [Enter]",
                    "←/→ Select Theme   ·   Enter Apply & Continue   ·   Esc Back",
                ):
                    self.assertIn(expected, text, f"Missing {expected!r} in {theme_key} {width}x{height}")

                if theme_key == "dark":
                    for hex_color in ("#121212", "#1b1b1d", "#26262a", "#8a8a90", "#ff0000", "#bae6fd"):
                        self.assertIn(hex_color, html.lower())

    def test_compact_80x24_and_60x20_fallback_no_clipping(self) -> None:
        for width, height in ((80, 24), (60, 20)):
            text, _ = self._render("dark", width=width, height=height)
            lines = text.splitlines()
            self.assertEqual(len(lines), height)
            self.assertTrue(all(cell_len(line) <= width for line in lines))
            for expected in (
                selectTheme.HERO_TITLE,
                "STEP 4 / 5",
                "▸ Dark",
                "Light",
                "Dark Inverted",
                "Light Inverted",
                "Back  [Esc]",
                "Apply Theme & Next  [Enter]",
                "Esc Back",
            ):
                self.assertIn(expected, text, f"Missing {expected!r} at {width}x{height}")


class TestSelectThemeInteractive(unittest.TestCase):
    def test_navigation_apply_and_persist_is_isolated(self) -> None:
        pressed = iter(["\x1b[C", "\r"])
        console = Console(width=100, height=34, record=True, file=io.StringIO())
        with (
            patch("turity.features.setup_wizard.ui.selectTheme.ui.selectTheme.theme.load_saved_theme_key", return_value="dark"),
            patch("turity.features.setup_wizard.ui.selectTheme.database.save_theme") as save_mock,
            patch("turity.features.setup_wizard.ui.selectTheme.ui.selectTheme.layout.show"),
        ):
            chosen = selectTheme.run_select_theme(
                console=console,
                key_reader=lambda: next(pressed),
            )
        self.assertEqual(chosen, "Light")
        save_mock.assert_called_once_with("Light")

    def test_down_then_right_selects_light_inverted(self) -> None:
        pressed = iter(["\x1b[B", "\x1b[C", "\n"])
        console = Console(width=100, height=34, record=True, file=io.StringIO())
        with (
            patch("turity.features.setup_wizard.ui.selectTheme.ui.selectTheme.theme.load_saved_theme_key", return_value="dark"),
            patch("turity.features.setup_wizard.ui.selectTheme.database.save_theme") as save_mock,
            patch("turity.features.setup_wizard.ui.selectTheme.ui.selectTheme.layout.show"),
        ):
            chosen = selectTheme.run_select_theme(
                console=console,
                key_reader=lambda: next(pressed),
            )
        self.assertEqual(chosen, "Light Inverted")
        save_mock.assert_called_once_with("Light Inverted")

    def test_esc_ctrl_c_and_eof_return_none_without_saving(self) -> None:
        for sequence in (
            iter(["\x1b[C", "\x1b"]),
            iter(["\x03"]),
        ):
            console = Console(width=100, height=34, record=True, file=io.StringIO())
            with (
                patch("turity.features.setup_wizard.ui.selectTheme.ui.selectTheme.theme.load_saved_theme_key", return_value="dark"),
                patch("turity.features.setup_wizard.ui.selectTheme.database.save_theme") as save_mock,
                patch("turity.features.setup_wizard.ui.selectTheme.ui.selectTheme.layout.show"),
            ):
                res = selectTheme.run_select_theme(
                    console=console,
                    key_reader=lambda s=sequence: next(s),
                )
            self.assertIsNone(res)
            save_mock.assert_not_called()

        console = Console(width=100, height=34, record=True, file=io.StringIO())
        with (
            patch("turity.features.setup_wizard.ui.selectTheme.ui.selectTheme.theme.load_saved_theme_key", return_value="dark"),
            patch("turity.features.setup_wizard.ui.selectTheme.database.save_theme") as save_mock,
            patch("turity.features.setup_wizard.ui.selectTheme.ui.selectTheme.layout.show"),
        ):
            res = selectTheme.run_select_theme(
                console=console,
                key_reader=lambda: (_ for _ in ()).throw(EOFError()),
            )
        self.assertIsNone(res)
        save_mock.assert_not_called()


if __name__ == "__main__":
    unittest.main()
