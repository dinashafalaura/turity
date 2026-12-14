"""Mocked unit tests for Windows console input and SIGINT wakeup paths."""

from __future__ import annotations

import threading
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from turity.features.scanner.ui import scanning_screen
from turity.shared.ui import keys


class _FakeSigintEvent:
    def __init__(self, *, set_on_wait: bool) -> None:
        self._set = False
        self._set_on_wait = set_on_wait

    def is_set(self) -> bool:
        return self._set

    def wait(self, _timeout: float) -> bool:
        if self._set_on_wait:
            self._set = True
        return self._set


class WindowsInputTests(unittest.TestCase):
    def test_has_pending_input_uses_msvcrt_on_windows(self) -> None:
        fake_msvcrt = SimpleNamespace(kbhit=lambda: True)
        with (
            patch.object(keys, "msvcrt", fake_msvcrt),
            patch.object(keys, "is_tty", return_value=True),
            patch.object(
                keys.select,
                "select",
                side_effect=AssertionError("select.select must not be called on Windows"),
            ),
        ):
            self.assertTrue(keys.has_pending_input())

    def test_scan_poll_uses_windows_key_check_without_select(self) -> None:
        event = threading.Event()
        with (
            patch.object(scanning_screen, "_IS_WINDOWS", True),
            patch.object(scanning_screen.keys, "has_pending_input", return_value=True),
            patch.object(scanning_screen.keys, "read_key", return_value=keys.ENTER),
            patch.object(
                scanning_screen.select,
                "select",
                side_effect=AssertionError("select.select must not be called on Windows"),
            ),
        ):
            self.assertEqual(scanning_screen._poll_tty_key(None, event, 0.01), keys.ENTER)

    def test_windows_sigint_wait_returns_ctrl_c(self) -> None:
        fake_event = _FakeSigintEvent(set_on_wait=True)
        with (
            patch.object(scanning_screen, "_IS_WINDOWS", True),
            patch.object(scanning_screen.keys, "has_pending_input", return_value=False),
        ):
            self.assertEqual(
                scanning_screen._poll_tty_key(None, fake_event, 0.01),
                keys.CTRL_C,
            )

    def test_windows_poll_timeout_returns_none(self) -> None:
        fake_event = _FakeSigintEvent(set_on_wait=False)
        with (
            patch.object(scanning_screen, "_IS_WINDOWS", True),
            patch.object(scanning_screen.keys, "has_pending_input", return_value=False),
        ):
            self.assertIsNone(scanning_screen._poll_tty_key(None, fake_event, 0.01))


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
