"""Shared terminal UI for all Turity features.

    from turity.shared.ui import theme, layout, components, keys, doto

See demo.py for every component on screen:
    python -m turity.shared.ui.demo
    python -m turity.shared.ui.demo --check   # non-interactive verification
"""

from turity.shared.ui import components, doto, keys, layout, theme

UI_VERSION = "1.0"

__all__ = ["components", "doto", "keys", "layout", "theme", "UI_VERSION"]
