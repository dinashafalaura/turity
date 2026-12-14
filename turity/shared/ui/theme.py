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
from turity.shared.ui.palettes import PALETTES

DEFAULT_THEME = "dark"
THEME_ORDER = tuple(THEMES.keys())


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
        "t.step.mid": str(p["step_mid"]),
        "t.step.current": str(p["step_current"]),
        "t.step.upcoming": str(p["step_upcoming"]),
        "t.scan.meta": f"bold {p['scan_meta_fg']}",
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
        "t.banner.warn.muted": f"{p['warn_muted'][0]} on {p['warn_muted'][1]}",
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


def apply_console_theme(console: Console, theme_key: str | None) -> None:
    """Apply (or switch) the shared `t.*` styles on an existing Console."""
    console.push_theme(Theme(build_styles(resolve_theme_key(theme_key))))
