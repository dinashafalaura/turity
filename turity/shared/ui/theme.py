"""Color palettes and Rich style tokens for the 4 Turity themes.

Components only reference semantic style names ("t.text", "t.panel.header", ...),
never raw hex colors, so switching theme only means building a new Console.
"""

from __future__ import annotations

from rich.console import Console
from rich.errors import MissingStyle
from rich.theme import Theme

from turity.shared import database
from turity.shared.constants import THEMES

DEFAULT_THEME = "dark"
THEME_ORDER = tuple(THEMES.keys())

PALETTES: dict[str, dict[str, object]] = {
    "dark": {
        # Legacy & core surface tokens
        "bg": "#121212",
        "canvas": "#121212",
        "bar": "#181819",
        "top_bar_bg": "#181819",
        "surface": "#1b1b1d",
        "card_header_bg": "#222224",
        "summary_bg": "#141416",
        "raised": "#26262a",
        "secondary_btn_bg": "#252526",
        "input_bg": "#121212",
        # Monochrome borders
        "border_subtle": "#333336",
        "border": "#3f3f44",
        "border_panel": "#3f3f44",
        "border_strong": "#8a8a90",
        "border_focus": "#8a8a90",
        # Text & accents
        "text": "#ffffff",
        "text_primary": "#ffffff",
        "text_secondary": "#e5e5e5",
        "muted": "#8a8a8a",
        "text_muted": "#8a8a8a",
        "faint": "#52525b",
        "accent": "#ff0000",
        "on_accent": "#ffffff",
        "info": "#bae6fd",
        "text_accent": "#bae6fd",
        "info_bg": "#082f49",
        # Wizard step dots
        "step_upcoming": "#38383c",
        "step_past": "#6e6e74",
        "step_current": "#ffffff",
        # Semantic flags & flat pills (fg, bg)
        "flag_fg": "#fca5a5",
        "flag_bg": "#2d0a0a",
        "crit": ("#fca5a5", "#2d0a0a"),
        "high": ("#f87171", "#2d0a0a"),
        "med": ("#fde68a", "#271c04"),
        "done": ("#bae6fd", "#082f49"),
        "low": ("#cbd5e1", "#1e293b"),
        # Mini preview tokens (00d)
        "preview_bg": "#121212",
        "preview_text": "#ffffff",
        "preview_input_bg": "#1e1e20",
        "syntax": "monokai",
    },
    "light": {
        "bg": "#f4f4f5",
        "canvas": "#f4f4f5",
        "bar": "#ffffff",
        "top_bar_bg": "#ffffff",
        "surface": "#ffffff",
        "card_header_bg": "#e4e4e7",
        "summary_bg": "#fafafa",
        "raised": "#e4e4e7",
        "secondary_btn_bg": "#ffffff",
        "input_bg": "#fafafa",
        "border_subtle": "#d4d4d8",
        "border": "#a1a1aa",
        "border_panel": "#a1a1aa",
        "border_strong": "#18181b",
        "border_focus": "#18181b",
        "text": "#141414",
        "text_primary": "#141414",
        "text_secondary": "#27272a",
        "muted": "#71717a",
        "text_muted": "#71717a",
        "faint": "#a1a1aa",
        "accent": "#ff0000",
        "on_accent": "#ffffff",
        "info": "#0369a1",
        "text_accent": "#0369a1",
        "info_bg": "#e0f2fe",
        "step_upcoming": "#d4d4d8",
        "step_past": "#52525b",
        "step_current": "#141414",
        "flag_fg": "#991b1b",
        "flag_bg": "#fee2e2",
        "crit": ("#fca5a5", "#2d0a0a"),
        "high": ("#f87171", "#2d0a0a"),
        "med": ("#fde68a", "#271c04"),
        "done": ("#bae6fd", "#082f49"),
        "low": ("#cbd5e1", "#1e293b"),
        "preview_bg": "#f4f4f5",
        "preview_text": "#141414",
        "preview_input_bg": "#ffffff",
        "syntax": "default",
    },
    "dark_inverted": {
        "bg": "#000000",
        "canvas": "#000000",
        "bar": "#000000",
        "top_bar_bg": "#000000",
        "surface": "#000000",
        "card_header_bg": "#121214",
        "summary_bg": "#000000",
        "raised": "#262626",
        "secondary_btn_bg": "#000000",
        "input_bg": "#000000",
        "border_subtle": "#737373",
        "border": "#ffffff",
        "border_panel": "#ffffff",
        "border_strong": "#ffffff",
        "border_focus": "#ffffff",
        "text": "#ffffff",
        "text_primary": "#ffffff",
        "text_secondary": "#f5f5f5",
        "muted": "#d4d4d4",
        "text_muted": "#d4d4d4",
        "faint": "#737373",
        "accent": "#ffffff",
        "on_accent": "#000000",
        "info": "#ffffff",
        "text_accent": "#ffffff",
        "info_bg": "#262626",
        "step_upcoming": "#737373",
        "step_past": "#d4d4d4",
        "step_current": "#ffffff",
        "flag_fg": "#000000",
        "flag_bg": "#ffffff",
        "crit": ("#000000", "#ffffff"),
        "high": ("#000000", "#d4d4d4"),
        "med": ("#ffffff", "#525252"),
        "done": ("#000000", "#ffffff"),
        "low": ("#ffffff", "#262626"),
        "preview_bg": "#050505",
        "preview_text": "#f5f5f5",
        "preview_input_bg": "#121214",
        "syntax": "bw",
    },
    "light_inverted": {
        "bg": "#ffffff",
        "canvas": "#ffffff",
        "bar": "#ffffff",
        "top_bar_bg": "#ffffff",
        "surface": "#ffffff",
        "card_header_bg": "#e4e4e7",
        "summary_bg": "#ffffff",
        "raised": "#e4e4e7",
        "secondary_btn_bg": "#ffffff",
        "input_bg": "#ffffff",
        "border_subtle": "#a1a1aa",
        "border": "#000000",
        "border_panel": "#000000",
        "border_strong": "#000000",
        "border_focus": "#000000",
        "text": "#000000",
        "text_primary": "#000000",
        "text_secondary": "#09090b",
        "muted": "#3f3f46",
        "text_muted": "#3f3f46",
        "faint": "#a1a1aa",
        "accent": "#000000",
        "on_accent": "#ffffff",
        "info": "#000000",
        "text_accent": "#000000",
        "info_bg": "#e4e4e7",
        "step_upcoming": "#a1a1aa",
        "step_past": "#3f3f46",
        "step_current": "#000000",
        "flag_fg": "#ffffff",
        "flag_bg": "#000000",
        "crit": ("#ffffff", "#000000"),
        "high": ("#000000", "#a1a1aa"),
        "med": ("#000000", "#e4e4e7"),
        "done": ("#ffffff", "#000000"),
        "low": ("#000000", "#f4f4f5"),
        "preview_bg": "#ffffff",
        "preview_text": "#09090b",
        "preview_input_bg": "#e4e4e7",
        "syntax": "bw",
    },
}


def resolve_theme_key(theme_value: str | None) -> str:
    """Resolve a theme key or display name (e.g. 'Dark Inverted') to a valid key."""
    if not theme_value:
        return DEFAULT_THEME

    cleaned = str(theme_value).strip()
    if not cleaned:
        return DEFAULT_THEME

    normalized = cleaned.lower().replace("-", "_").replace(" ", "_")
    if normalized in THEMES:
        return normalized

    lowered = cleaned.lower()
    for key, (display_name, _) in THEMES.items():
        if display_name.lower() == lowered:
            return key

    return DEFAULT_THEME


def load_saved_theme_key(config_path=None) -> str:
    """Return the theme key saved in the config, or the default if unset/invalid."""
    return resolve_theme_key(database.load_config(config_path).get("theme"))


def get_palette(theme_key: str | None) -> dict[str, object]:
    """Return the palette dict. Unknown keys fall back to the dark theme."""
    return PALETTES[resolve_theme_key(theme_key)]


def build_styles(theme_key: str | None) -> dict[str, str]:
    """Build the full Rich Theme style mapping for ``theme_key``."""
    p = get_palette(theme_key)
    crit_fg, crit_bg = p["crit"]
    high_fg, high_bg = p["high"]
    med_fg, med_bg = p["med"]
    low_fg, low_bg = p["low"]
    done_fg, done_bg = p["done"]

    styles = {
        # Screens & containers
        "t.screen": f"{p['text_primary']} on {p['canvas']}",
        "t.bar": f"{p['text_muted']} on {p['top_bar_bg']}",
        "t.footer": f"{p['text_muted']} on {p['surface']}",
        "t.surface": f"{p['text_primary']} on {p['surface']}",
        "t.tile": f"{p['text_secondary']} on {p['canvas']}",
        "t.selected": f"on {p['raised']}",
        "t.panel.header": f"bold {p['text_primary']} on {p['card_header_bg']}",
        "t.card.header": f"bold {p['text_primary']} on {p['card_header_bg']}",
        "t.panel.header.hint": f"{p['text_muted']} on {p['card_header_bg']}",
        "t.summary.strip": f"{p['text_secondary']} on {p['summary_bg']}",
        "t.summary": f"{p['text_secondary']} on {p['summary_bg']}",
        # Typography
        "t.text": str(p["text_primary"]),
        "t.text.secondary": str(p["text_secondary"]),
        "t.title": f"bold {p['text_primary']}",
        "t.muted": str(p["text_muted"]),
        "t.faint": str(p["faint"]),
        "t.label": f"bold {p['text_muted']}",
        "t.accent": str(p["accent"]),
        "t.info": str(p["text_accent"]),
        # Borders
        "t.border.subtle": str(p["border_subtle"]),
        "t.border": str(p["border_panel"]),
        "t.border.strong": str(p["border_focus"]),
        # Inputs & buttons
        "t.input": f"bold {p['text_primary']} on {p['input_bg']}",
        "t.key": f"bold {p['text_primary']} on {p['raised']}",
        "t.button": f"bold {p['text_primary']} on {p['secondary_btn_bg']}",
        "t.button.secondary": f"bold {p['text_primary']} on {p['secondary_btn_bg']}",
        "t.button.primary": f"bold {p['on_accent']} on {p['accent']}",
        "t.button.disabled": f"{p['faint']} on {p['surface']}",
        # Wizard step dots
        "t.step.past": str(p["step_past"]),
        "t.step.current": str(p["step_current"]),
        "t.step.upcoming": str(p["step_upcoming"]),
        # Feedback & banners
        "t.line.flag": f"{p['flag_fg']} on {p['flag_bg']}",
        "t.line.fix": f"{p['text_primary']} on {p['info_bg']}",
        "t.bg.flag": f"on {p['flag_bg']}",
        "t.bg.fix": f"on {p['info_bg']}",
        "t.ok": f"bold {p['text_accent']}",
        "t.error": f"bold {p['accent']}",
        "t.hint.error": f"bold {p['flag_fg']}",
        "t.banner.error": f"{p['flag_fg']} on {p['flag_bg']}",
        "t.banner.info": f"{p['text_accent']} on {p['info_bg']}",
        "t.banner.warn": f"{med_fg} on {med_bg}",
        # Flat semantic badges
        "t.badge.required": f"bold {done_fg} on {done_bg}",
        "t.badge.elevated": f"bold {med_fg} on {med_bg}",
        "t.badge.done": f"bold {done_fg} on {done_bg}",
        "t.badge.crit": f"bold {crit_fg} on {crit_bg}",
        "t.badge.high": f"bold {high_fg} on {high_bg}",
        "t.badge.med": f"bold {med_fg} on {med_bg}",
        "t.badge.low": f"bold {low_fg} on {low_bg}",
        "t.sev.done": f"bold {done_fg} on {done_bg}",
        # rich.progress built-in style names
        "bar.back": str(p["border_panel"]),
        "bar.complete": str(p["accent"]),
        "bar.finished": str(p["accent"]),
        "bar.pulse": str(p["accent"]),
        "progress.percentage": f"bold {p['text_primary']}",
        "progress.elapsed": str(p["text_muted"]),
        "progress.description": str(p["text_primary"]),
    }

    for short in ("crit", "high", "med", "low"):
        fg, bg = p[short]
        styles[f"t.sev.{short}"] = f"bold {fg} on {bg}"
        styles[f"t.sev.{short}.text"] = f"bold {fg}"

    return styles


def make_console(theme_key: str | None = DEFAULT_THEME, **console_kwargs) -> Console:
    """Create the Console every screen prints to."""
    resolved = resolve_theme_key(theme_key)
    console_kwargs.setdefault("highlight", False)
    return Console(theme=Theme(build_styles(resolved)), **console_kwargs)


def ensure_console_theme(console: Console, theme_key: str | None) -> None:
    """Push the shared `t.*` styles onto a caller-provided Console if missing."""
    try:
        console.get_style("t.screen")
    except MissingStyle:
        console.push_theme(Theme(build_styles(theme_key)))
