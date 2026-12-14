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
from turity.features.scanner.logic.models import STATUS_DONE, ScanResult
from turity.shared.ui import layout, theme

STATUS: dict[str, object] = {
    "username": "Asep",
    "active_language_count": 2,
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
        long_path = "/tmp/turity-workspace/projects/ecommerce-api/some/very/deep/directory/path"
        long_body = homepage._homepage_body(
            STATUS, STATE_INPUT, long_path, None, 70, False
        )
        long_con.print(long_body)
        long_text = long_con.export_text()
        self.assertIn("…", long_text)
        self.assertIn("█", long_text)
        self.assertIn("↵ Enter", long_text)

    def test_typing_updates_field_and_starts_scan_immediately_on_enter(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            target = str(Path(tmpdir))
            key_iter = iter([*target, "\r", "\x03"])
            frames: list[tuple[str, str | None, tuple[str, str, str] | None]] = []

            def fake_show(console, status, state, directory_path=None, notice=None):
                frames.append((state, directory_path, notice))

            def fake_scan(path: Path, *, console=None, key_reader=None) -> ScanResult:
                return ScanResult(
                    scan_id="TR-001",
                    status=STATUS_DONE,
                    directory_name=path.name,
                    directory_path=str(path),
                    total_files=2,
                    discovered_files=2,
                    tech_stack=["Python"],
                    languages=["Python"],
                    duration_seconds=1,
                    skipped_files=0,
                    warnings=[],
                )

            with (
                patch.object(homepage, "get_system_status", return_value=STATUS),
                patch.object(homepage, "_show_homepage", side_effect=fake_show),
            ):
                homepage.run_homepage(
                    console=make_console(),
                    key_reader=lambda: next(key_iter),
                    scan_runner=fake_scan,
                )

            self.assertIn((STATE_INPUT, target[:-1], None), frames)
            self.assertIn((STATE_INPUT, target, None), frames)
            self.assertFalse(any(state == STATE_READY for state, _, _ in frames))

    def test_invalid_path_shows_error_popup_and_returns_to_homepage(self) -> None:
        missing = "/definitely-not-a-turity-directory"
        # Enter submits invalid path -> popup shown -> Enter dismisses popup -> Ctrl+C exits
        key_iter = iter([*missing, "\r", "\r", "\x03"])
        frames: list[tuple[str, str | None, tuple[str, str, str] | None]] = []

        def fake_show(console, status, state, directory_path=None, notice=None):
            frames.append((state, directory_path, notice))

        con = make_console()
        with (
            patch.object(homepage, "get_system_status", return_value=STATUS),
            patch.object(homepage, "_show_homepage", side_effect=fake_show),
        ):
            homepage.run_homepage(
                console=con,
                key_reader=lambda: next(key_iter),
            )

        popup_text = con.export_text()
        self.assertIn("INVALID DIRECTORY", popup_text)
        self.assertIn("does not exist", popup_text)
        self.assertEqual(frames[-1][0], STATE_INPUT)
        self.assertEqual(frames[-1][1], missing)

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
            called: list[Path] = []

            def fake_scan(path: Path, *, console=None, key_reader=None) -> ScanResult:
                called.append(path)
                return ScanResult(
                    scan_id="TR-002",
                    status=STATUS_DONE,
                    directory_name=path.name,
                    directory_path=str(path),
                    total_files=1,
                    discovered_files=1,
                    tech_stack=["Python"],
                    languages=["Python"],
                    duration_seconds=0,
                    skipped_files=0,
                    warnings=[],
                )

            with (
                patch.object(homepage, "get_system_status", return_value=STATUS),
                patch.object(homepage.keys, "is_tty", return_value=False),
                patch.object(
                    homepage.keys,
                    "read_line",
                    side_effect=[target, EOFError],
                ),
                patch.object(homepage, "_show_homepage") as show,
            ):
                homepage.run_homepage(console=make_console(), scan_runner=fake_scan)

            self.assertEqual(called, [Path(target)])
            show.assert_any_call(
                ANY,
                STATUS,
                STATE_INPUT,
                directory_path=target,
                notice=(
                    "Scan #TR-002 complete — 1 files analyzed.",
                    "success",
                    "Scan complete",
                ),
            )

    def test_ignored_keys_skip_redraw_and_layout_show_avoids_clear_on_tty(self) -> None:
        key_iter = iter(["\x1b[200~", "a", "\x1b[A", "\x1b[201~", "\x03"])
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

        self.assertEqual(values, ["", "a"])

        tty_con = make_console()
        with (
            patch.object(type(tty_con), "is_terminal", property(lambda _self: True)),
            patch.object(tty_con, "clear") as clear_mock,
            patch.object(tty_con, "control") as control_mock,
            patch.object(tty_con, "print") as print_mock,
        ):
            layout.show(tty_con, "frame")
            clear_mock.assert_not_called()
            control_mock.assert_called_once()
            print_mock.assert_called_once_with("frame", height=34, end="")

    def test_run_homepage_uses_saved_theme_when_console_not_provided(self) -> None:
        con = make_console()
        with (
            patch.object(homepage, "get_system_status", return_value=STATUS),
            patch.object(homepage, "_show_homepage"),
            patch.object(
                homepage.theme, "load_saved_theme_key", return_value="light"
            ) as load_theme,
            patch.object(
                homepage.theme, "make_console", return_value=con
            ) as make_console_mock,
        ):
            homepage.run_homepage(key_reader=lambda: "\x03")

        load_theme.assert_called_once_with()
        make_console_mock.assert_called_once_with("light")

    def test_injected_console_skips_loading_saved_theme(self) -> None:
        con = make_console()
        with (
            patch.object(homepage, "get_system_status", return_value=STATUS),
            patch.object(homepage, "_show_homepage"),
            patch.object(homepage.theme, "load_saved_theme_key") as load_theme,
        ):
            homepage.run_homepage(console=con, key_reader=lambda: "\x03")

        load_theme.assert_not_called()

    def test_enter_on_homepage_invokes_scan_runner_and_returns_to_homepage(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            target = str(Path(tmpdir))
            key_iter = iter([*target, "\r", "\x03"])
            frames: list[tuple[str, str | None, tuple[str, str, str] | None]] = []
            called_with: list[tuple[Path, object, object]] = []

            def fake_show(console, status, state, directory_path=None, notice=None):
                frames.append((state, directory_path, notice))

            def fake_scan(path: Path, *, console=None, key_reader=None) -> ScanResult:
                called_with.append((path, console, key_reader))
                return ScanResult(
                    scan_id="TR-001",
                    status=STATUS_DONE,
                    directory_name=path.name,
                    directory_path=str(path),
                    total_files=5,
                    discovered_files=5,
                    tech_stack=["Python"],
                    languages=["Python"],
                    duration_seconds=1,
                    skipped_files=0,
                    warnings=[],
                )

            con = make_console()
            with (
                patch.object(homepage, "get_system_status", return_value=STATUS),
                patch.object(homepage, "_show_homepage", side_effect=fake_show),
            ):
                homepage.run_homepage(
                    console=con,
                    key_reader=lambda: next(key_iter),
                    scan_runner=fake_scan,
                )

            self.assertEqual(len(called_with), 1)
            self.assertEqual(called_with[0][0], Path(target))
            self.assertIs(called_with[0][1], con)
            self.assertIsNotNone(called_with[0][2])
            self.assertEqual(frames[-1][0], STATE_INPUT)
            self.assertIsNotNone(frames[-1][2])
            self.assertIn("TR-001", frames[-1][2][0])

    def test_unreadable_directory_blocks_scan_start_with_popup(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            target = str(Path(tmpdir))
            key_iter = iter([*target, "\r", "\r", "\x03"])
            frames: list[tuple[str, str | None, tuple[str, str, str] | None]] = []
            scan_called = False

            def fake_show(console, status, state, directory_path=None, notice=None):
                frames.append((state, directory_path, notice))

            def fake_scan(*_args, **_kwargs):
                nonlocal scan_called
                scan_called = True
                return None

            con = make_console()
            with (
                patch.object(homepage, "get_system_status", return_value=STATUS),
                patch.object(homepage, "_show_homepage", side_effect=fake_show),
                patch.object(homepage.os, "access", return_value=False),
            ):
                homepage.run_homepage(
                    console=con,
                    key_reader=lambda: next(key_iter),
                    scan_runner=fake_scan,
                )

            self.assertFalse(scan_called)
            self.assertIn("ACCESS DENIED", con.export_text())
            self.assertEqual(frames[-1][0], STATE_INPUT)


    def test_history_shortcut_opens_history_when_input_is_empty(self) -> None:
        con = make_console()
        calls: list[tuple[object, object]] = []

        def fake_history(console, *, key_reader=None):
            calls.append((console, key_reader))

        key_iter = iter(["h", "\x03"])
        with (
            patch.object(homepage, "get_system_status", return_value=STATUS),
            patch.object(homepage, "_show_homepage"),
        ):
            homepage.run_homepage(
                console=con,
                key_reader=lambda: next(key_iter),
                history_runner=fake_history,
            )

        self.assertEqual(len(calls), 1)
        self.assertIs(calls[0][0], con)

    def test_h_is_typed_when_directory_input_has_text(self) -> None:
        values: list[str | None] = []
        history_called = False

        def fake_show(console, status, state, directory_path=None, notice=None):
            values.append(directory_path)

        def fake_history(*args, **kwargs):
            nonlocal history_called
            history_called = True

        key_iter = iter(["a", "h", "\x03"])
        with (
            patch.object(homepage, "get_system_status", return_value=STATUS),
            patch.object(homepage, "_show_homepage", side_effect=fake_show),
        ):
            homepage.run_homepage(
                console=make_console(),
                key_reader=lambda: next(key_iter),
                history_runner=fake_history,
            )

        self.assertIn("ah", values)
        self.assertFalse(history_called)

    def test_settings_shortcut_opens_settings_and_refreshes_on_save(self) -> None:
        con = make_console()
        calls: list[tuple[object, object]] = []
        frames: list[tuple[str, str | None, tuple[str, str, str] | None]] = []

        def fake_show(console, status, state, directory_path=None, notice=None):
            frames.append((state, directory_path, notice))

        def fake_settings(*, console=None, key_reader=None):
            calls.append((console, key_reader))
            return {"username": "Raka", "theme": "Light"}

        key_iter = iter(["?", "\x03"])
        with (
            patch.object(homepage, "get_system_status", return_value=STATUS) as status_mock,
            patch.object(homepage, "_show_homepage", side_effect=fake_show),
        ):
            homepage.run_homepage(
                console=con,
                key_reader=lambda: next(key_iter),
                settings_runner=fake_settings,
            )

        self.assertEqual(len(calls), 1)
        self.assertIs(calls[0][0], con)
        self.assertEqual(status_mock.call_count, 2)
        self.assertEqual(frames[-1][2], ("Settings saved.", "success", "Settings"))
        self.assertEqual(
            con.get_style("t.screen").bgcolor.name,
            homepage.theme.PALETTES["light"]["bg"],
        )


if __name__ == "__main__":
    unittest.main()
