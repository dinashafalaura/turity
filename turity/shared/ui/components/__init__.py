"""Reusable widgets for every Turity screen.

Each function returns a Rich renderable. Nothing is printed here; put the
result inside layout.screen(...) and draw it with layout.show(...).
"""

from turity.shared.ui.components.text import title
from turity.shared.ui.components.text import doto_title
from turity.shared.ui.components.text import label
from turity.shared.ui.components.text import section_header
from turity.shared.ui.components.text import format_duration
from turity.shared.ui.components.text import middle_truncate
from turity.shared.ui.components.text import scroll_window
from turity.shared.ui.components.text import scan_label
from turity.shared.ui.components.text import centered
from turity.shared.ui.components.feedback import severity_style
from turity.shared.ui.components.feedback import badge
from turity.shared.ui.components.feedback import banner
from turity.shared.ui.components.feedback import summary_bar
from turity.shared.ui.components.feedback import kv_grid
from turity.shared.ui.components.feedback import empty_state
from turity.shared.ui.components.controls import input_field
from turity.shared.ui.components.controls import button
from turity.shared.ui.components.controls import button_row
from turity.shared.ui.components.controls import choice_row
from turity.shared.ui.components.controls import numbered_choice
from turity.shared.ui.components.controls import radio
from turity.shared.ui.components.containers import alert_modal
from turity.shared.ui.components.containers import card
from turity.shared.ui.components.containers import modal
from turity.shared.ui.components.selectors import checkbox_item
from turity.shared.ui.components.selectors import permission_row
from turity.shared.ui.components.selectors import theme_preview
from turity.shared.ui.components.selectors import theme_grid
from turity.shared.ui.components.selectors import option_row
from turity.shared.ui.components.selectors import option_list
from turity.shared.ui.components.selectors import setting_row
from turity.shared.ui.components.selectors import provider_tabs
from turity.shared.ui.components.findings import count_severities
from turity.shared.ui.components.findings import severity_summary
from turity.shared.ui.components.findings import finding_row
from turity.shared.ui.components.findings import finding_list
from turity.shared.ui.components.findings import code_block
from turity.shared.ui.components.findings import finding_detail
from turity.shared.ui.components.progress_history import make_progress
from turity.shared.ui.components.progress_history import scan_progress_bar
from turity.shared.ui.components.progress_history import scan_progress_meta
from turity.shared.ui.components.progress_history import square_loader
from turity.shared.ui.components.progress_history import history_findings_text
from turity.shared.ui.components.progress_history import history_table

__all__ = [
    "alert_modal",
    "badge",
    "banner",
    "button",
    "button_row",
    "card",
    "centered",
    "checkbox_item",
    "choice_row",
    "code_block",
    "count_severities",
    "doto_title",
    "empty_state",
    "finding_detail",
    "finding_list",
    "finding_row",
    "format_duration",
    "history_findings_text",
    "history_table",
    "input_field",
    "kv_grid",
    "label",
    "make_progress",
    "middle_truncate",
    "modal",
    "numbered_choice",
    "option_list",
    "option_row",
    "permission_row",
    "provider_tabs",
    "radio",
    "scan_label",
    "scan_progress_bar",
    "scan_progress_meta",
    "scroll_window",
    "section_header",
    "setting_row",
    "severity_style",
    "severity_summary",
    "square_loader",
    "summary_bar",
    "theme_grid",
    "theme_preview",
    "title",
]
