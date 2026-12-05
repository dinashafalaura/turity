"""Color palettes for the 4 terminal themes in the Figma design.

Components only use the style names below ("t.text", "t.sev.crit", ...),
never raw hex colors, so switching theme only means building a new console.
"""

from rich.console import Console
from rich.theme import Theme

from turity.shared.constants import THEMES

DEFAULT_THEME = "dark"

PALETTES = {
    "dark": {
        "bg": "#121212",
        "bar": "#181819",
        "surface": "#1b1b1d",
        "raised": "#26262a",
        "border": "#3a3a3e",
        "border_strong": "#8a8a90",
        "text": "#e4e4e7",
        "muted": "#8a8a90",
        "faint": "#52525b",
        "accent": "#ff0000",
        "on_accent": "#ffffff",
        "info": "#38bdf8",
        "info_bg": "#082f49",
        "flag_fg": "#fca5a5",
        "flag_bg": "#2d0a0a",
        "crit": ("#fca5a5", "#450a0a"),
        "high": ("#f87171", "#2d0a0a"),
        "med": ("#fcd34d", "#422006"),
        "low": ("#cbd5e1", "#1e293b"),
        "syntax": "monokai",
    },
    "light": {
        "bg": "#f4f4f5",
        "bar": "#e4e4e7",
        "surface": "#ffffff",
        "raised": "#e4e4e7",
        "border": "#d4d4d8",
        "border_strong": "#71717a",
        "text": "#18181b",
        "muted": "#52525b",
        "faint": "#a1a1aa",
        "accent": "#e00000",
        "on_accent": "#ffffff",
        "info": "#0369a1",
        "info_bg": "#e0f2fe",
        "flag_fg": "#991b1b",
        "flag_bg": "#fee2e2",
        "crit": ("#991b1b", "#fecaca"),
        "high": ("#b91c1c", "#fee2e2"),
        "med": ("#92400e", "#fef3c7"),
        "low": ("#334155", "#e2e8f0"),
        "syntax": "default",
    },
    "dark_inverted": {
        "bg": "#000000",
        "bar": "#000000",
        "surface": "#000000",
        "raised": "#262626",
        "border": "#ffffff",
        "border_strong": "#ffffff",
        "text": "#ffffff",
        "muted": "#d4d4d4",
        "faint": "#737373",
        "accent": "#ffffff",
        "on_accent": "#000000",
        "info": "#ffffff",
        "info_bg": "#262626",
        "flag_fg": "#000000",
        "flag_bg": "#ffffff",
        "crit": ("#000000", "#ffffff"),
        "high": ("#000000", "#d4d4d4"),
        "med": ("#ffffff", "#525252"),
        "low": ("#ffffff", "#262626"),
        "syntax": "bw",
    },
    "light_inverted": {
        "bg": "#ffffff",
        "bar": "#ffffff",
        "surface": "#ffffff",
        "raised": "#e4e4e7",
        "border": "#000000",
        "border_strong": "#000000",
        "text": "#000000",
        "muted": "#3f3f46",
        "faint": "#a1a1aa",
        "accent": "#000000",
        "on_accent": "#ffffff",
        "info": "#000000",
        "info_bg": "#e4e4e7",
        "flag_fg": "#ffffff",
        "flag_bg": "#000000",
        "crit": ("#ffffff", "#000000"),
        "high": ("#000000", "#a1a1aa"),
        "med": ("#000000", "#e4e4e7"),
        "low": ("#000000", "#f4f4f5"),
        "syntax": "bw",
    },
}


def get_palette(theme_key):
    """Return the palette dict. Unknown keys fall back to the dark theme."""
    return PALETTES.get(theme_key, PALETTES[DEFAULT_THEME])


def build_styles(theme_key):
    p = get_palette(theme_key)
    styles = {
        "t.screen": f"{p['text']} on {p['bg']}",
        "t.bar": f"{p['muted']} on {p['bar']}",
        "t.surface": f"{p['text']} on {p['surface']}",
        "t.selected": f"on {p['raised']}",
        "t.text": p["text"],
        "t.title": f"bold {p['text']}",
        "t.muted": p["muted"],
        "t.faint": p["faint"],
        "t.label": f"bold {p['muted']}",
        "t.accent": p["accent"],
        "t.info": p["info"],
        "t.border": p["border"],
        "t.border.strong": p["border_strong"],
        "t.input": f"bold {p['text']} on {p['bg']}",
        "t.key": f"bold {p['text']} on {p['raised']}",
        "t.button": f"bold {p['text']} on {p['raised']}",
        "t.button.primary": f"bold {p['on_accent']} on {p['accent']}",
        "t.button.disabled": f"{p['faint']} on {p['surface']}",
        "t.line.flag": f"{p['flag_fg']} on {p['flag_bg']}",
        "t.line.fix": f"{p['text']} on {p['info_bg']}",
        "t.bg.flag": f"on {p['flag_bg']}",
        "t.bg.fix": f"on {p['info_bg']}",
        "t.ok": f"bold {p['info']}",
        "t.error": f"bold {p['accent']}",
        # rich.progress built-in style names
        "bar.back": p["border"],
        "bar.complete": p["accent"],
        "bar.finished": p["accent"],
        "bar.pulse": p["accent"],
        "progress.percentage": f"bold {p['text']}",
        "progress.elapsed": p["muted"],
        "progress.description": p["text"],
    }
    for short in ("crit", "high", "med", "low"):
        fg, bg = p[short]
        styles[f"t.sev.{short}"] = f"bold {fg} on {bg}"
        styles[f"t.sev.{short}.text"] = f"bold {fg}"
    return styles


def make_console(theme_key=DEFAULT_THEME):
    """Create the Console every screen prints to.

    Call it again with another key after the user changes theme in [?] Settings.
    """
    if theme_key not in THEMES:
        theme_key = DEFAULT_THEME
    return Console(theme=Theme(build_styles(theme_key)), highlight=False)
