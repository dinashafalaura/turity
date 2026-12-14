"""5x7 `Doto` (`ROND=0` sharp square) pixel-matrix renderer for terminal headers.

Glyph bitmaps are sampled directly from the official SIL OFL `Doto` typeface
matrix so TUI hero titles match Figma's `Doto Black 42px` display headings
inside a single-font (`JetBrains Mono`) terminal emulator.
"""

from __future__ import annotations

from functools import lru_cache

DOTO_HEIGHT = 7

# Official 7-row Doto reference bitmaps (uppercase + digits + UI punctuation).
DOTO_GLYPHS: dict[str, tuple[str, ...]] = {
    "A": ("00100", "01010", "10001", "10001", "11111", "10001", "10001"),
    "B": ("11110", "01001", "01001", "01110", "01001", "01001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "01001", "01001", "01001", "01001", "01001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10000", "10011", "10001", "01110"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("111", "010", "010", "010", "010", "010", "111"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "10001", "11011", "10101", "10001", "10001", "10001"),
    "N": ("10001", "10001", "11001", "10101", "10011", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10001", "10101", "01110"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01110", "10001", "10000", "01110", "00001", "10001", "01110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "01010", "01010", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("00100", "01010", "10001", "10001", "10001", "01010", "00100"),
    "1": ("00100", "01100", "10100", "00100", "00100", "00100", "11111"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00001", "00010", "00110", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "10110", "11001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "10110", "11001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00010", "00100", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10011", "01101", "00001", "00010", "01100"),
    ".": ("000", "000", "000", "000", "000", "010", "111"),
    ",": ("000", "000", "000", "000", "000", "010", "110"),
    "-": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    "—": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    "_": ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    "/": ("00001", "00001", "00010", "00100", "01000", "10000", "10000"),
    "\\": ("10000", "10000", "01000", "00100", "00010", "00001", "00001"),
    ":": ("000", "010", "111", "010", "000", "010", "111"),
    ";": ("000", "010", "111", "010", "000", "010", "110"),
    "?": ("01110", "10001", "00010", "00100", "00100", "00000", "00100"),
    "[": ("111", "100", "100", "100", "100", "100", "111"),
    "]": ("111", "001", "001", "001", "001", "001", "111"),
    "(": ("001", "010", "100", "100", "100", "010", "001"),
    ")": ("100", "010", "001", "001", "001", "010", "100"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "&": ("01000", "10100", "10100", "01000", "10101", "10010", "01101"),
    "'": ("1", "1", "1", "0", "0", "0", "0"),
    '"': ("101", "101", "101", "000", "000", "000", "000"),
    "!": ("1", "1", "1", "1", "1", "0", "1"),
    "#": ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "*": ("00100", "10101", "01110", "11111", "01110", "10101", "00100"),
    "<": ("0001", "0010", "0100", "1000", "0100", "0010", "0001"),
    ">": ("1000", "0100", "0010", "0001", "0010", "0100", "1000"),
    "@": ("01110", "10001", "10111", "10101", "10110", "10000", "01111"),
    "·": ("0", "0", "0", "1", "0", "0", "0"),
}

VALID_MODES = ("auto", "halfblock", "quadrant", "braille", "plain")

_QUADRANT_MAP: dict[tuple[bool, bool, bool, bool], str] = {
    (False, False, False, False): " ",
    (True, False, False, False): "▘",
    (False, True, False, False): "▝",
    (True, True, False, False): "▀",
    (False, False, True, False): "▖",
    (True, False, True, False): "▌",
    (False, True, True, False): "▞",
    (True, True, True, False): "▛",
    (False, False, False, True): "▗",
    (True, False, False, True): "▚",
    (False, True, False, True): "▐",
    (True, True, False, True): "▜",
    (False, False, True, True): "▄",
    (True, False, True, True): "▙",
    (False, True, True, True): "▟",
    (True, True, True, True): "█",
}

_BRAILLE_BITS: tuple[tuple[int, int, int], ...] = (
    (0, 0, 0x01),
    (1, 0, 0x02),
    (2, 0, 0x04),
    (0, 1, 0x08),
    (1, 1, 0x10),
    (2, 1, 0x20),
    (3, 0, 0x40),
    (3, 1, 0x80),
)


def build_bitmap(text: str, *, letter_gap: int = 1, word_gap: int = 3) -> list[str]:
    """Build a 7-row `'0'`/`'1'` bitmap string list for ``text``."""
    cleaned = " ".join(text.upper().split())
    if not cleaned:
        return ["" for _ in range(DOTO_HEIGHT)]

    rows = ["" for _ in range(DOTO_HEIGHT)]
    for idx, ch in enumerate(cleaned):
        if ch == " ":
            for r in range(DOTO_HEIGHT):
                rows[r] += "0" * word_gap
            continue
        if idx > 0 and cleaned[idx - 1] != " ":
            for r in range(DOTO_HEIGHT):
                rows[r] += "0" * letter_gap
        glyph = DOTO_GLYPHS.get(ch, DOTO_GLYPHS["?"])
        for r in range(DOTO_HEIGHT):
            rows[r] += glyph[r]
    return rows


def _encode_halfblock(rows: list[str]) -> list[str]:
    if not rows or not rows[0]:
        return [""]
    width = len(rows[0])
    padded = list(rows) + ["0" * width]
    lines: list[str] = []
    for r in range(0, 8, 2):
        chars: list[str] = []
        top_row = padded[r]
        bot_row = padded[r + 1]
        for c in range(width):
            top = top_row[c] == "1"
            bot = bot_row[c] == "1"
            if top and bot:
                chars.append("█")
            elif top:
                chars.append("▀")
            elif bot:
                chars.append("▄")
            else:
                chars.append(" ")
        lines.append("".join(chars))
    return lines


def _encode_quadrant(rows: list[str]) -> list[str]:
    if not rows or not rows[0]:
        return [""]
    width = len(rows[0])
    padded = list(rows) + ["0" * width]
    if width % 2 == 1:
        padded = [row + "0" for row in padded]
        width += 1

    lines: list[str] = []
    for r in range(0, 8, 2):
        chars: list[str] = []
        top_row = padded[r]
        bot_row = padded[r + 1]
        for c in range(0, width, 2):
            quad = (
                top_row[c] == "1",
                top_row[c + 1] == "1",
                bot_row[c] == "1",
                bot_row[c + 1] == "1",
            )
            chars.append(_QUADRANT_MAP[quad])
        lines.append("".join(chars))
    return lines


def _encode_braille(rows: list[str]) -> list[str]:
    if not rows or not rows[0]:
        return [""]
    scaled: list[str] = []
    blank = "0" * len(rows[0])
    for row in rows:
        scaled.append(row)
        scaled.append(blank)
    while len(scaled) % 4 != 0:
        scaled.append(blank)
    width = len(scaled[0])
    if width % 2 == 1:
        scaled = [row + "0" for row in scaled]
        width += 1

    lines: list[str] = []
    for r in range(0, len(scaled), 4):
        chars: list[str] = []
        for c in range(0, width, 2):
            code = 0x2800
            for dr, dc, bit in _BRAILLE_BITS:
                if scaled[r + dr][c + dc] == "1":
                    code |= bit
            chars.append(" " if code == 0x2800 else chr(code))
        lines.append("".join(chars))
    return lines


def _render_fixed_mode(cleaned: str, mode: str) -> list[str]:
    if not cleaned:
        return [""]
    if mode == "plain":
        return [cleaned]
    if mode == "halfblock":
        return _encode_halfblock(build_bitmap(cleaned, letter_gap=1, word_gap=3))
    if mode == "quadrant":
        return _encode_quadrant(build_bitmap(cleaned, letter_gap=2, word_gap=9))
    if mode == "braille":
        return _encode_braille(build_bitmap(cleaned, letter_gap=2, word_gap=9))
    raise ValueError(f"Unsupported Doto mode {mode!r}. Expected one of {VALID_MODES}")


def _max_line_len(lines: list[str]) -> int:
    return max((len(line) for line in lines), default=0)


def resolve_doto_mode(
    text: str,
    *,
    max_width: int | None = None,
    mode: str = "auto",
) -> str:
    """Return the concrete rendering mode (`halfblock`, `quadrant`, `braille`, `plain`)."""
    if mode not in VALID_MODES:
        raise ValueError(
            f"Unsupported Doto mode {mode!r}. Expected one of {VALID_MODES}"
        )
    cleaned = " ".join(text.upper().split())
    if not cleaned:
        return "plain"
    if mode != "auto":
        if (
            max_width is not None
            and _max_line_len(_render_fixed_mode(cleaned, mode)) > max_width
        ):
            return "plain"
        return mode

    if max_width is None:
        return "halfblock"

    for candidate in ("halfblock", "quadrant"):
        if _max_line_len(_render_fixed_mode(cleaned, candidate)) <= max_width:
            return candidate
    return "plain"


@lru_cache(maxsize=128)
def _cached_doto_lines(
    cleaned: str,
    max_width: int | None,
    mode: str,
) -> tuple[str, ...]:
    chosen = resolve_doto_mode(cleaned, max_width=max_width, mode=mode)
    return tuple(_render_fixed_mode(cleaned, chosen))


def doto_lines(
    text: str,
    *,
    max_width: int | None = None,
    mode: str = "auto",
) -> list[str]:
    """Render ``text`` into a list of Unicode lines styled after the `Doto` font."""
    cleaned = " ".join(text.upper().split())
    if not cleaned:
        return [""]
    return list(_cached_doto_lines(cleaned, max_width, mode))
