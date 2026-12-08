"""Reusable widgets for every Turity screen.

Each function returns a rich renderable. Nothing is printed here; put the
result inside layout.screen(...) and draw it with layout.show(...).

Shared data shapes
------------------
finding (dict), produced by the analyzer, used by findings and report:
    {
        "id": "F-01",
        "title": "SQL Injection (f-string query)",
        "severity": "CRITICAL",            # one of constants.SEVERITIES
        "category": "Security Vulnerability",
        "language": "Python",
        "file": "src/auth/login.py",
        "line": 48,
        "description": "Raw user input is ...",
        "snippet": ["def get_user(...):", "...", "query = f\"...\"", "..."],
        "snippet_start": 46,               # line number of snippet[0]
        "recommendation": ["Replace f-string ...", "Select only ..."],
    }

history record (dict), see shared/database/storage.py.
"""

from rich import box
from rich.align import Align
from rich.console import Group
from rich.panel import Panel
from rich.progress import (
    BarColumn,
    Progress,
    TaskProgressColumn,
    TextColumn,
    TimeElapsedColumn,
)
from rich.syntax import Syntax
from rich.table import Table
from rich.text import Text

from turity.shared.constants import (
    SCAN_TIMEOUT_SECONDS,
    SEVERITIES,
    SEVERITY_SHORT,
    THEMES,
)
from turity.shared.ui.doto import doto_lines, resolve_doto_mode
from turity.shared.ui.layout import BLANK
from turity.shared.ui.theme import get_palette

# Text helpers


def title(text, subtitle=None):
    """Big centered heading, e.g. 'WELCOME TO TURITY'."""
    spaced = " ".join(text.upper())
    parts = [Text(spaced, style="t.title", justify="center")]
    if subtitle:
        parts.append(Text(subtitle, style="t.muted", justify="center"))
    parts.append(Text(""))
    return Group(*parts)


def doto_title(
    text,
    subtitle=None,
    *,
    max_width=None,
    mode="auto",
    style="t.title",
    subtitle_style="t.muted",
    trailing_blank=True,
):
    """Centered 5x7 `Doto` pixel-matrix display heading with optional subtitle.

    Uses 4-row Unicode Half-Blocks (`▀▄█`) on wide terminals (`max_width >=`
    banner width), automatically switches to 4-row Quadrant Blocks on medium
    terminals (such as `80x24`), and falls back to a 1-line uppercase string
    on very narrow viewports or when `mode="plain"`.
    """
    lines = doto_lines(text, max_width=max_width, mode=mode)
    if len(lines) == 1:
        banner = Text(lines[0], style=style, justify="center")
    else:
        banner = Align.center(
            Text("\n".join(lines), style=style, no_wrap=True, overflow="crop")
        )
    parts = [banner]
    if subtitle:
        parts.append(Text(subtitle, style=subtitle_style, justify="center"))
    if trailing_blank:
        parts.append(Text(""))
    return Group(*parts)


def label(text, extra=None):
    """Small section label like 'USERNAME' or 'SELECT PROVIDER (4 SUPPORTED)'."""
    result = Text(text.upper(), style="t.label")
    if extra:
        result.append(f"   {extra}", style="t.faint")
    return result


def section_header(left, right=None):
    """One row with a label on the left and a hint on the right."""
    grid = Table.grid(expand=True)
    grid.add_column(justify="left")
    grid.add_column(justify="right")
    left_text = label(left) if isinstance(left, str) else left
    right_text = (
        Text(right, style="t.muted") if isinstance(right, str) else (right or "")
    )
    grid.add_row(left_text, right_text)
    return grid


def format_duration(seconds):
    """222 -> '03m 42s'."""
    seconds = int(seconds)
    return f"{seconds // 60:02d}m {seconds % 60:02d}s"


def scroll_window(selected_index, count, max_rows=None):
    """Return (start, end) so the selected row stays visible in a short list."""
    if not max_rows or max_rows <= 0 or count <= max_rows:
        return 0, count
    selected_index = max(0, min(selected_index, count - 1))
    start = max(0, selected_index - max_rows + 1)
    start = min(start, count - max_rows)
    return start, start + max_rows


def scan_label(language, path):
    """Progress line text: 'Analyzing [PYTHON] src/auth/login.py'."""
    return f"Analyzing [{language.upper()}] {path}"


# Containers


def card(*body, heading=None, hint=None, width=None, highlight=False):
    """Bordered panel on the surface color. Most content sits inside one."""
    items = list(body)
    if heading:
        items.insert(0, section_header(heading, hint))
        items.insert(1, Text(""))
    return Panel(
        Group(*items),
        box=box.SQUARE,
        style="t.surface",
        border_style="t.border.strong" if highlight else "t.border",
        padding=(1, 2),
        width=width,
    )


def modal(heading, *body, tag=None, buttons=None, width=80):
    """Centered dialog, e.g. the PDF export confirmation."""
    items = [section_header(Text(heading.upper(), style="t.title"), tag), Text("")]
    items.extend(body)
    if buttons:
        items.append(Text(""))
        items.append(button_row(buttons))
    return Panel(
        Group(*items),
        box=box.HEAVY,
        style="t.surface",
        border_style="t.border.strong",
        padding=(1, 3),
        width=width,
    )


# Inputs and buttons


def input_field(
    value="", heading=None, hint="↵ Enter", masked=False, placeholder="", focused=True
):
    """Text box drawn like '> luthfi.dev █        ↵ Enter'.

    This only draws the box. Read the actual text with keys.ask_text().
    """
    shown = value
    if masked and value:
        shown = value[:4] + "•" * max(len(value) - 8, 4) + value[-4:]
    text = Text()
    text.append("> ", style="t.accent")
    if shown:
        text.append(shown, style="t.input")
    else:
        text.append(placeholder, style="t.faint")
    if focused:
        text.append(" █", style="t.text")
    grid = Table.grid(expand=True)
    grid.add_column(justify="left", ratio=1)
    grid.add_column(justify="right")
    grid.add_row(text, Text(hint, style="t.muted"))
    box_panel = Panel(
        grid,
        box=box.SQUARE,
        style="t.input",
        border_style="t.border.strong" if focused else "t.border",
    )
    if heading:
        return Group(label(heading), box_panel)
    return box_panel


def button(text, key=None, primary=False, disabled=False):
    """'Next  [Enter]'. Primary buttons use the accent color."""
    style = "t.button"
    if primary:
        style = "t.button.primary"
    if disabled:
        style = "t.button.disabled"
    caption = f"  {text}  [{key}]  " if key else f"  {text}  "
    return Text(caption, style=style)


def button_row(buttons, note=None):
    """Buttons aligned right, optional muted note on the left."""
    row = Text()
    for index, item in enumerate(buttons):
        if index > 0:
            row.append("  ")
        row.append_text(item)
    grid = Table.grid(expand=True)
    grid.add_column(justify="left", ratio=1)
    grid.add_column(justify="right")
    grid.add_row(Text(note or "", style="t.muted"), row)
    return grid


# Choosers


def choice_row(options, selected, hint=None):
    """Horizontal single choice, as in Settings > Terminal Theme.

    options: list of (label, sublabel). selected: index of the active option.
    """
    grid = Table.grid(expand=True, padding=(0, 2))
    for _ in options:
        grid.add_column(ratio=1)
    names = []
    subs = []
    for index, (name, sub) in enumerate(options):
        if index == selected:
            names.append(Text(f"▸ {name}", style="t.title"))
        else:
            names.append(Text(f"  {name}", style="t.muted"))
        subs.append(Text(f"  {sub}", style="t.faint"))
    grid.add_row(*names)
    grid.add_row(*subs)
    return grid


def numbered_choice(options, selected):
    """'1: LOW   2: MEDIUM ✓   3: HIGH   4: CRITICAL' (min severity setting)."""
    text = Text()
    for index, name in enumerate(options):
        if index > 0:
            text.append("     ")
        if index == selected:
            text.append(f"{index + 1}: {name} ✓", style="t.title")
        else:
            text.append(f"{index + 1}: {name}", style="t.muted")
    return text


def radio(text, active, sub=None):
    """'(●) Local scan' / '( ) Off'."""
    result = Text()
    result.append(
        "(●) " if active else "( ) ", style="t.accent" if active else "t.faint"
    )
    result.append(text, style="t.title" if active else "t.muted")
    if sub:
        result.append(f"\n    {sub}", style="t.faint")
    return result


def checkbox_item(heading, description, tag="REQUIRED", checked=True):
    """Permission row in setup step 3."""
    grid = Table.grid(padding=(0, 2))
    grid.add_column(width=3)
    grid.add_column(width=10)
    grid.add_column(ratio=1)
    mark = Text("[x]" if checked else "[ ]", style="t.accent" if checked else "t.faint")
    body = Text(heading, style="t.title")
    body.append(f"\n{description}", style="t.muted")
    tag_style = "t.sev.high" if tag == "ELEVATED" else "t.key"
    grid.add_row(mark, Text(f" {tag} ", style=tag_style), body)
    return grid


def theme_preview(theme_key, selected=False):
    """Mini preview card for one theme, drawn in that theme's own colors."""
    p = get_palette(theme_key)
    name, tag = THEMES[theme_key]
    inner = Text()
    inner.append("TURITY", style=f"bold {p['text']}")
    inner.append("\n> /workspace/app", style=f"{p['text']} on {p['bg']}")
    inner.append("\n[OK] Ready · 0 issues", style=p["muted"])
    preview = Panel(
        inner, box=box.SQUARE, style=f"on {p['surface']}", border_style=p["border"]
    )
    caption = section_header(
        Text(
            ("▸ " if selected else "  ") + name,
            style="t.title" if selected else "t.text",
        ),
        Text(tag, style="t.info" if selected else "t.faint"),
    )
    return Panel(
        Group(preview, caption),
        box=box.SQUARE,
        style="t.selected" if selected else "t.surface",
        border_style="t.border.strong" if selected else "t.border",
    )


def theme_grid(selected_key):
    """2x2 grid of theme previews (setup wizard theme step)."""
    keys = list(THEMES)
    grid = Table.grid(expand=True, padding=(0, 1))
    grid.add_column(ratio=1)
    grid.add_column(ratio=1)
    for row in range(0, len(keys), 2):
        pair = keys[row : row + 2]
        grid.add_row(*[theme_preview(key, key == selected_key) for key in pair])
    return grid


def option_row(option, selected=False):
    """One selectable row for model/provider lists.

    option: {
        "name": "qwen2.5-coder-0.5b",
        "description": "Fast code analysis · Python, JS, TS, Go",
        "meta": "680 MB",
        "tag": "RECOMMENDED",
    }
    """
    name = option.get("name", "")
    description = option.get("description", "")
    meta = option.get("meta", "")
    tag = option.get("tag", "")
    body = Text(str(name), style="t.title")
    if description:
        body.append(f"\n{description}", style="t.muted")
    right = Text(justify="right")
    if meta:
        right.append(str(meta), style="t.muted")
    if tag:
        if meta:
            right.append("   ")
        tag_style = (
            "t.info" if str(tag).upper() in {"RECOMMENDED", "ACTIVE", "READY"} else "t.key"
        )
        right.append(f" {str(tag).upper()} ", style=tag_style)
    grid = Table.grid(expand=True, padding=(0, 1))
    grid.add_column(width=2)
    grid.add_column(ratio=1)
    grid.add_column(justify="right", no_wrap=True)
    marker = Text("▸", style="t.accent") if selected else Text("")
    grid.add_row(marker, body, right)
    if selected:
        return Panel(grid, box=BLANK, style="t.selected", padding=(0, 0))
    return grid


def option_list(options, selected_index=0, max_rows=None, heading=None, hint=None):
    """Vertical list of option_row items, scrolled to keep the selection visible."""
    start, end = scroll_window(selected_index, len(options), max_rows)
    visible = options[start:end]
    rows = []
    for offset, option in enumerate(visible):
        rows.append(option_row(option, start + offset == selected_index))
        rows.append(Text(""))
    if not options:
        rows.append(empty_state("No options available."))
    group = Group(*rows)
    if heading:
        return card(group, heading=heading, hint=hint)
    return group


def setting_row(label_text, control, description=None, selected=False, hint=None):
    """One Settings line: bold label on the left, current control on the right."""
    left = Text(str(label_text).upper(), style="t.title" if selected else "t.label")
    if description:
        left.append(f"\n{description}", style="t.muted")
    if isinstance(control, str):
        control = Text(control, style="t.text")
    grid = Table.grid(expand=True, padding=(0, 1))
    grid.add_column(ratio=1)
    grid.add_column(justify="right")
    grid.add_row(left, control)
    content = Group(grid, Text(hint, style="t.faint")) if hint else grid
    if selected:
        return Panel(content, box=BLANK, style="t.selected", padding=(0, 1))
    return content


def provider_tabs(providers, selected_index=0):
    """Horizontal provider chooser: Claude / ChatGPT / DeepSeek / Gemini.

    providers: [{"name": "Claude", "hint": "sk-ant-..."}] or
               [("Claude", "sk-ant-...")].
    """
    entries = []
    for item in providers:
        if isinstance(item, dict):
            entries.append((item.get("name", ""), item.get("hint", "")))
        else:
            entries.append((item[0], item[1] if len(item) > 1 else ""))
    grid = Table.grid(expand=True, padding=(0, 2))
    for _ in entries:
        grid.add_column(ratio=1)
    names = []
    hints = []
    for index, (name, hint) in enumerate(entries):
        if index == selected_index:
            names.append(Text(f"▸ {name}", style="t.title"))
            hints.append(Text(hint, style="t.info"))
        else:
            names.append(Text(f"  {name}", style="t.muted"))
            hints.append(Text(hint, style="t.faint"))
    grid.add_row(*names)
    grid.add_row(*hints)
    return grid


def summary_bar(items, tag=None, label_text="SUMMARY"):
    """One-line summary used by setup step 5 and the scan result.

    items: list of (label, value) pairs, or a dict.
    """
    pairs = list(items.items()) if isinstance(items, dict) else list(items)
    text = Text()
    text.append(f"{label_text.upper()}:   ", style="t.label")
    for index, (key, value) in enumerate(pairs):
        if index > 0:
            text.append("  ·  ", style="t.faint")
        if key is not None:
            text.append(f"{key}: ", style="t.muted")
        text.append(str(value), style="t.title")
    grid = Table.grid(expand=True)
    grid.add_column(ratio=1)
    grid.add_column(justify="right")
    tag_text = Text(f" {str(tag).upper()} ", style="t.ok") if tag else Text("")
    grid.add_row(text, tag_text)
    return grid


def banner(message, tone="info", title=None, hint=None):
    """Status strip. tone: info, success, warning or error."""
    tones = {
        "info": "t.info",
        "success": "t.ok",
        "warning": "t.sev.med.text",
        "error": "t.error",
    }
    style = tones.get(tone, tones["info"])
    content = Text()
    if title:
        content.append(str(title).upper(), style="t.title")
        content.append("\n")
    content.append(str(message), style=style)
    if hint:
        content.append(f"\n{hint}", style="t.muted")
    return Panel(
        content,
        box=box.SQUARE,
        style="t.surface",
        border_style=style,
        padding=(0, 2),
    )


def kv_grid(pairs, columns=2):
    """Grid of label/value cells, e.g. report metadata in a summary card."""
    pairs = list(pairs.items()) if isinstance(pairs, dict) else list(pairs)
    columns = max(1, columns)
    grid = Table.grid(expand=True, padding=(0, 2))
    for _ in range(columns):
        grid.add_column(ratio=1)
    cells = []
    for key, value in pairs:
        cell = Text(str(key).upper(), style="t.label")
        cell.append(f"\n{value}", style="t.text")
        cells.append(cell)
    for start in range(0, len(cells), columns):
        row = cells[start : start + columns]
        while len(row) < columns:
            row.append(Text(""))
        grid.add_row(*row)
    return grid


def empty_state(message="Nothing here yet.", hint=None):
    """Centered muted message for empty lists and search results."""
    parts = [Text(message, style="t.muted", justify="center")]
    if hint:
        parts.append(Text(hint, style="t.faint", justify="center"))
    return Align.center(Group(*parts))


# Severity and findings


def severity_style(severity):
    short = SEVERITY_SHORT.get(severity, "LOW").lower()
    return f"t.sev.{short}"


def badge(severity, long=False):
    """Colored tag: ' CRIT ' or ' CRITICAL ' when long=True."""
    caption = severity if long else SEVERITY_SHORT.get(severity, severity)
    return Text(f" {caption} ", style=severity_style(severity))


def count_severities(findings):
    counts = {name: 0 for name in SEVERITIES}
    for finding in findings:
        if finding["severity"] in counts:
            counts[finding["severity"]] += 1
    return counts


def severity_summary(counts):
    """'2 CRIT · 4 HIGH · 7 MED · 5 LOW' from {"CRITICAL": 2, ...}."""
    text = Text()
    for index, name in enumerate(SEVERITIES):
        if index > 0:
            text.append(" · ", style="t.faint")
        text.append(f"{counts.get(name, 0)} {SEVERITY_SHORT[name]}", style="t.muted")
    return text


def finding_row(finding, selected=False):
    """One entry of the left list on screen 03."""
    grid = Table.grid(expand=True, padding=(0, 1))
    grid.add_column(width=2)
    grid.add_column(width=6)
    grid.add_column(ratio=1)
    body = Text(finding["title"], style="t.title")
    body.append(
        f"\n{finding['file']}:{finding['line']}",
        style="t.info" if selected else "t.muted",
    )
    marker = Text("▸", style="t.accent") if selected else Text("")
    grid.add_row(marker, badge(finding["severity"]), body)
    if selected:
        return Panel(grid, box=BLANK, style="t.selected", padding=(0, 0))
    return grid


def finding_list(findings, selected_index=0, heading="Vulnerabilities", max_rows=None):
    """Left panel on screen 03. Scrolls so the selected row stays visible."""
    start, end = scroll_window(selected_index, len(findings), max_rows)
    visible = findings[start:end]
    rows = []
    for offset, finding in enumerate(visible):
        rows.append(finding_row(finding, start + offset == selected_index))
        rows.append(Text(""))
    if not findings:
        rows.append(
            Text("No findings at or above the severity threshold.", style="t.muted")
        )
    return card(
        *rows,
        heading=f"{heading} ({len(findings)})",
        hint=severity_summary(count_severities(findings)),
    )


def code_block(
    lines,
    start_line,
    flagged=(),
    fixed=(),
    language="python",
    theme_key="dark",
    heading=None,
    hint=None,
):
    """Source snippet with line numbers.

    flagged: line numbers drawn with a red background and '▶'.
    fixed:   line numbers drawn with a blue background and '✓'.
    """
    code = "\n".join(lines)
    syntax = Syntax(code, language, theme=get_palette(theme_key)["syntax"])
    highlighted = syntax.highlight(code).split("\n")
    table = Table.grid(expand=True, padding=(0, 1))
    table.add_column(justify="right", width=5)
    table.add_column(width=1)
    table.add_column(ratio=1)
    for offset, line_text in enumerate(highlighted):
        number = start_line + offset
        line_text.style = ""
        if number in flagged:
            table.add_row(
                Text(str(number), style="t.line.flag"),
                Text("▶", style="t.accent"),
                line_text,
                style="t.bg.flag",
            )
        elif number in fixed:
            table.add_row(
                Text(str(number), style="t.info"),
                Text("✓", style="t.info"),
                line_text,
                style="t.bg.fix",
            )
        else:
            table.add_row(Text(str(number), style="t.faint"), Text(""), line_text)
    items = []
    if heading:
        items.append(section_header(heading, hint))
        items.append(Text(""))
    items.append(table)
    return Panel(
        Group(*items),
        box=box.SQUARE,
        style="t.surface",
        border_style="t.border",
        padding=(1, 2),
    )


def finding_detail(finding, theme_key="dark"):
    """Right panel on screen 03: description, flagged code, recommendation."""
    head = Text()
    head.append_text(badge(finding["severity"], long=True))
    head.append(f"  {finding['title']}", style="t.title")
    location = f"{finding['file']} : Line {finding['line']}"
    snippet = code_block(
        finding.get("snippet", []),
        finding.get("snippet_start", finding["line"]),
        flagged={finding["line"]},
        language=finding.get("language", "text").lower(),
        theme_key=theme_key,
        heading=Text(f"DETECTED SYNTAX · {finding['file']}", style="t.error"),
        hint=Text(f"LINE {finding['line']} FLAGGED", style="t.error"),
    )
    steps = Text()
    for number, step in enumerate(finding.get("recommendation", []), start=1):
        if number > 1:
            steps.append("\n")
        steps.append(f"{number}. {step}", style="t.text")
    fix = card(
        steps,
        heading="Recommendation of optimization & fix",
        hint=Text(finding.get("category", "").upper(), style="t.info"),
    )
    return card(
        head,
        Text(""),
        Text(finding.get("description", ""), style="t.muted"),
        Text(""),
        snippet,
        fix,
        heading="Syntax & optimization recommendation",
        hint=Text(location, style="t.info"),
    )


# Progress (screen 02)


def make_progress():
    """Progress bar for the scanning screen.

    Usage inside a Live screen:
        progress = make_progress()
        task = progress.add_task(scan_label("Python", "src/app.py"), total=142)
        progress.update(task, advance=1, description=scan_label(lang, path))
    Put `progress` in the body of layout.screen(); it redraws itself.
    """
    limit = format_duration(SCAN_TIMEOUT_SECONDS).replace("m ", ":").replace("s", "")
    return Progress(
        TextColumn("{task.description}"),
        TextColumn("[t.muted]({task.completed} / {task.total} files)"),
        BarColumn(bar_width=None),
        TaskProgressColumn(),
        TextColumn("[t.faint]·"),
        TimeElapsedColumn(),
        TextColumn(f"[t.muted]/ {limit} max"),
        expand=True,
    )


# History ([H])


def history_findings_text(record):
    if record.get("status") != "DONE":
        return Text(record.get("note") or "--", style="t.error")
    text = Text(f"{record['total_findings']:<3} ", style="t.text")
    text.append(
        f"({record['critical']}C · {record['high']}H · {record['medium']}M · {record['low']}L)",
        style="t.muted",
    )
    return text


def history_table(records, selected_index=0, max_rows=None, compact=False):
    """Scan history table. `records` comes from storage.read_history().

    With compact=True the duration and PDF columns are hidden, which keeps the
    table readable on narrow terminals (80 columns).
    """
    table = Table(
        expand=True,
        box=box.SIMPLE_HEAD,
        style="t.surface",
        header_style="t.label",
        border_style="t.border",
        row_styles=None,
    )
    table.add_column("DATE & TIME", no_wrap=True)
    table.add_column("DIRECTORY PATH", ratio=2, overflow="ellipsis", no_wrap=True)
    table.add_column("STATUS", no_wrap=True)
    table.add_column("VULNERABILITIES", no_wrap=True)
    if not compact:
        table.add_column("DURATION", no_wrap=True)
        table.add_column("PDF REPORT", no_wrap=True)
    start, end = scroll_window(selected_index, len(records), max_rows)
    for index in range(start, end):
        record = records[index]
        selected = index == selected_index
        status_style = "t.ok" if record.get("status") == "DONE" else "t.error"
        cells = [
            Text(
                ("▸ " if selected else "  ") + record["date"],
                style="t.title" if selected else "t.text",
            ),
            Text(record["directory"], style="t.text"),
            Text(record["status"], style=status_style),
            history_findings_text(record),
        ]
        if not compact:
            cells.append(Text(format_duration(record["duration_seconds"]), style="t.muted"))
            cells.append(Text("Exported" if record.get("pdf_path") else "--", style="t.muted"))
        table.add_row(*cells, style="t.selected" if selected else None)
    if not records:
        cells = [Text("  No scans yet.", style="t.muted")] + [""] * (3 if compact else 5)
        table.add_row(*cells)
    return table


def centered(renderable):
    return Align.center(renderable)
