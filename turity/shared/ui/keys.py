"""Keyboard input shared by all screens.

read_key() returns one normalized name so features can compare against
plain strings: "enter", "esc", "up", "down", "left", "right", "tab",
"space", "backspace", "page_up", "page_down", "home", "end", "ctrl_c",
"ctrl_u", or a single character (lowercased by default; pass lowercase=False
for text fields).

On POSIX terminals this uses termios/tty/select to read escape sequences
(arrows, mouse, bracketed paste) and UTF-8 characters atomically without
leaking trailing bytes. When stdin is not a TTY, it falls back cleanly to
line-buffered reading.
"""

from __future__ import annotations

import contextlib
import io
import os
import select
import sys
from typing import Callable

try:
    import msvcrt
except ImportError:  # pragma: no cover - Windows-only module
    msvcrt = None

try:
    import readchar
except ImportError:  # pragma: no cover - readchar is listed in requirements.txt
    readchar = None

try:
    import termios
    import tty
except ImportError:  # pragma: no cover - POSIX platforms provide termios/tty
    termios = None
    tty = None


ENTER = "enter"
ESC = "esc"
UP = "up"
DOWN = "down"
LEFT = "left"
RIGHT = "right"
TAB = "tab"
SPACE = "space"
BACKSPACE = "backspace"
PAGE_UP = "page_up"
PAGE_DOWN = "page_down"
HOME = "home"
END = "end"
CTRL_C = "ctrl_c"
CTRL_U = "ctrl_u"


class Keys:
    """Namespace of normalized key names for convenient imports."""

    ENTER = ENTER
    ESC = ESC
    UP = UP
    DOWN = DOWN
    LEFT = LEFT
    RIGHT = RIGHT
    TAB = TAB
    SPACE = SPACE
    BACKSPACE = BACKSPACE
    PAGE_UP = PAGE_UP
    PAGE_DOWN = PAGE_DOWN
    HOME = HOME
    END = END
    CTRL_C = CTRL_C
    CTRL_U = CTRL_U


_SEQUENCE_MAP = {
    "\r": ENTER,
    "\n": ENTER,
    "\r\n": ENTER,
    "\x1b": ESC,
    "\t": TAB,
    "\x1b[Z": TAB,
    "\x7f": BACKSPACE,
    "\x08": BACKSPACE,
    "\x15": CTRL_U,
    "\x1b[A": UP,
    "\x1bOA": UP,
    "\x1b[B": DOWN,
    "\x1bOB": DOWN,
    "\x1b[C": RIGHT,
    "\x1bOC": RIGHT,
    "\x1b[D": LEFT,
    "\x1bOD": LEFT,
    "\x1b[5~": PAGE_UP,
    "\x1b[6~": PAGE_DOWN,
    "\x1b[H": HOME,
    "\x1bOH": HOME,
    "\x1b[1~": HOME,
    "\x1b[F": END,
    "\x1bOF": END,
    "\x1b[4~": END,
}

_READCHAR_ATTRS = {
    "ENTER": ENTER,
    "CR": ENTER,
    "LF": ENTER,
    "ESC": ESC,
    "UP": UP,
    "DOWN": DOWN,
    "LEFT": LEFT,
    "RIGHT": RIGHT,
    "TAB": TAB,
    "BACKSPACE": BACKSPACE,
    "PAGE_UP": PAGE_UP,
    "PAGE_DOWN": PAGE_DOWN,
    "HOME": HOME,
    "END": END,
}


def _readchar_special_keys() -> dict[str, str]:
    if readchar is None:
        return {}
    mapping: dict[str, str] = {}
    for attr, name in _READCHAR_ATTRS.items():
        value = getattr(readchar.key, attr, None)
        if value is not None:
            mapping[value] = name
    return mapping


def is_tty() -> bool:
    """Return True when stdin is attached to an interactive terminal."""
    return sys.stdin is not None and bool(sys.stdin.isatty())


def has_pending_input() -> bool:
    """Return True when buffered bytes (e.g. a paste) are waiting on TTY stdin."""
    if not is_tty():
        return False

    if msvcrt is not None:
        try:
            return bool(msvcrt.kbhit())
        except OSError:
            return False

    # POSIX path.
    if select is None:
        return False
    try:
        fd = sys.stdin.fileno()
        rlist, _, _ = select.select([fd], [], [], 0)
        return bool(rlist)
    except (OSError, ValueError, io.UnsupportedOperation):
        return False


@contextlib.contextmanager
def raw_terminal():
    """Keep stdin in cbreak mode across a key loop so typed keys do not echo."""
    if termios is None or tty is None or not is_tty():
        yield
        return

    try:
        fd = sys.stdin.fileno()
        old_attrs = termios.tcgetattr(fd)
    except (OSError, ValueError, io.UnsupportedOperation, termios.error):
        yield
        return

    try:
        tty.setcbreak(fd, when=termios.TCSADRAIN)
    except (OSError, ValueError, io.UnsupportedOperation, termios.error):
        yield
        return

    try:
        yield
    finally:
        try:
            termios.tcsetattr(fd, termios.TCSADRAIN, old_attrs)
        except termios.error:  # pragma: no cover - best-effort restore
            pass


def _read_exact_with_timeout(fd: int, timeout: float) -> bytes:
    """POSIX-only: wait up to ``timeout`` seconds for one byte on ``fd``."""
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
    """POSIX-only: read one keypress or CSI/SS3/Alt escape sequence atomically."""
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
            if 0x40 <= byte_val <= 0x7E or byte_val < 0x20 or byte_val >= 0x7F:
                break
        return seq.decode("utf-8", errors="replace")

    if second == b"O":
        third = _read_exact_with_timeout(fd, seq_timeout)
        if not third:
            return "\x1bO"
        return (b"\x1bO" + third).decode("utf-8", errors="replace")

    return "\x1b" + _read_utf8_char(fd, second, timeout=seq_timeout)


def normalize_key(
    raw: str,
    *,
    lowercase: bool = True,
    raise_on_ctrl_c: bool = True,
) -> str:
    """Normalize a raw keypress into a Turity key constant or printable char."""
    if not raw:
        return ""

    ctrl_c_seq = getattr(readchar.key, "CTRL_C", "\x03") if readchar else "\x03"
    if raw in ("\x03", ctrl_c_seq):
        if raise_on_ctrl_c:
            raise KeyboardInterrupt
        return CTRL_C

    if raw in _SEQUENCE_MAP:
        return _SEQUENCE_MAP[raw]

    special = _readchar_special_keys()
    if raw in special:
        return special[raw]

    if raw == " ":
        return SPACE if lowercase else " "

    # Drop unrecognized escape/mouse/paste sequences, replacement chars, and control bytes.
    if raw.startswith("\x1b") or len(raw) != 1 or raw == "\ufffd":
        return ""

    code = ord(raw)
    if code < 32 or code == 127 or 0x80 <= code <= 0x9F:
        return ""

    return raw.lower() if lowercase else raw


def read_line() -> str:
    """Read one full line in non-TTY fallback mode, preserving internal spaces."""
    line = sys.stdin.readline()
    if line == "":
        raise EOFError
    return line.rstrip("\r\n")


def _read_non_tty_key(*, lowercase: bool = True) -> str:
    raw = sys.stdin.readline()
    if raw == "":
        raise EOFError
    line = raw.rstrip("\r\n")
    if line == "":
        return ENTER
    if line.startswith("\x1b"):
        return normalize_key(line, lowercase=lowercase)
    return normalize_key(line[0], lowercase=lowercase)


def read_key(
    key_reader: Callable[[], str] | None = None,
    *,
    lowercase: bool = True,
) -> str:
    """Wait for one key press. Ctrl+C raises KeyboardInterrupt."""
    if key_reader is not None:
        return normalize_key(key_reader(), lowercase=lowercase)

    if not is_tty():
        return _read_non_tty_key(lowercase=lowercase)

    if termios is None or tty is None:
        if readchar is not None:
            return normalize_key(readchar.readkey(), lowercase=lowercase)
        return _read_non_tty_key(lowercase=lowercase)

    try:
        fd = sys.stdin.fileno()
        attrs = termios.tcgetattr(fd)
    except (OSError, ValueError, io.UnsupportedOperation, termios.error):
        return _read_non_tty_key(lowercase=lowercase)

    already_cbreak = not bool(attrs[3] & termios.ICANON)
    if already_cbreak:
        raw = _read_raw_key_from_fd(fd)
    else:
        with raw_terminal():
            raw = _read_raw_key_from_fd(fd)
    return normalize_key(raw, lowercase=lowercase)


def ask_text(console, prompt="> ", password=False):
    """Read a full line of text, already cleaned with .strip()."""
    return console.input(f"[t.accent]{prompt}[/]", password=password).strip()


def is_confirm(key):
    """True for keys that usually accept the highlighted choice."""
    return key in (ENTER, SPACE)


def move_selection(key, index, count, previous=(UP, LEFT), following=(DOWN, RIGHT)):
    """Return the new selected index after an arrow key; wraps around."""
    if count == 0:
        return 0
    if key in previous:
        return (index - 1) % count
    if key in following:
        return (index + 1) % count
    return index


def move_selection_vertical(key, index, count):
    """Convenience wrapper for lists that only use up/down (or left/right)."""
    return move_selection(key, index, count)


def move_selection_horizontal(key, index, count):
    """Convenience wrapper for tab rows that only use left/right."""
    return move_selection(
        key,
        index,
        count,
        previous=(LEFT,),
        following=(RIGHT,),
    )


def move_grid_selection(index: int, key: str, cols: int = 2, total: int = 4) -> int:
    """Move selection inside a 2D grid (e.g. 2x2 theme picker), wrapping edges."""
    if total <= 0 or cols <= 0:
        return 0

    index = max(0, min(index, total - 1))
    row, col = divmod(index, cols)
    rows = (total + cols - 1) // cols

    if key in (LEFT, RIGHT):
        row_start = row * cols
        row_end = min(total - 1, row_start + cols - 1)
        row_len = row_end - row_start + 1
        step = -1 if key == LEFT else 1
        return row_start + ((col + step) % row_len)

    if key in (UP, DOWN):
        step = -1 if key == UP else 1
        new_row = (row + step) % rows
        while new_row * cols + col >= total:
            new_row = (new_row + step) % rows
        return new_row * cols + col

    return index
