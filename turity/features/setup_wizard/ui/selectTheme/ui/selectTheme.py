"""Screen 00d · Setup 4/5 — Choose Terminal Theme."""

from __future__ import annotations

from collections.abc import Callable

from rich.align import Align
from rich.console import Console, Group
from rich.errors import MissingStyle
from rich.layout import Layout
from rich.theme import Theme

from turity.features.setup_wizard.ui.selectTheme import database
from turity.shared.constants import THEMES, TOTAL_SETUP_STEPS
from turity.shared.ui import components as c
from turity.shared.ui import keys, layout, theme

# Variable initiation to store information
STEP = 4
HERO_TITLE = "CHOOSE TERMINAL THEME"
HERO_SUBTITLE = (
    "Pick the visual palette for Turity TUI. You can switch anytime in [?] Settings."
)
THEME_NOTE = "Matches Turity Color Style modes (Dark / Light / Inverted)"
FOOTER_HINTS = [
    ("←/→", "Select Theme"),
    ("Enter", "Apply & Continue"),
    ("Esc", "Back"),
]


# Making sure that theme is part of theme configurations
def _ensure_console_theme(console: Console, theme_key: str) -> None:
    """Ensure shared `t.*` styles exist on caller-provided Consoles."""
    try:
        console.get_style("t.screen")
    except MissingStyle:
        console.push_theme(Theme(theme.build_styles(theme_key)))


# Function to build selected theme
def build_select_theme_screen(
    selected_theme_key: str = theme.DEFAULT_THEME,
    *,
    width: int = 100,
    height: int = 34,
    compact: bool | None = None,
) -> Layout:
    """Build the full `00d · Setup 4/5 — Choose Theme` Rich Layout."""

    # Memastikan keberadaan tema
    resolved = theme.resolve_theme_key(selected_theme_key)

    # Melakukan pengamanan pengembalian ukuran layar
    compact_grid = (width < 100 or height < 32) if compact is None else compact

    # Menginisiasi nilai compact
    compact_height = height <= 24

    # Inisialisasi nilai dari hero-component
    hero = c.doto_title(
        HERO_TITLE,
        HERO_SUBTITLE,
        max_width=max(20, width - 4),
        mode="plain" if compact_height else "auto",
        trailing_blank=False,
    )

    # Inisialisasi nilai dari buttons-component dalam bentuk array karena button ada lebih dari satu
    buttons = [
        c.button("Back", "Esc", compact=True),
        c.button("Apply Theme & Next", "Enter", primary=True, compact=True),
    ]

    # Membuat aturan keberadaan note berdasarkan lebar layar
    note = None if width < 88 else THEME_NOTE

    # Menginisasi nilai dari kartu yang menjadi pilihan
    selection_card = c.card(
        c.theme_grid(resolved, compact=compact_grid),
        c.button_row(buttons, note=note),
        width=min(112, max(44, width - 4)),
        padding=(0, 2),
    )

    # Menggabungkan tampilan yang harus ditampilkan di dalam body
    body = Group(hero, Align.center(selection_card))

    # Mengembalikan nilai dalam bentuk layout
    return layout.wizard_screen(
        body,
        step=STEP,
        total=TOTAL_SETUP_STEPS,
        hints=FOOTER_HINTS,
        center_body=True,
        width=width,
        height=height,
    )


# Fungsi untuk menjalankan tema yang dipilih
def run_select_theme(
    *,
    console: Console | None = None,
    key_reader: Callable[[], str] | None = None,
) -> str | None:

    # menginisiasi nilai tema yang dipilih
    selected_theme_key = theme.resolve_theme_key(database.load_theme())
    # menciptakan indeks terhadap value tema, menggunakan list yang diubah dari tuple
    theme_keys = list(theme.THEME_ORDER)
    # menyimpan data index dari tema yang dipilih
    selected_index = theme_keys.index(selected_theme_key)

    # menyimpan informasi mengenai tema yang sedang aktif menggunakan ternary untuk menjaga keamanan pengembalian nilai
    active_console = (
        theme.make_console(selected_theme_key) if console is None else console
    )

    # Memastikan bahwa keberadaan tema memiliki fallback
    _ensure_console_theme(active_console, selected_theme_key)

    # Proses penampilan tampilan pemilihan tema
    try:
        # Kondisi perulangan dimulai dengan parameter selama aplikasi masih aktif
        while True:
            # menginisiasi frame yang akan ditampilkan
            frame = build_select_theme_screen(
                selected_theme_key,
                width=active_console.width,
                height=active_console.height,
            )
            # menggunakan function di dalam file layout untuk menciptakan layout dari frame yang akan ditampilkan
            layout.show(active_console, frame)

            # Menyimpan nilai keyboard yang ditekan
            pressed = keys.read_key(key_reader)

            # Kondisi yang terjadi jika yang ditekan adalah tombol escape
            if pressed == keys.ESC:
                return None

                # Kondisi yang terjadi jika yang ditekan adalah tombol enter
            if pressed == keys.ENTER:
                selected_name = THEMES[selected_theme_key][0]
                database.save_theme(selected_name)
                return selected_name

            # Tempat untuk menyimpan nilai index baru akibat keyboard melakukan navigasi
            new_index = keys.move_grid_selection(
                selected_index,
                pressed,
                cols=2,
                total=len(theme_keys),
            )

            # Sebuah proses pengondisian di mana jika nilai index terbaru tidak sama dengan index yang sudah dipilih
            if new_index != selected_index:
                selected_index = new_index
                selected_theme_key = theme_keys[selected_index]
                if console is None:
                    active_console = theme.make_console(selected_theme_key)
                else:
                    active_console.push_theme(
                        Theme(theme.build_styles(selected_theme_key))
                    )
    # It's an exception handle for unexpected activity
    except (KeyboardInterrupt, EOFError):
        return None


if __name__ == "__main__":  # pragma: no cover
    run_select_theme()
