"""Unit tests for the Homepage input loop and rendering."""

from __future__ import annotations

import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import ANY, patch

from rich.console import Console

from turity.features.homepage.logic.navigation_shortcut import (
    STATE_INPUT,
    STATE_READY,
)
from turity.features.homepage.ui import homepage
from turity.shared.ui import theme

STATUS: dict[str, object] = {
    "username": "Asep",
    "active_language_count": 2,
    "max_files": 500,
    "timeout_seconds": 30,
    "is_config_valid": True,
}


def make_console() -> Console:
    return theme.make_console(
        "dark",
        width=100,
        height=34,
        record=True,
        file=io.StringIO(),
    )


class HomepageTests(unittest.TestCase):
    def test_input_field_renders_current_value_and_keeps_caret_on_long_path(
        self,
    ) -> None:
        console = make_console()
        body = homepage._homepage_body(
            STATUS, STATE_INPUT, "/tmp/example", None, 70, False
        )
        console.print(body)
        text = console.export_text()
        self.assertIn("/tmp/example", text)
        self.assertNotIn("Type directory path", text)

        long_con = make_console()
        long_path = "/home/starbinge/Documents/UNI/DASPROG/testApp/some/deep/path"
        long_body = homepage._homepage_body(
            STATUS, STATE_INPUT, long_path, None, 70, False
        )
        long_con.print(long_body)
        long_text = long_con.export_text()
        self.assertIn("…", long_text)
        self.assertIn("█", long_text)
        self.assertIn("↵ Enter", long_text)

    def test_typing_updates_field_and_enters_ready(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            target = str(Path(tmpdir))
            key_iter = iter([*target, "\r", "\x03"])
            frames: list[tuple[str, str | None, tuple[str, str, str] | None]] = []

            def fake_show(console, status, state, directory_path=None, notice=None):
                frames.append((state, directory_path, notice))

            with (
                patch.object(homepage, "get_system_status", return_value=STATUS),
                patch.object(homepage, "_show_homepage", side_effect=fake_show),
            ):
                homepage.run_homepage(
                    console=make_console(),
                    key_reader=lambda: next(key_iter),
                )

            self.assertIn((STATE_INPUT, target[:-1], None), frames)
            self.assertIn((STATE_INPUT, target, None), frames)
            self.assertIn((STATE_READY, target, None), frames)

    def test_invalid_path_keeps_value_and_shows_error(self) -> None:
        missing = "/definitely-not-a-turity-directory"
        key_iter = iter([*missing, "\r", "\x03"])
        frames: list[tuple[str, str | None, tuple[str, str, str] | None]] = []

        def fake_show(console, status, state, directory_path=None, notice=None):
            frames.append((state, directory_path, notice))

        with (
            patch.object(homepage, "get_system_status", return_value=STATUS),
            patch.object(homepage, "_show_homepage", side_effect=fake_show),
        ):
            homepage.run_homepage(
                console=make_console(),
                key_reader=lambda: next(key_iter),
            )

        self.assertEqual(frames[-1][0], STATE_INPUT)
        self.assertEqual(frames[-1][1], missing)
        self.assertIsNotNone(frames[-1][2])
        self.assertIn("does not exist", frames[-1][2][0])

    def test_backspace_and_ctrl_u_edit_the_value(self) -> None:
        key_iter = iter(["a", "b", "\x7f", "c", "\x15", "\x03"])
        values: list[str | None] = []

        def fake_show(console, status, state, directory_path=None, notice=None):
            values.append(directory_path)

        with (
            patch.object(homepage, "get_system_status", return_value=STATUS),
            patch.object(homepage, "_show_homepage", side_effect=fake_show),
        ):
            homepage.run_homepage(
                console=make_console(),
                key_reader=lambda: next(key_iter),
            )

        self.assertEqual(values, ["", "a", "ab", "a", "ac", ""])

    def test_ctrl_c_and_eof_exit_without_exception(self) -> None:
        con = make_console()
        with (
            patch.object(homepage, "get_system_status", return_value=STATUS),
            patch.object(homepage, "_show_homepage"),
            patch.object(con, "clear") as clear_mock,
        ):
            homepage.run_homepage(console=con, key_reader=lambda: "\x03")
            clear_mock.assert_called_once()

        eof_con = make_console()
        with (
            patch.object(homepage, "get_system_status", return_value=STATUS),
            patch.object(homepage, "_show_homepage"),
            patch.object(homepage.keys, "is_tty", return_value=False),
            patch.object(homepage.keys, "read_line", side_effect=EOFError),
            patch.object(eof_con, "clear") as eof_clear,
        ):
            homepage.run_homepage(console=eof_con)
            eof_clear.assert_called_once()

    def test_non_tty_uses_read_line(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            target = str(Path(tmpdir))

            with (
                patch.object(homepage, "get_system_status", return_value=STATUS),
                patch.object(homepage.keys, "is_tty", return_value=False),
                patch.object(homepage.keys, "read_line", return_value=target),
                patch.object(
                    homepage.keys,
                    "read_key",
                    side_effect=KeyboardInterrupt,
                ),
                patch.object(homepage, "_show_homepage") as show,
            ):
                homepage.run_homepage(console=make_console())

            show.assert_any_call(
                ANY,
                STATUS,
                STATE_READY,
                directory_path=target,
                notice=None,
            )


if __name__ == "__main__":
    unittest.main()
