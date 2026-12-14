"""Unit tests for Homepage keyboard shortcut mapping."""

from __future__ import annotations

import unittest

from turity.features.homepage.logic.navigation_shortcut import (
    ACTION_CANCEL_SCAN,
    ACTION_EXIT_APPLICATION,
    ACTION_OPEN_HISTORY,
    ACTION_OPEN_SETTINGS,
    ACTION_START_SCAN,
    STATE_INPUT,
    STATE_READY,
    STATE_SCANNING,
    get_interrupt_action,
    get_shortcut_action,
)
from turity.shared.ui import keys


class NavigationShortcutTests(unittest.TestCase):
    def test_enter_in_ready_requests_scan(self) -> None:
        self.assertEqual(
            get_shortcut_action(keys.ENTER, STATE_READY),
            ACTION_START_SCAN,
        )

    def test_history_and_settings_in_ready_request_navigation(self) -> None:
        self.assertEqual(
            get_shortcut_action("h", STATE_READY),
            ACTION_OPEN_HISTORY,
        )
        self.assertEqual(
            get_shortcut_action("?", STATE_READY),
            ACTION_OPEN_SETTINGS,
        )

    def test_enter_history_and_settings_are_inactive_during_input(self) -> None:
        for key in (keys.ENTER, "h", "?"):
            with self.subTest(key=key):
                self.assertIsNone(get_shortcut_action(key, STATE_INPUT))

    def test_enter_history_and_settings_are_inactive_during_scan(self) -> None:
        for key in (keys.ENTER, "h", "?"):
            with self.subTest(key=key):
                self.assertIsNone(get_shortcut_action(key, STATE_SCANNING))

    def test_unknown_key_does_not_request_an_action(self) -> None:
        self.assertIsNone(get_shortcut_action("x", STATE_READY))
        self.assertIsNone(get_shortcut_action("ctrl+c", STATE_SCANNING))

    def test_keyboard_interrupt_action_depends_on_state(self) -> None:
        self.assertEqual(
            get_interrupt_action(STATE_SCANNING),
            ACTION_CANCEL_SCAN,
        )
        self.assertEqual(
            get_interrupt_action(STATE_INPUT),
            ACTION_EXIT_APPLICATION,
        )
        self.assertEqual(
            get_interrupt_action(STATE_READY),
            ACTION_EXIT_APPLICATION,
        )

    def test_unknown_state_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            get_shortcut_action(keys.ENTER, "unknown")
        with self.assertRaises(ValueError):
            get_interrupt_action("unknown")


if __name__ == "__main__":
    unittest.main()
