"""Screen 00a · Setup 1/5 — Input Username.

Implements strict Figma 2215-2 (node 2238:137) visual parity locally inside
this module using `turity.shared.ui.layout.screen` / `layout.show` and
`screenUsernameLogic` persistence without modifying `turity/shared/ui/*`.
"""

from __future__ import annotations

import io
import os
import select
import sys
from pathlib import Path
from typing import Callable

from rich import box
from rich.align import Align
from rich.cells import cell_len
from rich.console import Console, Group
from rich.errors import MissingStyle
from rich.layout import Layout
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.theme import Theme

from turity.features.setup_wizard.logic.screenUsernameLogic.username_logic import (
    load_initial_state,
    save_username,
    validate_username,
)
from turity.shared.constants import APP_NAME, APP_VERSION
from turity.shared.ui import components, layout
from turity.shared.ui.theme import build_styles

try:
    import readchar
except ImportError:  # pragma: no cover - readchar is installed in venv
    readchar = None

try:
    import termios
    import tty
except ImportError:  # pragma: no cover - Linux/POSIX provides termios/tty
    termios = None
    tty = None


HERO_TITLE = "WELCOME TO TURITY"
HERO_SUBTITLE = (
    "Step 1 of 5 — Enter your username for scan history and PDF reports."
)
TOP_BAR_LEFT = "FIRST-TIME SETUP · STEP 1 / 5"
CARD_FOOTER_NOTE = "Saved locally to ~/.turity/config.json (.strip() sanitized)"
BOTTOM_BAR_LEFT = "Enter Continue  ·  Ctrl+C Exit Setup"
INPUT_LABEL = "USERNAME"
INPUT_HINT = "↵ Enter"
BUTTON_TEXT = "Next"
BUTTON_KEY = "Enter"

# Single-edge full-width dividers matching Figma 2238:138 (bottom-only) and 2247:387 (top-only).
TOP_BAR_BOX = box.Box("    \n    \n    \n    \n    \n    \n    \n────\n")
BOTTOM_BAR_BOX = box.Box("────\n    \n    \n    \n    \n    \n    \n    \n")

FIGMA_PALETTES: dict[str, dict[str, str]] = {
    "dark": {
        "canvas": "#121212",
        "top_bar_bg": "#181819",
        "bottom_bar_bg": "#1B1B1D",
        "surface": "#1B1B1D",
        "divider": "#333336",
        "border_panel": "#3F3F44",
        "border_focus": "#8A8A90",
        "accent": "#FF0000",
        "on_accent": "#FFFFFF",
        "text_primary": "#FFFFFF",
        "text_muted": "#8A8A8A",
        "dot_active": "#FFFFFF",
        "dot_upcoming": "#38383C",
        "err_fg": "#FCA5A5",
        "err_bg": "#2D0A0A",
    },
    "light": {
        "canvas": "#F4F4F5",
        "top_bar_bg": "#FFFFFF",
        "bottom_bar_bg": "#E4E4E7",
        "surface": "#FFFFFF",
        "divider": "#D4D4D8",
        "border_panel": "#A1A1AA",
        "border_focus": "#18181B",
        "accent": "#FF0000",
        "on_accent": "#FFFFFF",
        "text_primary": "#141414",
        "text_muted": "#71717A",
        "dot_active": "#141414",
        "dot_upcoming": "#D4D4D8",
        "err_fg": "#991B1B",
        "err_bg": "#FEE2E2",
    },
    "dark_inverted": {
        "canvas": "#000000",
        "top_bar_bg": "#000000",
        "bottom_bar_bg": "#000000",
        "surface": "#000000",
        "divider": "#FFFFFF",
        "border_panel": "#FFFFFF",
        "border_focus": "#FFFFFF",
        "accent": "#FFFFFF",
        "on_accent": "#000000",
        "text_primary": "#FFFFFF",
        "text_muted": "#D4D4D4",
        "dot_active": "#FFFFFF",
        "dot_upcoming": "#737373",
        "err_fg": "#000000",
        "err_bg": "#FFFFFF",
    },
    "light_inverted": {
        "canvas": "#FFFFFF",
        "top_bar_bg": "#FFFFFF",
        "bottom_bar_bg": "#FFFFFF",
        "surface": "#FFFFFF",
        "divider": "#000000",
        "border_panel": "#000000",
        "border_focus": "#000000",
        "accent": "#000000",
        "on_accent": "#FFFFFF",
        "text_primary": "#000000",
        "text_muted": "#3F3F46",
        "dot_active": "#000000",
        "dot_upcoming": "#A1A1AA",
        "err_fg": "#FFFFFF",
        "err_bg": "#000000",
    },
}


def get_screen_palette(theme_key: str = "dark") -> dict[str, str]:
    """Return Figma-aligned palette tokens for ``theme_key``."""
    return FIGMA_PALETTES.get(theme_key, FIGMA_PALETTES["dark"])


def build_screen_styles(theme_key: str = "dark") -> dict[str, str]:
    """Extend shared theme style names with exact Figma `2238:137` hex tokens."""
    p = get_screen_palette(theme_key)
    styles = build_styles(theme_key)
    styles.update(
        {
            "t.screen": f"{p['text_primary']} on {p['canvas']}",
            "t.bar": f"{p['text_muted']} on {p['top_bar_bg']}",
            "t.surface": f"{p['text_primary']} on {p['surface']}",
            "t.text": p["text_primary"],
            "t.title": f"bold {p['text_primary']}",
            "t.muted": p["text_muted"],
            "t.faint": p["dot_upcoming"],
            "t.label": f"bold {p['text_muted']}",
            "t.accent": p["accent"],
            "t.border": p["border_panel"],
            "t.border.strong": p["border_focus"],
            "t.input": f"bold {p['text_primary']} on {p['canvas']}",
            "t.button.primary": f"bold {p['on_accent']} on {p['accent']}",
            "t.line.flag": f"{p['err_fg']} on {p['err_bg']}",
            "t.figma.ready": p["text_primary"],
        }
    )
    return styles


def make_screen_console(theme_key: str = "dark", **console_kwargs) -> Console:
    """Create a Rich Console configured with exact Figma `2238:137` styles."""
    return Console(
        theme=Theme(build_screen_styles(theme_key)),
        highlight=False,
        **console_kwargs,
    )


def _build_top_bar(palette: dict[str, str]) -> Panel:
    left = Text(TOP_BAR_LEFT, style=palette["text_muted"])

    brand = Text()
    brand.append("■", style=palette["accent"])
    brand.append(" ")
    brand.append(APP_NAME, style=f"bold {palette['text_primary']}")
    brand.append(" ")
    brand.append(f"· {APP_VERSION}", style=palette["text_muted"])

    dots = Text()
    for step in range(1, 6):
        if step > 1:
            dots.append(" ")
        dots.append(
            "■",
            style=palette["dot_active"] if step == 1 else palette["dot_upcoming"],
        )

    grid = Table.grid(expand=True, padding=(0, 1))
    grid.add_column(justify="left", no_wrap=True)
    grid.add_column(justify="center", ratio=1, no_wrap=True)
    grid.add_column(justify="right", no_wrap=True)
    grid.add_row(left, brand, dots)

    return Panel(
        grid,
        box=TOP_BAR_BOX,
        style=f"on {palette['top_bar_bg']}",
        border_style=palette["divider"],
        padding=(0, 0),
    )


def _build_bottom_bar(palette: dict[str, str], *, width: int = 100) -> Panel | Group:
    if width < 74:
        divider = Text(
            "─" * max(1, width),
            style=f"{palette['divider']} on {palette['bottom_bar_bg']}",
        )
        rows = Table.grid(expand=True, padding=(0, 1), pad_edge=True)
        rows.style = f"on {palette['bottom_bar_bg']}"
        rows.add_column(justify="left", ratio=1, no_wrap=True)
        rows.add_row(Text(BOTTOM_BAR_LEFT, style=palette["text_muted"]))
        rows.add_row(
            Text(
                layout.WIZARD_FOOTER_RIGHT,
                style=palette["text_muted"],
                justify="right",
            )
        )
        return Group(divider, rows)

    left = Text(BOTTOM_BAR_LEFT, style=palette["text_muted"])
    right = Text(layout.WIZARD_FOOTER_RIGHT, style=palette["text_muted"])

    grid = Table.grid(expand=True, padding=(0, 1))
    grid.add_column(justify="left", ratio=1, no_wrap=True)
    grid.add_column(justify="right", no_wrap=True)
    grid.add_row(left, right)

    return Panel(
        grid,
        box=BOTTOM_BAR_BOX,
        style=f"on {palette['bottom_bar_bg']}",
        border_style=palette["divider"],
        padding=(0, 0),
    )


def _format_prompt_value(
    username_value: str,
    *,
    focused: bool,
    card_width: int,
) -> str:
    """Keep long usernames on a single line without distorting prompt borders."""
    prompt_inner_width = max(16, card_width - 10)
    overhead = 2 + (2 if focused else 0) + cell_len(INPUT_HINT) + 2
    max_display = max(8, prompt_inner_width - overhead)
    if cell_len(username_value) <= max_display:
        return username_value
    budget = max_display - cell_len("…")
    kept: list[str] = []
    used = 0
    for ch in reversed(username_value):
        ch_cells = cell_len(ch)
        if used + ch_cells > budget:
            break
        kept.append(ch)
        used += ch_cells
    return "…" + "".join(reversed(kept))


def _build_prompt_box(
    username_value: str,
    *,
    error: str | None,
    focused: bool,
    card_width: int,
    palette: dict[str, str],
) -> Group:
    label_text = Text(INPUT_LABEL, style=f"bold {palette['text_muted']}")

    shown = _format_prompt_value(
        username_value,
        focused=focused,
        card_width=card_width,
    )

    value_text = Text()
    value_text.append(">", style=f"bold {palette['accent']}")
    value_text.append(" ")
    if shown:
        value_text.append(shown, style=f"bold {palette['text_primary']}")
    if focused:
        if shown:
            value_text.append(" ")
        value_text.append("█", style=palette["text_primary"])

    hint_style = palette["err_fg"] if error else palette["text_muted"]
    hint_text = Text(INPUT_HINT, style=hint_style)

    prompt_grid = Table.grid(expand=True)
    prompt_grid.add_column(justify="left", ratio=1, no_wrap=True)
    prompt_grid.add_column(justify="right", no_wrap=True)
    prompt_grid.add_row(value_text, hint_text)

    if error:
        border_color = palette["border_panel"]
    elif focused:
        border_color = palette["border_focus"]
    else:
        border_color = palette["border_panel"]

    prompt_panel = Panel(
        prompt_grid,
        box=box.SQUARE,
        style=f"on {palette['canvas']}",
        border_style=border_color,
        padding=(0, 1),
    )
    return Group(label_text, prompt_panel)


def _build_error_strip(error: str, palette: dict[str, str]) -> Table:
    """Flat borderless error strip matching Figma 2257:2 §01.C."""
    grid = Table.grid(expand=True, padding=(0, 1))
    grid.style = f"on {palette['err_bg']}"
    grid.add_column(justify="left", ratio=1)
    grid.add_row(Text(error, style=f"{palette['err_fg']} on {palette['err_bg']}"))
    return grid


def _build_card_footer(palette: dict[str, str]) -> Table:
    note_text = Text(CARD_FOOTER_NOTE, style=palette["text_muted"])
    cta_caption = f"  {BUTTON_TEXT}  [{BUTTON_KEY}]  "
    cta_text = Text(
        cta_caption,
        style=f"bold {palette['on_accent']} on {palette['accent']}",
    )

    grid = Table.grid(expand=True)
    grid.add_column(justify="left", ratio=1)
    grid.add_column(justify="right", no_wrap=True)
    grid.add_row(note_text, cta_text)
    return grid


def build_screen(
    username_value: str,
    error: str | None = None,
    *,
    focused: bool = True,
    width: int = 100,
    height: int | None = None,
    theme_key: str = "dark",
) -> Layout:
    """Build the full `00a · Setup 1/5 — Input Username` Rich Layout."""
    palette = get_screen_palette(theme_key)
    card_width = min(84, max(40, width - 4))
    compact_height = height is not None and height <= 22
    medium_height = height is not None and 22 < height <= 25

    hero = components.doto_title(
        HERO_TITLE,
        HERO_SUBTITLE,
        max_width=max(20, width - 4),
        mode="plain" if compact_height else "auto",
        style=f"bold {palette['text_primary']}",
        subtitle_style=palette["text_muted"],
        trailing_blank=not (compact_height or medium_height),
    )

    card_items: list[object] = [
        _build_prompt_box(
            username_value,
            error=error,
            focused=focused,
            card_width=card_width,
            palette=palette,
        )
    ]
    if error:
        card_items.append(_build_error_strip(error, palette))
    elif not compact_height:
        card_items.append(Text(""))
    card_items.append(_build_card_footer(palette))

    card_panel = Panel(
        Group(*card_items),
        box=box.SQUARE,
        style=f"on {palette['surface']}",
        border_style=palette["border_panel"],
        padding=(0, 2) if (compact_height or medium_height) else (1, 2),
        width=card_width,
    )

    top_bar = _build_top_bar(palette)
    bottom_bar = _build_bottom_bar(palette, width=width)
    body = Group(hero, Align.center(card_panel))

    if compact_height:
        compact_layout = Layout()
        compact_layout.split_column(
            Layout(top_bar, name="header", size=3),
            Layout(
                Align.center(body, vertical="middle", style="t.screen"),
                name="body",
            ),
            Layout(bottom_bar, name="footer", size=3),
        )
        return compact_layout

    return layout.screen(
        body,
        top_bar,
        bottom_bar,
        center_body=True,
    )


def _ensure_console_theme(console: Console, theme_key: str) -> None:
    """Ensure exact Figma `2238:137` styles exist on caller-provided Consoles."""
    try:
        console.get_style("t.figma.ready")
    except MissingStyle:
        console.push_theme(Theme(build_screen_styles(theme_key)))


def _is_enter_key(pressed: str) -> bool:
    if pressed in ("\r", "\n", "\r\n"):
        return True
    if readchar is not None:
        return pressed in (
            getattr(readchar.key, "ENTER", "\n"),
            getattr(readchar.key, "CR", "\r"),
            getattr(readchar.key, "LF", "\n"),
        )
    return False


def _is_backspace_key(pressed: str) -> bool:
    if pressed in ("\x7f", "\x08"):
        return True
    if readchar is not None:
        return pressed == getattr(readchar.key, "BACKSPACE", "\x7f")
    return False


def _is_ctrl_c_key(pressed: str) -> bool:
    if pressed == "\x03":
        return True
    if readchar is not None:
        return pressed == getattr(readchar.key, "CTRL_C", "\x03")
    return False


def _read_exact_with_timeout(fd: int, timeout: float) -> bytes:
    """Wait up to ``timeout`` seconds for one byte on ``fd``."""
    rlist, _, _ = select.select([fd], [], [], timeout)
    if not rlist:
        return b""
    return os.read(fd, 1)


def _read_utf8_char(fd: int, first_byte: bytes, timeout: float = 0.05) -> str:
    """Decode one ASCII or multi-byte UTF-8 character from ``fd``."""
    lead = first_byte[0]
    if lead < 0x80:
        return first_byte.decode("ascii")
    if 0xC2 <= lead <= 0xDF:
        needed = 1
    elif 0xE0 <= lead <= 0xEF:
        needed = 2
    elif 0xF0 <= lead <= 0xF4:
        needed = 3
    else:
        return ""

    buf = bytearray(first_byte)
    for _ in range(needed):
        nxt = _read_exact_with_timeout(fd, timeout)
        if not nxt:
            break
        buf.extend(nxt)
    try:
        return buf.decode("utf-8", errors="strict")
    except UnicodeDecodeError:
        return ""


def _read_raw_key_from_fd(fd: int, seq_timeout: float = 0.05) -> str:
    """Read a keypress or full CSI/SS3/Alt escape sequence atomically."""
    first = os.read(fd, 1)
    if not first:
        raise EOFError

    if first != b"\x1b":
        return _read_utf8_char(fd, first, timeout=seq_timeout)

    second = _read_exact_with_timeout(fd, seq_timeout)
    if not second:
        return "\x1b"

    if second == b"[":
        seq = bytearray(b"\x1b[")
        for _ in range(4096):
            nxt = _read_exact_with_timeout(fd, seq_timeout)
            if not nxt:
                break
            seq.extend(nxt)
            byte_val = nxt[0]
            if 0x40 <= byte_val <= 0x7E:
                break
            if byte_val < 0x20 or byte_val >= 0x7F:
                break
        return seq.decode("utf-8", errors="replace")

    if second == b"O":
        third = _read_exact_with_timeout(fd, seq_timeout)
        if not third:
            return "\x1bO"
        return (b"\x1bO" + third).decode("utf-8", errors="replace")

    return "\x1b" + _read_utf8_char(fd, second, timeout=seq_timeout)


def _run_line_fallback(
    console: Console,
    current_value: str,
    *,
    theme_key: str,
    config_path: Path | None,
    wizard_path: Path | None,
) -> str | None:
    """Line-buffered fallback for non-TTY stdin when raw key reading is unavailable."""
    error: str | None = None
    try:
        while True:
            layout.show(
                console,
                build_screen(
                    current_value,
                    error=error,
                    focused=True,
                    width=console.width,
                    height=console.height,
                    theme_key=theme_key,
                ),
            )
            line = sys.stdin.readline()
            if line == "":
                return None
            candidate = line.rstrip("\r\n")
            current_value = candidate
            ok, cleaned, validation_error = validate_username(candidate)
            if not ok:
                error = validation_error
                continue
            return save_username(
                cleaned,
                config_path=config_path,
                wizard_path=wizard_path,
            )
    except KeyboardInterrupt:
        return None


def _run_key_loop(
    console: Console,
    initial_value: str,
    *,
    theme_key: str,
    config_path: Path | None,
    wizard_path: Path | None,
    read_fn: Callable[[], str],
    fallback_on_termios_error: bool,
) -> str | None:
    """Interactive keystroke loop shared by raw termios stdin and injected readers."""
    current_value = initial_value
    error: str | None = None

    try:
        while True:
            layout.show(
                console,
                build_screen(
                    current_value,
                    error=error,
                    focused=True,
                    width=console.width,
                    height=console.height,
                    theme_key=theme_key,
                ),
            )
            try:
                pressed = read_fn()
            except EOFError:
                return None
            except OSError as exc:
                if fallback_on_termios_error and (
                    termios is None or isinstance(exc, termios.error)
                ):
                    return _run_line_fallback(
                        console,
                        current_value,
                        theme_key=theme_key,
                        config_path=config_path,
                        wizard_path=wizard_path,
                    )
                raise

            if not pressed:
                continue

            if _is_ctrl_c_key(pressed):
                return None

            if _is_enter_key(pressed):
                ok, cleaned, validation_error = validate_username(current_value)
                if not ok:
                    error = validation_error
                    continue
                return save_username(
                    cleaned,
                    config_path=config_path,
                    wizard_path=wizard_path,
                )

            if _is_backspace_key(pressed):
                current_value = current_value[:-1]
                error = None
                continue

            if pressed == "\x15":  # Ctrl+U clears the input field
                current_value = ""
                error = None
                continue

            # Ignore escape/arrow/mouse/paste/function sequences, replacement char, and C0/DEL/C1 controls.
            if pressed.startswith("\x1b") or len(pressed) != 1 or pressed == "\ufffd":
                continue
            code = ord(pressed)
            if code < 32 or code == 127 or 0x80 <= code <= 0x9F:
                continue

            current_value += pressed
            error = None
    except KeyboardInterrupt:
        return None


def run_screen_username(
    console: Console | None = None,
    config_path: Path | None = None,
    wizard_path: Path | None = None,
    initial_username: str | None = None,
    key_reader: Callable[[], str] | None = None,
) -> str | None:
    """Run interactive Setup 1/5 (Input Username).

    Returns the validated, ``.strip()``-sanitized username upon submission,
    or ``None`` if the user exits via ``Ctrl+C`` (or EOF in non-TTY mode).
    """
    try:
        loaded_username, theme_key = load_initial_state(
            config_path=config_path,
            wizard_path=wizard_path,
        )
        current_value = (
            str(initial_username) if initial_username is not None else loaded_username
        )

        if console is None:
            console = make_screen_console(theme_key)
        else:
            _ensure_console_theme(console, theme_key)

        if key_reader is not None:
            return _run_key_loop(
                console,
                current_value,
                theme_key=theme_key,
                config_path=config_path,
                wizard_path=wizard_path,
                read_fn=key_reader,
                fallback_on_termios_error=False,
            )

        can_use_raw_stdin = (
            termios is not None
            and tty is not None
            and sys.stdin is not None
            and sys.stdin.isatty()
        )
        if not can_use_raw_stdin:
            return _run_line_fallback(
                console,
                current_value,
                theme_key=theme_key,
                config_path=config_path,
                wizard_path=wizard_path,
            )

        try:
            stdin_fd = sys.stdin.fileno()
            old_termios = termios.tcgetattr(stdin_fd)
        except (OSError, ValueError, io.UnsupportedOperation, termios.error):
            return _run_line_fallback(
                console,
                current_value,
                theme_key=theme_key,
                config_path=config_path,
                wizard_path=wizard_path,
            )

        try:
            try:
                tty.setcbreak(stdin_fd, when=termios.TCSADRAIN)
            except (OSError, ValueError, io.UnsupportedOperation, termios.error):
                return _run_line_fallback(
                    console,
                    current_value,
                    theme_key=theme_key,
                    config_path=config_path,
                    wizard_path=wizard_path,
                )
            return _run_key_loop(
                console,
                current_value,
                theme_key=theme_key,
                config_path=config_path,
                wizard_path=wizard_path,
                read_fn=lambda: _read_raw_key_from_fd(stdin_fd),
                fallback_on_termios_error=True,
            )
        finally:
            try:
                termios.tcsetattr(stdin_fd, termios.TCSADRAIN, old_termios)
            except termios.error:  # pragma: no cover - best-effort restore
                pass
    except KeyboardInterrupt:
        return None


def main() -> int:
    """CLI entrypoint for Setup 1/5 — Input Username."""
    try:
        result = run_screen_username()
    except KeyboardInterrupt:
        return 130
    return 0 if result is not None else 130


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
