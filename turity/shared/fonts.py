"""Shared font asset lookup and user-font installer for Turity.

Figma (`2257:2` § 02) pairs two SIL Open Font License typefaces:
- `Doto` (Black / Bold, `ROND=0` sharp squares) for display headings & PDF headers
- `JetBrains Mono` (Regular / Medium / Bold) for terminal UI & code snippets

Usage from feature modules (e.g. `fpdf2` PDF exporter):
    from turity.shared.fonts import get_font_path
    pdf.add_font("Doto", style="B", fname=str(get_font_path("display")))
    pdf.add_font("JetBrainsMono", style="", fname=str(get_font_path("mono_regular")))

CLI for teammates cloning the repository:
    python -m turity.shared.fonts --check
    python -m turity.shared.fonts --install
"""

from __future__ import annotations

import argparse
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

FONTS_DIR = Path(__file__).resolve().parent / "assets" / "fonts"

DOTO_BLACK_TTF = FONTS_DIR / "Doto-Black.ttf"
DOTO_BOLD_TTF = FONTS_DIR / "Doto-Bold.ttf"
JETBRAINS_REGULAR_TTF = FONTS_DIR / "JetBrainsMono-Regular.ttf"
JETBRAINS_MEDIUM_TTF = FONTS_DIR / "JetBrainsMono-Medium.ttf"
JETBRAINS_BOLD_TTF = FONTS_DIR / "JetBrainsMono-Bold.ttf"

FONT_FILES: dict[str, Path] = {
    "display": DOTO_BLACK_TTF,
    "display_bold": DOTO_BOLD_TTF,
    "mono_regular": JETBRAINS_REGULAR_TTF,
    "mono_medium": JETBRAINS_MEDIUM_TTF,
    "mono_bold": JETBRAINS_BOLD_TTF,
}

TERMINAL_FONT_FAMILY = (
    "'JetBrainsMono Nerd Font Mono', 'JetBrains Mono', monospace"
)

_TTF_MAGIC_HEADERS = (b"\x00\x01\x00\x00", b"true", b"OTTO")


def get_font_path(role: str = "mono_regular") -> Path:
    """Return the bundled `.ttf` path for ``role``.

    Supported roles: ``"display"``, ``"display_bold"``, ``"mono_regular"``,
    ``"mono_medium"``, ``"mono_bold"``.
    """
    if role not in FONT_FILES:
        valid = ", ".join(sorted(FONT_FILES))
        raise KeyError(f"Unknown font role {role!r}. Expected one of: {valid}")
    path = FONT_FILES[role]
    if not path.is_file():
        raise FileNotFoundError(f"Bundled font file is missing: {path}")
    return path


def is_valid_font_file(path: Path) -> bool:
    """Verify ``path`` exists, is non-empty, and starts with a TrueType/OpenType header."""
    if not path.is_file():
        return False
    try:
        with open(path, "rb") as handle:
            magic = handle.read(4)
        return len(magic) == 4 and magic in _TTF_MAGIC_HEADERS and path.stat().st_size > 1024
    except OSError:
        return False


def check_bundled_fonts() -> dict[str, bool]:
    """Return ``{role: is_valid}`` for every bundled font role."""
    return {role: is_valid_font_file(path) for role, path in FONT_FILES.items()}


def default_user_font_dir() -> Path:
    """Return the per-user font installation directory for the current OS."""
    system = platform.system().lower()
    home = Path.home()
    if system == "darwin":
        return home / "Library" / "Fonts"
    if system == "windows":
        local_app = os.environ.get("LOCALAPPDATA")
        base = Path(local_app) if local_app else (home / "AppData" / "Local")
        return base / "Microsoft" / "Windows" / "Fonts"
    xdg_data = os.environ.get("XDG_DATA_HOME")
    data_root = Path(xdg_data) if xdg_data else (home / ".local" / "share")
    return data_root / "fonts" / "turity"


def install_user_fonts(
    target_dir: Path | None = None,
    *,
    refresh_cache: bool = True,
) -> list[Path]:
    """Copy bundled `Doto` and `JetBrains Mono` `.ttf` files into ``target_dir``."""
    status = check_bundled_fonts()
    missing = [role for role, ok in status.items() if not ok]
    if missing:
        raise FileNotFoundError(f"Invalid or missing bundled fonts for roles: {missing}")

    dest_dir = Path(target_dir) if target_dir is not None else default_user_font_dir()
    dest_dir.mkdir(parents=True, exist_ok=True)

    installed: list[Path] = []
    seen_sources: set[Path] = set()
    for src in FONT_FILES.values():
        if src in seen_sources:
            continue
        seen_sources.add(src)
        target = dest_dir / src.name
        shutil.copy2(src, target)
        installed.append(target)

    if refresh_cache and shutil.which("fc-cache"):
        subprocess.run(
            ["fc-cache", "-f", str(dest_dir)],
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    return installed


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Check or install Turity's bundled Doto & JetBrains Mono fonts."
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify all bundled .ttf font assets exist and have valid headers.",
    )
    parser.add_argument(
        "--install",
        action="store_true",
        help="Install bundled Doto & JetBrains Mono fonts into the user font folder.",
    )
    parser.add_argument(
        "--target-dir",
        type=Path,
        default=None,
        help="Override target directory for --install.",
    )
    args = parser.parse_args(argv)

    if args.install:
        installed = install_user_fonts(args.target_dir)
        print(f"Installed {len(installed)} fonts to {installed[0].parent}:")
        for item in installed:
            print(f"  - {item.name}")
        return 0

    results = check_bundled_fonts()
    all_ok = all(results.values())
    for role, ok in results.items():
        mark = "OK" if ok else "MISSING"
        print(f"[{mark}] {role:13s} -> {FONT_FILES[role]}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
