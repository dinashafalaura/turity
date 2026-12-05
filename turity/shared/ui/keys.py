"""Keyboard input shared by all screens.

read_key() returns one normalized name so features can compare against
plain strings: "enter", "esc", "up", "down", "left", "right", "tab",
"space", "backspace", "page_up", "page_down", "home", "end", or a
lowercase character such as "h", "e", "?".

If readchar is not installed, it falls back to input(), so the user has to
press Enter after each key.
"""

try:
    import readchar
except ImportError:
    readchar = None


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

_SPECIAL_NAMES = {
    "ENTER": ENTER,
    "CR": ENTER,
    "LF": ENTER,
    "ESC": ESC,
    "UP": UP,
    "DOWN": DOWN,
    "LEFT": LEFT,
    "RIGHT": RIGHT,
    "TAB": TAB,
    "SPACE": SPACE,
    "BACKSPACE": BACKSPACE,
    "PAGE_UP": PAGE_UP,
    "PAGE_DOWN": PAGE_DOWN,
    "HOME": HOME,
    "END": END,
}


def _special_keys():
    if readchar is None:
        return {}
    key_module = readchar.key
    mapping = {}
    for attribute, name in _SPECIAL_NAMES.items():
        value = getattr(key_module, attribute, None)
        if value is not None:
            mapping[value] = name
    return mapping


def read_key():
    """Wait for one key press. Ctrl+C raises KeyboardInterrupt as usual."""
    if readchar is None:
        typed = input().strip().lower()
        return typed[:1] if typed else ENTER
    pressed = readchar.readkey()
    special = _special_keys()
    if pressed in special:
        return special[pressed]
    return pressed.lower()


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
