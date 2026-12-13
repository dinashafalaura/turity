"""Interactive gallery for every shared UI component.

    python -m turity.shared.ui.demo
    python -m turity.shared.ui.demo --check
    python -m turity.shared.ui.demo --check --width 80 --height 24

The check mode renders every page without needing a real terminal, so it can
run in CI or before a pull request.
"""

from __future__ import annotations

import argparse

from rich.console import Console
from rich.theme import Theme

from turity.shared.ui import keys, layout, theme
from turity.shared.ui.demo.fixtures import SAMPLE_FINDINGS, SAMPLE_HISTORY
from turity.shared.ui.demo.pages import _frame, _pages


def run_check(theme_key, width, height):
    pages = _pages(theme_key, width, height)
    console = Console(
        record=True,
        width=width,
        height=height,
        force_terminal=False,
        theme=Theme(theme.build_styles(theme_key)),
    )
    for name, body in pages.items():
        console.print(
            _frame(body, name, [("←/→", "Page"), ("Esc", "Quit")], width=width, height=height),
            height=height,
        )
        rendered = console.export_text()
        if not rendered.strip():
            raise SystemExit(f"Page rendered empty: {name}")
        print(f"  OK  {name:<12} {len(rendered.strip().splitlines()):>2} lines")
    print(
        f"\nOK: {len(pages)} pages rendered at {width}x{height} "
        f"using theme '{theme_key}'."
    )

def run_interactive(theme_key):
    console = theme.make_console(theme_key)
    pages = _pages(theme_key, console.width, console.height)
    names = list(pages)
    index = 0
    try:
        while True:
            frame = _frame(
                pages[names[index]],
                names[index],
                [("←/→", "Page"), ("Esc", "Quit")],
                width=console.width,
                height=console.height,
            )
            layout.show(console, frame)
            pressed = keys.read_key()
            if pressed == keys.ESC:
                return
            if pressed in (keys.RIGHT, keys.DOWN, "l", "j"):
                index = (index + 1) % len(names)
            elif pressed in (keys.LEFT, keys.UP, "h", "k"):
                index = (index - 1) % len(names)
    except KeyboardInterrupt:
        return
    finally:
        console.clear()

def main(argv=None):
    parser = argparse.ArgumentParser(description="Turity shared UI gallery")
    parser.add_argument("--check", action="store_true", help="render all pages and exit")
    parser.add_argument("--theme", default=theme.DEFAULT_THEME)
    parser.add_argument("--width", type=int, default=100)
    parser.add_argument("--height", type=int, default=34)
    arguments = parser.parse_args(argv)

    theme_key = theme.resolve_theme_key(arguments.theme)
    if arguments.check:
        run_check(theme_key, arguments.width, arguments.height)
    else:
        run_interactive(theme_key)

__all__ = [
    "SAMPLE_FINDINGS",
    "SAMPLE_HISTORY",
    "main",
    "run_check",
    "run_interactive",
]
