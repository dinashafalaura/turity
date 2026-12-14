"""Unit tests for the CLI entrypoint (`turity.__main__`)."""

from __future__ import annotations

import unittest

from turity.__main__ import main


class EntrypointTests(unittest.TestCase):
    def test_first_run_runs_setup_then_homepage(self) -> None:
        calls: list[str] = []

        def setup() -> dict[str, object]:
            calls.append("setup")
            return {"username": "Asep"}

        def homepage() -> None:
            calls.append("homepage")

        code = main(
            argv=[],
            setup_runner=setup,
            homepage_runner=homepage,
            setup_required=lambda: True,
        )

        self.assertEqual(code, 0)
        self.assertEqual(calls, ["setup", "homepage"])

    def test_configured_launch_skips_setup(self) -> None:
        calls: list[str] = []

        def setup() -> dict[str, object]:
            calls.append("setup")
            return {"username": "Asep"}

        def homepage() -> None:
            calls.append("homepage")

        code = main(
            argv=[],
            setup_runner=setup,
            homepage_runner=homepage,
            setup_required=lambda: False,
        )

        self.assertEqual(code, 0)
        self.assertEqual(calls, ["homepage"])

    def test_wizard_cancelled_returns_130_without_opening_homepage(self) -> None:
        calls: list[str] = []

        def setup() -> None:
            calls.append("setup")
            return None

        def homepage() -> None:
            calls.append("homepage")

        code = main(
            argv=[],
            setup_runner=setup,
            homepage_runner=homepage,
            setup_required=lambda: True,
        )

        self.assertEqual(code, 130)
        self.assertEqual(calls, ["setup"])

    def test_setup_flag_forces_wizard_on_configured_install(self) -> None:
        calls: list[str] = []

        def setup() -> dict[str, object]:
            calls.append("setup")
            return {"username": "Asep"}

        def homepage() -> None:
            calls.append("homepage")

        code = main(
            argv=["--setup"],
            setup_runner=setup,
            homepage_runner=homepage,
            setup_required=lambda: False,
        )

        self.assertEqual(code, 0)
        self.assertEqual(calls, ["setup", "homepage"])

    def test_keyboard_interrupt_in_wizard_returns_130(self) -> None:
        calls: list[str] = []

        def setup() -> dict[str, object]:
            calls.append("setup")
            raise KeyboardInterrupt

        def homepage() -> None:
            calls.append("homepage")

        code = main(
            argv=[],
            setup_runner=setup,
            homepage_runner=homepage,
            setup_required=lambda: True,
        )

        self.assertEqual(code, 130)
        self.assertEqual(calls, ["setup"])

    def test_eof_in_wizard_returns_130(self) -> None:
        calls: list[str] = []

        def setup() -> dict[str, object]:
            calls.append("setup")
            raise EOFError

        def homepage() -> None:
            calls.append("homepage")

        code = main(
            argv=[],
            setup_runner=setup,
            homepage_runner=homepage,
            setup_required=lambda: True,
        )

        self.assertEqual(code, 130)
        self.assertEqual(calls, ["setup"])

    def test_keyboard_interrupt_in_homepage_returns_130(self) -> None:
        def homepage() -> None:
            raise KeyboardInterrupt

        code = main(
            argv=[],
            setup_runner=lambda: {"username": "Asep"},
            homepage_runner=homepage,
            setup_required=lambda: False,
        )

        self.assertEqual(code, 130)

    def test_unknown_flag_exits_with_code_2(self) -> None:
        with self.assertRaises(SystemExit) as ctx:
            main(argv=["--nope"])

        self.assertEqual(ctx.exception.code, 2)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
