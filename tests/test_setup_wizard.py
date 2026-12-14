"""Orchestration tests for turity.features.setup_wizard.wizard."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from turity.features.setup_wizard.wizard import run_setup_wizard


class TestSetupWizard(unittest.TestCase):
    def test_happy_path_runs_username_theme_permission_in_order(self) -> None:
        call_order: list[str] = []

        def username_runner() -> str:
            call_order.append("username")
            return "Asep"

        def theme_runner() -> str:
            call_order.append("theme")
            return "Dark"

        def permission_runner(target: Path) -> tuple[bool, bool, bool]:
            call_order.append("permission")
            self.assertTrue(target.is_absolute())
            return (True, True, False)

        with (
            tempfile.TemporaryDirectory() as tmpdir,
            patch("turity.features.setup_wizard.wizard.database.ensure_database") as ensure_mock,
            patch("turity.features.setup_wizard.wizard.database.update_config") as update_mock,
            patch(
                "turity.features.setup_wizard.wizard.database.mark_setup_complete",
                side_effect=lambda: call_order.append("mark"),
            ) as complete_mock,
        ):
            result = run_setup_wizard(
                username_runner=username_runner,
                theme_runner=theme_runner,
                permission_runner=permission_runner,
                project_dir=Path(tmpdir),
            )

        ensure_mock.assert_called_once()
        update_mock.assert_called_once_with({"username": "Asep", "theme": "Dark"})
        complete_mock.assert_called_once_with()
        self.assertEqual(call_order, ["username", "theme", "permission", "mark"])
        self.assertEqual(
            result,
            {
                "username": "Asep",
                "theme": "Dark",
                "permissions": (True, True, False),
            },
        )

    def test_esc_from_permission_returns_to_theme_not_username(self) -> None:
        username_mock = Mock(side_effect=["Asep"])
        theme_mock = Mock(side_effect=["Dark", "Light"])
        permission_mock = Mock(side_effect=[None, (True, True, False)])

        with (
            tempfile.TemporaryDirectory() as tmpdir,
            patch("turity.features.setup_wizard.wizard.database.ensure_database"),
            patch("turity.features.setup_wizard.wizard.database.update_config"),
            patch(
                "turity.features.setup_wizard.wizard.database.mark_setup_complete"
            ) as complete_mock,
        ):
            result = run_setup_wizard(
                username_runner=username_mock,
                theme_runner=theme_mock,
                permission_runner=permission_mock,
                project_dir=Path(tmpdir),
            )

        complete_mock.assert_called_once_with()
        self.assertEqual(username_mock.call_count, 1)
        self.assertEqual(theme_mock.call_count, 2)
        self.assertEqual(permission_mock.call_count, 2)
        self.assertEqual(
            result,
            {
                "username": "Asep",
                "theme": "Light",
                "permissions": (True, True, False),
            },
        )

    def test_esc_from_theme_returns_to_username(self) -> None:
        username_mock = Mock(side_effect=["Asep", "Budi"])
        theme_mock = Mock(side_effect=[None, "Dark"])
        permission_mock = Mock(side_effect=[(True, True, False)])

        with (
            tempfile.TemporaryDirectory() as tmpdir,
            patch("turity.features.setup_wizard.wizard.database.ensure_database"),
            patch("turity.features.setup_wizard.wizard.database.update_config"),
            patch(
                "turity.features.setup_wizard.wizard.database.mark_setup_complete"
            ) as complete_mock,
        ):
            result = run_setup_wizard(
                username_runner=username_mock,
                theme_runner=theme_mock,
                permission_runner=permission_mock,
                project_dir=Path(tmpdir),
            )

        complete_mock.assert_called_once_with()
        self.assertEqual(username_mock.call_count, 2)
        self.assertEqual(theme_mock.call_count, 2)
        self.assertEqual(permission_mock.call_count, 1)
        self.assertEqual(result["username"], "Budi")

    def test_cancelled_wizard_does_not_mark_setup_complete(self) -> None:
        with (
            tempfile.TemporaryDirectory() as tmpdir,
            patch("turity.features.setup_wizard.wizard.database.ensure_database"),
            patch("turity.features.setup_wizard.wizard.database.update_config"),
            patch(
                "turity.features.setup_wizard.wizard.database.mark_setup_complete"
            ) as complete_mock,
        ):
            result = run_setup_wizard(
                username_runner=lambda: None,
                theme_runner=lambda: "Dark",
                permission_runner=lambda _target: (True, True, False),
                project_dir=Path(tmpdir),
            )

        self.assertIsNone(result)
        complete_mock.assert_not_called()

    def test_blocked_permission_tuple_fails_closed(self) -> None:
        for blocked in ((True, False, False), (False, True, False)):
            with self.subTest(blocked=blocked):
                username_mock = Mock(side_effect=["Asep"])
                theme_mock = Mock(side_effect=["Dark"])
                permission_mock = Mock(side_effect=[blocked])

                with (
                    tempfile.TemporaryDirectory() as tmpdir,
                    patch("turity.features.setup_wizard.wizard.database.ensure_database"),
                    patch("turity.features.setup_wizard.wizard.database.update_config"),
                    patch(
                        "turity.features.setup_wizard.wizard.database.mark_setup_complete"
                    ) as complete_mock,
                ):
                    result = run_setup_wizard(
                        username_runner=username_mock,
                        theme_runner=theme_mock,
                        permission_runner=permission_mock,
                        project_dir=Path(tmpdir),
                    )

                self.assertIsNone(result)
                complete_mock.assert_not_called()
                self.assertEqual(theme_mock.call_count, 1)
                self.assertEqual(permission_mock.call_count, 1)

    def test_elevated_permission_tuple_fails_closed(self) -> None:
        username_mock = Mock(side_effect=["Asep"])
        theme_mock = Mock(side_effect=["Dark"])
        permission_mock = Mock(side_effect=[(True, True, True)])

        with (
            tempfile.TemporaryDirectory() as tmpdir,
            patch("turity.features.setup_wizard.wizard.database.ensure_database"),
            patch("turity.features.setup_wizard.wizard.database.update_config"),
            patch(
                "turity.features.setup_wizard.wizard.database.mark_setup_complete"
            ) as complete_mock,
        ):
            result = run_setup_wizard(
                username_runner=username_mock,
                theme_runner=theme_mock,
                permission_runner=permission_mock,
                project_dir=Path(tmpdir),
            )

        self.assertIsNone(result)
        complete_mock.assert_not_called()
        self.assertEqual(theme_mock.call_count, 1)
        self.assertEqual(permission_mock.call_count, 1)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
