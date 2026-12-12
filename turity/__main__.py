"""CLI entry point for running Turity (`python -m turity`)."""

from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path


def _ensure_local_venv() -> None:
    """Re-exec with the repo's local virtualenv if dependencies are missing."""
    if importlib.util.find_spec("rich") is not None:
        return
    if os.environ.get("TURITY_VENV_REEXEC") == "1":
        return

    repo_root = Path(__file__).resolve().parents[1]
    candidates = [
        repo_root / "bin" / "python",
        repo_root / "bin" / "python3",
        repo_root / "Scripts" / "python.exe",
    ]
    current_exe = os.path.abspath(sys.executable)
    for candidate in candidates:
        if candidate.is_file() and os.path.abspath(str(candidate)) != current_exe:
            os.environ["TURITY_VENV_REEXEC"] = "1"
            os.execv(str(candidate), [str(candidate), "-m", "turity", *sys.argv[1:]])


def main() -> int:
    """Run the Turity application."""
    _ensure_local_venv()
    from turity.features.setup_wizard import run_setup_wizard

    try:
        result = run_setup_wizard()
    except KeyboardInterrupt:
        return 130
    return 0 if result is not None else 130


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
