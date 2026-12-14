"""CLI entry point for running Turity (`python -m turity`)."""

from __future__ import annotations

import argparse
from collections.abc import Callable

from turity.features.homepage import run_homepage
from turity.features.setup_wizard import run_setup_wizard
from turity.shared import database


def main(
    argv: list[str] | None = None,
    setup_runner: Callable[[], dict[str, object] | None] = run_setup_wizard,
    homepage_runner: Callable[[], None] = run_homepage,
    setup_required: Callable[[], bool] = database.setup_required,
) -> int:
    """Run first-time setup when needed, then open the homepage."""
    parser = argparse.ArgumentParser(
        prog="turity",
        description="Terminal-based static code scanner.",
    )
    parser.add_argument(
        "--setup",
        action="store_true",
        help="Run the setup wizard even if setup is already complete.",
    )
    args = parser.parse_args(argv)

    try:
        if args.setup or setup_required():
            if setup_runner() is None:
                return 130
        homepage_runner()
    except (KeyboardInterrupt, EOFError):
        return 130
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
