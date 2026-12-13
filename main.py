"""Root entry point for running Turity (`python3 main.py`)."""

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

    repo_root = Path(__file__).resolve().parent
    candidates = [
        repo_root / "bin" / "python",
        repo_root / "bin" / "python3",
        repo_root / "Scripts" / "python.exe",
    ]
    current_exe = os.path.abspath(sys.executable)
    for candidate in candidates:
        if candidate.is_file() and os.path.abspath(str(candidate)) != current_exe:
            os.environ["TURITY_VENV_REEXEC"] = "1"
            os.execv(str(candidate), [str(candidate), str(Path(__file__).resolve()), *sys.argv[1:]])


if __name__ == "__main__":
    _ensure_local_venv()
    from turity.__main__ import main

    raise SystemExit(main())
