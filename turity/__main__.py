"""CLI entry point for running Turity (`python -m turity`)."""

from __future__ import annotations

from turity.features.setup_wizard import run_setup_wizard


def main() -> int:
    try:
        result = run_setup_wizard()
    except KeyboardInterrupt:
        return 130
    return 0 if result is not None else 130


if __name__ == "__main__":
    raise SystemExit(main())
