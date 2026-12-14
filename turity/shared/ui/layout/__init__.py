"""Screen-frame layouts, headers, footers, and console rendering."""

from turity.shared.ui.layout.chrome import FOOTER_RIGHT
from turity.shared.ui.layout.chrome import WIZARD_FOOTER_RIGHT
from turity.shared.ui.layout.chrome import BLANK
from turity.shared.ui.layout.chrome import TOP_BAR_BOX
from turity.shared.ui.layout.chrome import BOTTOM_BAR_BOX
from turity.shared.ui.layout.chrome import brand
from turity.shared.ui.layout.chrome import key_chip
from turity.shared.ui.layout.chrome import step_dots
from turity.shared.ui.layout.header import header
from turity.shared.ui.layout.header import main_header
from turity.shared.ui.layout.header import wizard_header
from turity.shared.ui.layout.footer import footer
from turity.shared.ui.layout.screens import screen
from turity.shared.ui.layout.screens import main_screen
from turity.shared.ui.layout.screens import wizard_screen
from turity.shared.ui.layout.screens import modal_screen
from turity.shared.ui.layout.screens import show

__all__ = [
    "BLANK",
    "BOTTOM_BAR_BOX",
    "FOOTER_RIGHT",
    "TOP_BAR_BOX",
    "WIZARD_FOOTER_RIGHT",
    "brand",
    "footer",
    "header",
    "key_chip",
    "main_header",
    "main_screen",
    "modal_screen",
    "screen",
    "show",
    "step_dots",
    "wizard_header",
    "wizard_screen",
]
