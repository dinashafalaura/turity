"""Interactive gallery for every shared UI component.

    python -m turity.shared.ui.demo
    python -m turity.shared.ui.demo --check
    python -m turity.shared.ui.demo --check --width 80 --height 24

The check mode renders every page without needing a real terminal, so it can
run in CI or before a pull request.
"""

import argparse

from rich.console import Console
from rich.table import Table
from rich.text import Text
from rich.theme import Theme

from turity.shared.ui import components as c
from turity.shared.ui import keys, layout, theme

SAMPLE_FINDINGS = [
    {
        "id": "F-01",
        "title": "SQL Injection (f-string query)",
        "severity": "CRITICAL",
        "category": "Security Vulnerability",
        "language": "Python",
        "file": "src/auth/login.py",
        "line": 48,
        "description": (
            "Raw user input is concatenated directly into an SQL query using an "
            "f-string, allowing arbitrary SQL statements."
        ),
        "snippet": [
            "def get_user(user_id: str):",
            "    # Builds raw SQL from untrusted input",
            '    query = f"SELECT * FROM users WHERE id = \'{user_id}\'"',
            "    return db.execute(query).fetchone()",
        ],
        "snippet_start": 46,
        "recommendation": [
            "Use parameterized SQL bindings instead of an f-string.",
            "Select only the columns the API actually needs.",
        ],
    },
    {
        "id": "F-02",
        "title": "Hardcoded API Secret Token",
        "severity": "CRITICAL",
        "category": "Security Vulnerability",
        "language": "Python",
        "file": "src/config/env.py",
        "line": 12,
        "description": "Production credentials are stored in source code.",
        "snippet": ['STRIPE_API_KEY = "sk_live_51N9..."'],
        "snippet_start": 12,
        "recommendation": ['Load it with os.environ["STRIPE_API_KEY"].strip().'],
    },
    {
        "id": "F-03",
        "title": "Insecure pickle.loads() Call",
        "severity": "HIGH",
        "category": "Security Vulnerability",
        "language": "Python",
        "file": "src/api/orders.py",
        "line": 103,
        "description": "Untrusted payloads are deserialized with pickle.",
        "snippet": ["payload = pickle.loads(request.body)"],
        "snippet_start": 103,
        "recommendation": ["Use JSON parsing plus schema validation."],
    },
    {
        "id": "F-04",
        "title": "N+1 ORM Query Inside Loop",
        "severity": "MEDIUM",
        "category": "Code Efficiency",
        "language": "Python",
        "file": "src/services/cart.py",
        "line": 64,
        "description": "One query is issued per cart item.",
        "snippet": ["for item in cart.items:", "    product = db.query(Product).get(item.product_id)"],
        "snippet_start": 64,
        "recommendation": ["Eager-load product relationships in one query."],
    },
    {
        "id": "F-05",
        "title": "Unused Import & Dead Variable",
        "severity": "LOW",
        "category": "Code Cleanliness",
        "language": "Python",
        "file": "src/utils/date.py",
        "line": 8,
        "description": "An unused import and variable remain in the module.",
        "snippet": ["import datetime", "legacy_format = '%Y-%m-%d'"],
        "snippet_start": 8,
        "recommendation": ["Remove the unused import and variable."],
    },
]

SAMPLE_HISTORY = [
    {
        "scan_id": "TR-006",
        "date": "2026-12-01 19:24",
        "directory": "/workspace/ecommerce-api",
        "status": "DONE",
        "total_findings": 18,
        "critical": 2,
        "high": 4,
        "medium": 7,
        "low": 5,
        "duration_seconds": 222,
        "pdf_path": "~/turity-reports/ecommerce-api_TR006.pdf",
        "note": "",
    },
    {
        "scan_id": "TR-005",
        "date": "2026-11-30 14:10",
        "directory": "/workspace/payment-svc",
        "status": "DONE",
        "total_findings": 4,
        "critical": 0,
        "high": 1,
        "medium": 3,
        "low": 0,
        "duration_seconds": 138,
        "pdf_path": "~/turity-reports/payment-svc_TR005.pdf",
        "note": "",
    },
    {
        "scan_id": "TR-004",
        "date": "2026-11-29 21:05",
        "directory": "/workspace/legacy-erp",
        "status": "ERR",
        "total_findings": 0,
        "critical": 0,
        "high": 0,
        "medium": 0,
        "low": 0,
        "duration_seconds": 480,
        "pdf_path": "",
        "note": "Timeout limit (08:00)",
    },
    {
        "scan_id": "TR-003",
        "date": "2026-11-28 16:40",
        "directory": "/workspace/ecommerce-api",
        "status": "DONE",
        "total_findings": 25,
        "critical": 5,
        "high": 6,
        "medium": 9,
        "low": 5,
        "duration_seconds": 245,
        "pdf_path": "~/turity-reports/ecommerce-api_TR003.pdf",
        "note": "",
    },
]


def _foundations_page(width=None):
    banner_width = (width - 12) if width is not None else None
    return c.card(
        c.doto_title(
            "TURITY",
            "Component gallery for every Turity feature",
            max_width=banner_width,
        ),
        c.label("SECTION LABEL", "extra hint · t.label"),
        Text("Body text uses t.text. Muted text explains context.", style="t.text"),
        Text("t.muted for secondary lines · t.faint for disabled hints.", style="t.muted"),
        Text(""),
        c.kv_grid(
            [
                ("Project path", "/workspace/ecommerce-api"),
                ("AI engine", "qwen2.5-coder-0.5b + Static"),
                ("Inspected scope", "142 files · 3.84 MB"),
                ("Timestamp", "2026-12-01 19:27 WIB"),
            ]
        ),
        Text(""),
        c.banner(
            "Theme tokens, containers and typography are loaded.",
            tone="success",
            title="READY",
            hint="Use the style names below instead of raw hex colors.",
        ),
        heading="Foundations",
        hint="CARD · TEXT · KV GRID · BANNER",
    )


def _controls_page():
    return c.card(
        c.input_field("luthfi.dev", heading="USERNAME", hint="↵ Enter"),
        Text(""),
        c.input_field(
            "sk-ant-api03-secret-key-9f3a",
            heading="API KEY",
            hint="masked",
            masked=True,
        ),
        Text(""),
        c.provider_tabs(
            [
                ("Claude", "sk-ant-..."),
                ("ChatGPT", "sk-proj-..."),
                ("DeepSeek", "sk-ds-..."),
                ("Gemini", "AIzaSy..."),
            ],
            selected_index=0,
        ),
        Text(""),
        c.numbered_choice(["LOW", "MEDIUM", "HIGH", "CRITICAL"], selected=1),
        Text(""),
        c.setting_row(
            "Terminal theme",
            Text("Dark  ·  Default", style="t.text"),
            description="Owned by the theme module.",
            selected=True,
            hint="[←/→] switch theme",
        ),
        c.button_row(
            [c.button("Skip", "S"), c.button("Save & Next", "Enter", primary=True)],
            note="Controls match the setup wizard and Settings screens.",
        ),
        heading="Controls",
        hint="INPUT · PROVIDER TABS · CHOICE · BUTTON",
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


def _states_page():
    progress = c.make_progress()
    task = progress.add_task(
        c.scan_label("Python", "src/auth/login.py"),
        total=142,
    )
    progress.update(task, completed=91)
    return c.card(
        progress,
        Text(""),
        c.summary_bar(
            [
                ("Operator", "luthfi.dev"),
                ("Model", "qwen2.5-coder-0.5b"),
                ("API", "Claude"),
            ],
            tag="READY",
        ),
        Text(""),
        c.banner(
            "Scan #TR-006 completed in 03m 42s.",
            tone="info",
            title="DONE",
            hint="Saved to History [H].",
        ),
        c.banner(
            "localStorage is unavailable; settings will not persist.",
            tone="warning",
            title="WARNING",
        ),
        c.banner(
            "Timeout limit reached. History keeps the partial scan.",
            tone="error",
            title="ERROR",
        ),
        Text(""),
        c.empty_state("No scans yet.", "Run a scan from 01 Input Directory."),
        heading="Progress & states",
        hint="PROGRESS · SUMMARY · BANNER · EMPTY",
    )


def _history_page(compact=False):
    return c.card(
        c.history_table(SAMPLE_HISTORY, selected_index=0, compact=compact),
        Text(""),
        c.summary_bar(
            [
                ("Selected", "/workspace/ecommerce-api"),
                ("Change", "Improved -7 issues vs Nov 28"),
            ]
        ),
        heading="Scan history",
        hint="4 RECORDS · ~/turity-reports",
    )


def _pages(theme_key="dark", width=None):
    return {
        "Foundations": _foundations_page(width),
        "Controls": _controls_page(),
        "Models": _models_page(),
        "Findings": _findings_page(theme_key),
        "States": _states_page(),
        "History": _history_page(compact=width is not None and width < 96),
    }


def _frame(body, name, hints):
    return layout.screen(
        body,
        layout.header(Text(name, style="t.label")),
        layout.footer(hints),
        center_body=False,
    )


def run_check(theme_key, width, height):
    pages = _pages(theme_key, width)
    console = Console(
        record=True,
        width=width,
        height=height,
        force_terminal=False,
        theme=Theme(theme.build_styles(theme_key)),
    )
    for name, body in pages.items():
        console.print(_frame(body, name, [("←/→", "Page"), ("Esc", "Quit")]), height=height)
        rendered = console.export_text()
        if not rendered.strip():
            raise SystemExit(f"Page rendered empty: {name}")
        print(f"  OK  {name:<12} {len(rendered.strip().splitlines()):>2} lines")
    print(
        f"\nOK: {len(pages)} pages rendered at {width}x{height} "
        f"using theme '{theme_key}'."
    )


def run_interactive(theme_key):
    console = theme.make_console(theme_key)
    pages = _pages(theme_key, console.width)
    names = list(pages)
    index = 0
    try:
        while True:
            frame = _frame(
                pages[names[index]],
                names[index],
                [("←/→", "Page"), ("Esc", "Quit")],
            )
            layout.show(console, frame)
            pressed = keys.read_key()
            if pressed == keys.ESC:
                return
            if pressed in (keys.RIGHT, keys.DOWN, "l", "j"):
                index = (index + 1) % len(names)
            elif pressed in (keys.LEFT, keys.UP, "h", "k"):
                index = (index - 1) % len(names)
    except KeyboardInterrupt:
        return
    finally:
        console.clear()


def main(argv=None):
    parser = argparse.ArgumentParser(description="Turity shared UI gallery")
    parser.add_argument("--check", action="store_true", help="render all pages and exit")
    parser.add_argument("--theme", default=theme.DEFAULT_THEME)
    parser.add_argument("--width", type=int, default=100)
    parser.add_argument("--height", type=int, default=34)
    arguments = parser.parse_args(argv)

    theme_key = arguments.theme if arguments.theme in theme.PALETTES else theme.DEFAULT_THEME
    if arguments.check:
        run_check(theme_key, arguments.width, arguments.height)
    else:
        run_interactive(theme_key)


if __name__ == "__main__":
    main()
