"""Unit tests for shared UI modules: theme, layout, components, and keys."""

from __future__ import annotations

import io
import sys
import unittest
from unittest.mock import patch

from rich.cells import cell_len

from turity.shared.ui import components as c
from turity.shared.ui import keys, layout, theme


class TestSharedTheme(unittest.TestCase):
    def test_resolve_theme_key_handles_keys_display_names_and_fallbacks(self) -> None:
        self.assertEqual(theme.resolve_theme_key("dark"), "dark")
        self.assertEqual(theme.resolve_theme_key("Dark"), "dark")
        self.assertEqual(theme.resolve_theme_key("light"), "light")
        self.assertEqual(theme.resolve_theme_key("Light"), "light")
        self.assertEqual(theme.resolve_theme_key("Dark Inverted"), "dark_inverted")
        self.assertEqual(theme.resolve_theme_key("dark-inverted"), "dark_inverted")
        self.assertEqual(theme.resolve_theme_key("Light Inverted"), "light_inverted")
        self.assertEqual(theme.resolve_theme_key(None), "dark")
        self.assertEqual(theme.resolve_theme_key("   "), "dark")
        self.assertEqual(theme.resolve_theme_key("nonexistent"), "dark")

    def test_palettes_and_styles_match_figma_tokens(self) -> None:
        dark = theme.get_palette("dark")
        self.assertEqual(dark["canvas"], "#121212")
        self.assertEqual(dark["top_bar_bg"], "#181819")
        self.assertEqual(dark["surface"], "#1b1b1d")
        self.assertEqual(dark["card_header_bg"], "#222224")
        self.assertEqual(dark["summary_bg"], "#141416")
        self.assertEqual(dark["raised"], "#26262a")
        self.assertEqual(dark["secondary_btn_bg"], "#252526")
        self.assertEqual(dark["accent"], "#ff0000")

        light = theme.get_palette("light")
        self.assertEqual(light["canvas"], "#f4f4f5")
        self.assertEqual(light["surface"], "#ffffff")
        self.assertEqual(light["input_bg"], "#fafafa")
        self.assertEqual(light["text_accent"], "#0369a1")

        for key in theme.THEME_ORDER:
            styles = theme.build_styles(key)
            for token in (
                "t.screen",
                "t.bar",
                "t.footer",
                "t.surface",
                "t.panel.header",
                "t.summary.strip",
                "t.button.primary",
                "t.button.secondary",
                "t.step.past",
                "t.step.current",
                "t.step.upcoming",
                "t.hint.error",
                "t.badge.required",
                "t.badge.elevated",
            ):
                self.assertIn(token, styles, f"Missing {token} in {key}")

        con = theme.make_console("light", width=90, height=28)
        self.assertEqual(con.width, 90)
        self.assertEqual(con.height, 28)


class TestSharedLayout(unittest.TestCase):
    def test_step_dots_and_single_edge_wizard_screen(self) -> None:
        dots = layout.step_dots(3, 5)
        self.assertEqual(dots.plain, "■ ■ ■ ■ ■")
        styles = [span.style for span in dots.spans]
        self.assertEqual(
            styles,
            [
                "t.step.past",
                "t.step.past",
                "t.step.current",
                "t.step.upcoming",
                "t.step.upcoming",
            ],
        )

        con = theme.make_console("dark", width=100, height=34, record=True, file=io.StringIO())
        frame = layout.wizard_screen(
            c.title("TURITY"),
            step=4,
            total=5,
            hints=[("Enter", "Apply"), ("Esc", "Back")],
            width=100,
            height=34,
        )
        con.print(frame, height=34)
        text = con.export_text(clear=False)
        self.assertEqual(len(text.splitlines()), 34)
        self.assertIn("FIRST-TIME SETUP  ·  STEP 4 / 5", text)
        self.assertIn("Enter Apply   ·   Esc Back", text)
        self.assertEqual(text.count("─" * 100), 2)

    def test_narrow_footer_wraps_without_cropping_hints_and_compact_height(self) -> None:
        con = theme.make_console("dark", width=60, height=20, record=True, file=io.StringIO())
        hints = [
            ("←/→", "Select Theme"),
            ("Enter", "Apply & Continue"),
            ("Esc", "Back"),
        ]
        frame = layout.wizard_screen(
            c.title("CHOOSE TERMINAL THEME"),
            step=4,
            total=5,
            hints=hints,
            width=60,
            height=20,
        )
        con.print(frame, height=20)
        text = con.export_text(clear=False)
        lines = text.splitlines()
        self.assertEqual(len(lines), 20)
        self.assertTrue(all(cell_len(line) <= 60 for line in lines))
        self.assertIn("Esc Back", text)
        self.assertIn("STEP 4 / 5", text)


class TestSharedComponents(unittest.TestCase):
    def _capture(self, renderable, *, width: int = 100, theme_key: str = "dark") -> tuple[str, str]:
        con = theme.make_console(
            theme_key,
            width=width,
            height=34,
            record=True,
            color_system="truecolor",
            file=io.StringIO(),
        )
        con.print(renderable)
        return con.export_text(clear=False), con.export_html(inline_styles=True)

    def test_title_default_is_not_letter_spaced_and_card_header_strip_is_two_rows(self) -> None:
        plain_text, _ = self._capture(c.title("TURITY"))
        self.assertIn("TURITY", plain_text)
        self.assertNotIn("T U R I T Y", plain_text)

        spaced_text, _ = self._capture(c.title("TURITY", spaced=True))
        self.assertIn("T U R I T Y", spaced_text)

        panel_text, _ = self._capture(
            c.card(
                c.permission_row("Read", "Desc", compact=True),
                header_title="SYSTEM PERMISSION SCOPE",
                header_hint="Windows UAC",
                width=80,
                padding=(0, 2),
            )
        )
        lines = panel_text.splitlines()
        # Line 0: top card border, Line 1: header title/hint, Line 2: header bottom rule
        self.assertIn("SYSTEM PERMISSION SCOPE", lines[1])
        self.assertIn("Windows UAC", lines[1])
        self.assertIn("───", lines[2])

    def test_input_field_states_masking_and_truncation(self) -> None:
        focused_text, _ = self._capture(c.input_field("alice", state="focused"))
        self.assertIn("> alice █", focused_text)

        default_text, _ = self._capture(c.input_field("alice", state="default"))
        self.assertIn("> alice", default_text)
        self.assertNotIn("█", default_text)

        disabled_text, _ = self._capture(c.input_field("alice", state="disabled"))
        self.assertNotIn("█", disabled_text)

        _, err_html = self._capture(c.input_field("alice", state="error"))
        self.assertIn("#fca5a5", err_html.lower())

        masked_short, _ = self._capture(c.input_field("secret", masked=True, focused=False))
        self.assertIn("••••••", masked_short)
        self.assertNotIn("secret", masked_short)

        masked_long, _ = self._capture(c.input_field("sk-ant-api03-123456", masked=True, focused=False))
        self.assertIn("sk-a", masked_long)
        self.assertIn("3456", masked_long)
        self.assertIn("•", masked_long)

        truncated, _ = self._capture(c.input_field("abcdefghijklmno", max_width=8, focused=False))
        self.assertIn("…ijklmno", truncated)

    def test_buttons_badges_banners_summary_and_permission_row(self) -> None:
        row_text, row_html = self._capture(
            c.button_row(
                [
                    c.button("Back", "Esc", compact=True),
                    c.button("Next", "Enter", primary=True, compact=True),
                ],
                note="Local note",
            )
        )
        self.assertIn("Local note", row_text)
        self.assertIn("Back  [Esc]", row_text)
        self.assertIn("Next  [Enter]", row_text)
        self.assertIn("#ff0000", row_html.lower())
        self.assertIn("#252526", row_html.lower())

        badge_text, badge_html = self._capture(c.badge("REQUIRED"))
        self.assertIn("REQUIRED", badge_text)
        self.assertIn("#082f49", badge_html.lower())

        banner_text, banner_html = self._capture(
            c.banner("Missing access", tone="error", title="PERMISSION DENIED", flat=True)
        )
        self.assertIn("PERMISSION DENIED", banner_text)
        self.assertIn("Missing access", banner_text)
        self.assertIn("#2d0a0a", banner_html.lower())

        compact_perm, _ = self._capture(
            c.permission_row("Read", "Details", ok=True, compact=True, show_description=False)
        )
        self.assertIn("Read  ✓", compact_perm)
        self.assertNotIn("Details", compact_perm)
        self.assertNotIn("┌", compact_perm)

        summary_text, _ = self._capture(
            c.summary_bar([(None, "Reza"), ("Theme", "Dark")], tag="[READY]", boxed=False)
        )
        self.assertIn("SUMMARY:  Reza  ·  Theme: Dark", summary_text)
        self.assertIn("[READY]", summary_text)


class TestSharedKeys(unittest.TestCase):
    def test_normalize_key_and_ctrl_c_and_case_handling(self) -> None:
        self.assertEqual(keys.normalize_key("\x1b[A"), keys.UP)
        self.assertEqual(keys.normalize_key("\x1bOB"), keys.DOWN)
        self.assertEqual(keys.normalize_key("\r\n"), keys.ENTER)
        self.assertEqual(keys.normalize_key("\x1b"), keys.ESC)
        self.assertEqual(keys.normalize_key("\x7f"), keys.BACKSPACE)
        self.assertEqual(keys.normalize_key("\x15"), keys.CTRL_U)
        self.assertEqual(keys.normalize_key(" "), keys.SPACE)
        self.assertEqual(keys.normalize_key(" ", lowercase=False), " ")
        self.assertEqual(keys.normalize_key("A", lowercase=True), "a")
        self.assertEqual(keys.normalize_key("A", lowercase=False), "A")
        self.assertEqual(keys.normalize_key("\x1b[<0;10;5M"), "")
        self.assertEqual(keys.normalize_key("\x1b[200~"), "")
        self.assertEqual(keys.normalize_key("\x9b"), "")
        self.assertEqual(keys.normalize_key("\ufffd"), "")
        self.assertEqual(keys.normalize_key("\x03", raise_on_ctrl_c=False), keys.CTRL_C)
        with self.assertRaises(KeyboardInterrupt):
            keys.normalize_key("\x03")

    def test_read_key_and_non_tty_read_line(self) -> None:
        seq = iter(["\x1b[C", "S"])
        self.assertEqual(keys.read_key(lambda: next(seq)), keys.RIGHT)
        self.assertEqual(keys.read_key(lambda: next(seq)), "s")

        with patch.object(sys, "stdin", io.StringIO("  hello world  \n")):
            self.assertEqual(keys.read_line(), "  hello world  ")
            with self.assertRaises(EOFError):
                keys.read_line()

    def test_move_grid_selection_2x2_and_ragged(self) -> None:
        self.assertEqual(keys.move_grid_selection(0, keys.LEFT, cols=2, total=4), 1)
        self.assertEqual(keys.move_grid_selection(1, keys.RIGHT, cols=2, total=4), 0)
        self.assertEqual(keys.move_grid_selection(0, keys.UP, cols=2, total=4), 2)
        self.assertEqual(keys.move_grid_selection(3, keys.DOWN, cols=2, total=4), 1)

        # Ragged 3-item grid (cols=2): index 1 -> DOWN skips missing slot 3 and stays 1
        self.assertEqual(keys.move_grid_selection(1, keys.DOWN, cols=2, total=3), 1)
        self.assertEqual(keys.move_grid_selection(2, keys.RIGHT, cols=2, total=3), 2)


if __name__ == "__main__":
    unittest.main()
