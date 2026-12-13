"""Page builders for the shared UI showcase gallery."""

from __future__ import annotations

from rich.table import Table
from rich.text import Text

from turity.shared.ui import components as c
from turity.shared.ui import layout
from turity.shared.ui.demo.fixtures import SAMPLE_FINDINGS, SAMPLE_HISTORY


def _foundations_page(width=None, height=None):
    banner_width = (width - 12) if width is not None else None
    compact = height is not None and height <= 24
    pills = Text()
    for index, name in enumerate(
        ("REQUIRED", "ELEVATED", "DONE", "CRITICAL", "HIGH", "MEDIUM", "LOW")
    ):
        if index > 0:
            pills.append(" ")
        pills.append_text(c.badge(name))

    return c.card(
        c.doto_title(
            "TURITY",
            "Component gallery for every Turity feature",
            max_width=banner_width,
            mode="plain" if compact else "auto",
            trailing_blank=not compact,
        ),
        c.label("SECTION LABEL", "extra hint · t.label"),
        Text("Body text uses t.text. Muted text explains context.", style="t.text"),
        pills,
        c.kv_grid(
            [
                ("Project path", "/workspace/ecommerce-api"),
                ("AI engine", "qwen2.5-coder-0.5b + Static"),
                ("Inspected scope", "142 files · 3.84 MB"),
                ("Timestamp", "2026-12-01 19:27 WIB"),
            ]
        ),
        c.banner(
            "Theme tokens, containers and typography are loaded.",
            tone="success",
            title="READY",
        ),
        header_title="Foundations",
        header_hint="CARD · DOTO · BADGE · KV GRID · BANNER",
        padding=(0, 2) if compact else (1, 2),
    )

def _controls_page(width=None, height=None):
    compact = height is not None and height <= 24
    if compact:
        max_input = max(16, (width or 80) - 24)
        return c.card(
            c.input_field("luthfi.dev", heading="USERNAME (FOCUSED)", state="focused", max_width=max_input),
            c.input_field("", heading="ERROR PROMPT", placeholder="Required", state="error"),
            c.banner("Username cannot be empty.", tone="error", flat=True),
            c.button_row(
                [
                    c.button("Back", "Esc", compact=True),
                    c.button("Save & Next", "Enter", primary=True, compact=True),
                ],
                note="4 states in wide view.",
            ),
            header_title="Controls",
            header_hint="INPUT · FLAT BANNER · BUTTONS",
            padding=(0, 2),
        )

    col_width = max(12, ((width or 100) // 2) - 20)
    grid = Table.grid(expand=True, padding=(0, 1))
    grid.add_column(ratio=1)
    grid.add_column(ratio=1)
    grid.add_row(
        c.input_field("luthfi.dev", heading="USERNAME (FOCUSED)", state="focused", max_width=col_width),
        c.input_field("readonly-dir", heading="PATH (DEFAULT)", state="default", max_width=col_width),
    )
    grid.add_row(
        c.input_field(
            "sk-ant-api03-secret-key-9f3a",
            heading="API KEY (DISABLED)",
            hint="locked",
            masked=True,
            state="disabled",
            max_width=col_width,
        ),
        c.input_field("", heading="ERROR PROMPT", placeholder="Required", state="error"),
    )
    return c.card(
        grid,
        c.banner("Username cannot be empty.", tone="error", flat=True),
        Text(""),
        c.button_row(
            [c.button("Back", "Esc"), c.button("Save & Next", "Enter", primary=True)],
            note="Controls match the setup wizard and Settings screens.",
        ),
        header_title="Controls",
        header_hint="4-STATE INPUT · FLAT BANNER · BUTTONS",
        padding=(1, 2),
    )

def _themes_page(theme_key, width=None, height=None):
    compact = (width is not None and width < 100) or (height is not None and height <= 24)
    return c.card(
        c.theme_grid(theme_key, compact=compact),
        Text(""),
        c.button_row(
            [
                c.button("Back", "Esc", compact=compact),
                c.button("Apply Theme & Next", "Enter", primary=True, compact=compact),
            ],
            note="Matches Turity Color Style modes (Dark / Light / Inverted)",
        ),
        header_title="Theme Picker",
        header_hint="2x2 MINI PREVIEW GRID",
        padding=(0, 2) if compact else (1, 2),
    )

def _models_page():
    options = [
        {
            "name": "qwen2.5-coder-0.5b",
            "description": "Fast code analysis · Python, JS, TS, Go",
            "meta": "680 MB",
            "tag": "RECOMMENDED",
        },
        {
            "name": "deepseek-coder-0.7b",
            "description": "Deeper vulnerability context · Multi-language",
            "meta": "840 MB",
            "tag": "AVAILABLE",
        },
        {
            "name": "codellama-tiny-0.6b",
            "description": "Security pattern & static rule pairing",
            "meta": "720 MB",
            "tag": "AVAILABLE",
        },
        {
            "name": "starcoder2-0.4b",
            "description": "Ultra-lightweight · Low RAM machines",
            "meta": "510 MB",
            "tag": "AVAILABLE",
        },
    ]
    return c.option_list(
        options,
        selected_index=0,
        heading="Available local models",
        hint="ALL < 1 GB · 0 downloaded · offline privacy",
    )

def _findings_page(theme_key):
    grid = Table.grid(expand=True, padding=(0, 1))
    grid.add_column(ratio=2)
    grid.add_column(ratio=3)
    grid.add_row(
        c.finding_list(SAMPLE_FINDINGS, selected_index=0, max_rows=3),
        c.finding_detail(SAMPLE_FINDINGS[0], theme_key=theme_key),
    )
    return grid

def _states_page(height=None):
    compact = height is not None and height <= 24
    progress = c.make_progress()
    task = progress.add_task(
        c.scan_label("Python", "src/auth/login.py"),
        total=142,
    )
    progress.update(task, completed=91)
    items = [
        progress,
        c.permission_row(
            "Read Project Source Directories",
            "Read-only access to iterate files inside your selected project directory.",
            tag="REQUIRED",
            ok=True,
        ),
    ]
    if not compact:
        items.append(
            c.permission_row(
                "Administrator / Elevated Directory Access",
                "Allows scanning protected or system-owned folders.",
                tag="ELEVATED",
                ok=None,
            )
        )
    items.append(
        c.summary_bar(
            [
                ("Operator", "luthfi.dev"),
                ("Model", "qwen2.5-coder-0.5b"),
                ("API", "Claude"),
            ],
            tag="[READY]",
        )
    )
    if not compact:
        items.append(c.banner("Scan #TR-006 completed in 03m 42s.", tone="info", title="DONE"))

    return c.card(
        *items,
        header_title="Progress & states",
        header_hint="PROGRESS · PERMISSION ROW · SUMMARY BAR · BANNER",
        padding=(0, 2) if compact else (1, 2),
    )

def _history_page(compact=False):
    return c.card(
        c.history_table(SAMPLE_HISTORY, selected_index=0, compact=compact),
        Text(""),
        c.summary_bar(
            [
                ("Selected", "/workspace/ecommerce-api"),
                ("Change", "Improved -7 issues vs Nov 28"),
            ],
            boxed=False,
        ),
        heading="Scan history",
        hint="4 RECORDS · ~/turity-reports",
    )

def _pages(theme_key="dark", width=None, height=None):
    return {
        "Foundations": _foundations_page(width, height),
        "Controls": _controls_page(width, height),
        "Themes": _themes_page(theme_key, width, height),
        "Models": _models_page(),
        "Findings": _findings_page(theme_key),
        "States": _states_page(height),
        "History": _history_page(compact=width is not None and width < 96),
    }

def _frame(body, name, hints, width=None, height=None):
    return layout.screen(
        body,
        layout.header(Text(name, style="t.label")),
        layout.footer(hints, width=width),
        center_body=False,
        height=height,
    )
