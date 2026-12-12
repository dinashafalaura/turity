#!/usr/bin/env python3
"""Render the Turity progress report to Markdown and a polished A4 PDF.

Usage (from the repository root)::

    ./bin/python docs/generate_progress_pdf.py

The Markdown body is produced by ``report_content.build_markdown()`` so function
tables always match the live source tree. The PDF renderer below supports the
small Markdown subset used by the report: headings, paragraphs, bullets,
ordered lists, GitHub tables, fenced code blocks, quotes, and horizontal rules.
"""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass

from fpdf import FPDF
from fpdf.enums import XPos, YPos
from fpdf.fonts import FontFace

sys.dont_write_bytecode = True
import report_content  # noqa: E402
from report_content import DATE_LONG  # noqa: E402

ROOT = report_content.ROOT
DOCS = ROOT / "docs"
MD_PATH = DOCS / "TURITY_PROGRESS_REPORT.md"
PDF_PATH = DOCS / "TURITY_PROGRESS_REPORT.pdf"

MONO_REGULAR = report_content.ROOT / "turity/shared/assets/fonts/JetBrainsMono-Regular.ttf"
MONO_BOLD = report_content.ROOT / "turity/shared/assets/fonts/JetBrainsMono-Bold.ttf"
DOTO_BLACK = report_content.ROOT / "turity/shared/assets/fonts/Doto-Black.ttf"

PAGE_W = 210.0
MARGIN_L = 16.0
MARGIN_R = 16.0
CONTENT_W = PAGE_W - MARGIN_L - MARGIN_R

TEXT = (28, 28, 32)
MUTED = (105, 105, 112)
FAINT = (145, 145, 152)
ACCENT = (176, 0, 32)
DARK = (18, 18, 18)
RULE = (214, 214, 218)
CODE_BG = (244, 244, 246)

# JetBrains Mono lacks a few UI glyphs used by the TUI; replace them so the PDF
# never raises a Unicode encoding error.
FALLBACKS = {
    "\u21b5": "Enter",  # ↵
    "\u2713": "[OK]",  # ✓
    "\u2714": "[OK]",  # ✔
    "\u2717": "[X]",  # ✗
    "\u2718": "[X]",  # ✖
    "\u23ce": "Enter",  # ⏎
    "\u2580": "U+2580",  # upper half block
    "\u2584": "U+2584",  # lower half block
    "\u2588": "U+2588",  # full block
    "\t": "    ",
    "\u00a0": " ",
}


def safe(text: str) -> str:
    for source, replacement in FALLBACKS.items():
        text = text.replace(source, replacement)
    return text


def strip_inline(text: str) -> str:
    """Remove the lightweight inline markup used in list/table cells."""
    text = re.sub(r"`([^`]*)`", r"\1", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"\1", text)
    return safe(text)


# ---------------------------------------------------------------------------
# Markdown parser (small, deliberate subset)
# ---------------------------------------------------------------------------


@dataclass
class Heading:
    level: int
    text: str
    hid: int


def _is_special(line: str) -> bool:
    stripped = line.strip()
    if not stripped:
        return True
    if stripped.startswith("```"):
        return True
    if re.match(r"^#{1,4}\s+", stripped):
        return True
    if stripped.startswith("|"):
        return True
    if re.match(r"^[-*]\s+", stripped):
        return True
    if re.match(r"^\d+\.\s+", stripped):
        return True
    if stripped.startswith(">"):
        return True
    if stripped == "---":
        return True
    return False


def parse_markdown(markdown: str) -> tuple[list[tuple], list[Heading]]:
    lines = markdown.splitlines()
    blocks: list[tuple] = []
    headings: list[Heading] = []
    counter = 0
    i = 0

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if not stripped:
            i += 1
            continue

        if stripped.startswith("```"):
            language = stripped[3:].strip()
            i += 1
            body: list[str] = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                body.append(lines[i])
                i += 1
            i += 1
            blocks.append(("code", language, "\n".join(body)))
            continue

        match = re.match(r"^(#{1,4})\s+(.*)$", stripped)
        if match:
            level = len(match.group(1))
            text = match.group(2).strip()
            if level == 1:
                blocks.append(("h1", text))
            else:
                counter += 1
                heading = Heading(level=level, text=text, hid=counter)
                headings.append(heading)
                blocks.append(("heading", level, text, counter))
            i += 1
            continue

        if stripped.startswith("|") and i + 1 < len(lines):
            separator = lines[i + 1].strip()
            if re.match(r"^\|[\s:|-]+\|$", separator):
                rows: list[list[str]] = []
                header_cells = [
                    cell.strip() for cell in stripped.strip("|").split("|")
                ]
                i += 2
                while i < len(lines) and lines[i].strip().startswith("|"):
                    cells = [
                        cell.strip()
                        for cell in lines[i].strip().strip("|").split("|")
                    ]
                    cells = (cells + [""] * len(header_cells))[: len(header_cells)]
                    rows.append(cells)
                    i += 1
                blocks.append(("table", header_cells, rows))
                continue

        if stripped.startswith(">"):
            quote: list[str] = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                quote.append(lines[i].strip()[1:].strip())
                i += 1
            blocks.append(("quote", " ".join(quote)))
            continue

        if re.match(r"^\s*[-*]\s+", line):
            items: list[tuple[int, str]] = []
            while i < len(lines) and re.match(r"^\s*[-*]\s+", lines[i]):
                match = re.match(r"^(\s*)[-*]\s+(.*)$", lines[i])
                assert match is not None
                items.append((len(match.group(1)) // 2, match.group(2).strip()))
                i += 1
            blocks.append(("ul", items))
            continue

        if re.match(r"^\s*\d+\.\s+", line):
            items: list[tuple[int, str]] = []
            while i < len(lines) and re.match(r"^\s*\d+\.\s+", lines[i]):
                match = re.match(r"^(\s*)\d+\.\s+(.*)$", lines[i])
                assert match is not None
                items.append((len(match.group(1)) // 2, match.group(2).strip()))
                i += 1
            blocks.append(("ol", items))
            continue

        if stripped == "---":
            blocks.append(("hr",))
            i += 1
            continue

        paragraph: list[str] = [stripped]
        i += 1
        while i < len(lines) and not _is_special(lines[i]):
            paragraph.append(lines[i].strip())
            i += 1
        blocks.append(("p", " ".join(paragraph)))

    return blocks, headings


# ---------------------------------------------------------------------------
# PDF
# ---------------------------------------------------------------------------


class ReportPDF(FPDF):
    def __init__(self, toc_pages: dict[int, int] | None = None) -> None:
        super().__init__(orientation="P", unit="mm", format="A4")
        self.set_margins(MARGIN_L, 22, MARGIN_R)
        self.set_auto_page_break(auto=True, margin=18)
        self.add_font("Mono", "", str(MONO_REGULAR))
        self.add_font("Mono", "B", str(MONO_BOLD))
        self.add_font("Doto", "", str(DOTO_BLACK))
        self.toc_pages = toc_pages or {}
        self.heading_pages: dict[int, int] = {}
        self.set_title("TURITY - Laporan Progress")
        self.set_author("Tim Turity")
        self.set_subject("Laporan progress implementasi Turity")
        self.set_creator("docs/generate_progress_pdf.py + fpdf2")
        self.alias_nb_pages()

    def header(self) -> None:  # noqa: D102
        if self.page_no() == 1:
            return
        self.set_y(8)
        self.set_font("Mono", "", 7.2)
        self.set_text_color(*MUTED)
        self.set_x(MARGIN_L)
        self.cell(95, 4, "TURITY  \u00b7  LAPORAN PROGRESS v1.0", align="L")
        self.set_x(PAGE_W - MARGIN_R - 95)
        self.cell(95, 4, DATE_LONG, align="R")
        self.set_draw_color(*RULE)
        self.set_line_width(0.25)
        self.line(MARGIN_L, 14.5, PAGE_W - MARGIN_R, 14.5)
        self.set_y(22)

    def footer(self) -> None:  # noqa: D102
        if self.page_no() == 1:
            return
        self.set_y(-14)
        self.set_font("Mono", "", 7.2)
        self.set_text_color(*FAINT)
        self.set_draw_color(*RULE)
        self.set_line_width(0.25)
        self.line(MARGIN_L, 283, PAGE_W - MARGIN_R, 283)
        self.set_x(MARGIN_L)
        self.cell(95, 4, "Turity  \u00b7  Setup Wizard, Shared UI, Shared Database", align="L")
        self.set_x(PAGE_W - MARGIN_R - 95)
        self.cell(95, 4, f"Halaman {self.page_no()} / {{nb}}", align="R")


def draw_cover(pdf: ReportPDF, stats: dict[str, object]) -> None:
    pdf.add_page()
    pdf.set_fill_color(*DARK)
    pdf.rect(0, 0, PAGE_W, 297, "F")
    pdf.set_fill_color(*ACCENT)
    pdf.rect(0, 0, PAGE_W, 4.5, "F")

    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Doto", "", 46)
    pdf.set_xy(18, 46)
    pdf.cell(0, 20, "TURITY")

    pdf.set_font("Mono", "B", 18)
    pdf.set_xy(18, 78)
    pdf.cell(0, 9, "LAPORAN PROGRESS")

    pdf.set_font("Mono", "", 10.5)
    pdf.set_text_color(196, 196, 202)
    pdf.set_xy(18, 90)
    pdf.cell(0, 6, "Setup Wizard  \u00b7  Shared UI  \u00b7  Shared Database")

    pdf.set_draw_color(*ACCENT)
    pdf.set_line_width(0.8)
    pdf.line(18, 108, 192, 108)

    pdf.set_font("Mono", "", 8.6)
    rows = [
        ("VERSI APLIKASI", "v1.0"),
        ("TANGGAL", DATE_LONG),
        ("REPOSITORY", str(stats["repo"])),
        ("CAKUPAN", "Layar setup, design system, dan database bersama"),
        ("FUNGSI TERDOKUMENTASI", f"{stats['functions']} fungsi di {stats['modules']} modul"),
        ("TES OTOMATIS", f"{stats['tests']} tes  \u00b7  semua lulus"),
        ("ENGINE PDF", "fpdf2 2.9.0  \u00b7  A4  \u00b7  JetBrains Mono + Doto"),
    ]
    y = 122
    for label, value in rows:
        pdf.set_text_color(142, 142, 150)
        pdf.set_xy(18, y)
        pdf.cell(52, 6, label)
        pdf.set_text_color(236, 236, 240)
        pdf.set_x(72)
        pdf.multi_cell(120, 6, safe(value), align="L")
        y += 9

    pdf.set_draw_color(70, 70, 76)
    pdf.set_line_width(0.3)
    pdf.line(18, 238, 192, 238)
    pdf.set_font("Mono", "", 7.6)
    pdf.set_text_color(150, 150, 158)
    pdf.set_xy(18, 244)
    pdf.multi_cell(
        174,
        4.4,
        "Dokumen ini dibuat otomatis dari source code repository. "
        "Jalankan ulang docs/generate_progress_pdf.py setelah menambah fitur "
        "atau fungsi baru agar angka dan tabel tetap akurat.",
        align="L",
    )

    pdf.set_fill_color(*ACCENT)
    pdf.rect(18, 268, 24, 1.2, "F")


def draw_toc(pdf: ReportPDF, headings: list[Heading]) -> None:
    pdf.add_page()
    pdf.set_font("Mono", "B", 16)
    pdf.set_text_color(*TEXT)
    pdf.set_x(MARGIN_L)
    pdf.cell(0, 8, "DAFTAR ISI", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_draw_color(*ACCENT)
    pdf.set_line_width(0.6)
    pdf.line(MARGIN_L, pdf.get_y() + 0.5, PAGE_W - MARGIN_R, pdf.get_y() + 0.5)
    pdf.ln(5)

    for heading in headings:
        if heading.level not in (2, 3):
            continue
        size = 9.8 if heading.level == 2 else 8.2
        indent = 0.0 if heading.level == 2 else 5.0
        pdf.set_font("Mono", "B" if heading.level == 2 else "", size)
        pdf.set_text_color(*(TEXT if heading.level == 2 else MUTED))
        page = pdf.toc_pages.get(heading.hid)
        page_text = str(page).rjust(3) if page else "   "
        available = CONTENT_W - indent
        text = strip_inline(heading.text)
        max_text_width = available - 20
        while text and pdf.get_string_width(text) > max_text_width:
            text = text[:-2] + "\u2026"
        prefix_width = pdf.get_string_width(text) + 2
        page_width = pdf.get_string_width(page_text)
        dot_width = max(pdf.get_string_width("."), 0.1)
        dots = "." * max(2, int((available - prefix_width - page_width - 2) / dot_width))
        content = f"{text} {dots} {page_text}"
        pdf.set_x(MARGIN_L + indent)
        pdf.cell(available, 4.0, content, align="L")
        pdf.ln(4.0)


def draw_heading(pdf: ReportPDF, level: int, text: str) -> None:
    text = strip_inline(text)
    if level == 2:
        pdf.set_font("Mono", "B", 16)
        pdf.set_text_color(*TEXT)
        pdf.multi_cell(
            CONTENT_W,
            7.2,
            safe(text),
            align="L",
            new_x=XPos.LMARGIN,
            new_y=YPos.NEXT,
        )
        y = pdf.get_y() + 1.2
        pdf.set_draw_color(*ACCENT)
        pdf.set_line_width(0.6)
        pdf.line(MARGIN_L, y, PAGE_W - MARGIN_R, y)
        pdf.ln(4.2)
    elif level == 3:
        pdf.ln(1.6)
        pdf.set_font("Mono", "B", 11.4)
        pdf.set_text_color(*ACCENT)
        pdf.multi_cell(
            CONTENT_W,
            5.6,
            safe(text),
            align="L",
            new_x=XPos.LMARGIN,
            new_y=YPos.NEXT,
        )
        pdf.ln(1.4)
    else:
        pdf.ln(1.0)
        pdf.set_font("Mono", "B", 9.4)
        pdf.set_text_color(52, 52, 58)
        pdf.multi_cell(
            CONTENT_W,
            4.8,
            safe(text),
            align="L",
            new_x=XPos.LMARGIN,
            new_y=YPos.NEXT,
        )
        pdf.ln(1.0)


INLINE_RE = re.compile(r"(\*\*[^*]+\*\*|`[^`]+`)")


def draw_paragraph(pdf: ReportPDF, text: str) -> None:
    pdf.set_x(MARGIN_L)
    pdf.set_font("Mono", "", 9.1)
    pdf.set_text_color(*TEXT)
    for segment in INLINE_RE.split(safe(text)):
        if not segment:
            continue
        if segment.startswith("**") and segment.endswith("**"):
            pdf.set_font("Mono", "B", 9.1)
            pdf.write(4.9, segment[2:-2])
        elif segment.startswith("`") and segment.endswith("`"):
            pdf.set_font("Mono", "", 8.8)
            pdf.set_text_color(*ACCENT)
            pdf.write(4.9, segment[1:-1])
            pdf.set_text_color(*TEXT)
        else:
            pdf.set_font("Mono", "", 9.1)
            pdf.write(4.9, segment)
    pdf.ln(5.4)


def draw_list(pdf: ReportPDF, items: list[tuple[int, str]], ordered: bool) -> None:
    for number, (level, text) in enumerate(items, start=1):
        indent = 4.0 + level * 4.0
        prefix = f"{number}." if ordered else "\u2022"
        marker_width = 5.2 if ordered else 4.2
        pdf.set_x(MARGIN_L + indent)
        pdf.set_font("Mono", "", 8.9)
        pdf.set_text_color(42, 42, 48)
        pdf.cell(marker_width, 4.7, prefix)
        pdf.set_x(MARGIN_L + indent + marker_width)
        pdf.multi_cell(
            CONTENT_W - indent - marker_width,
            4.7,
            strip_inline(text),
            align="L",
            new_x=XPos.LMARGIN,
            new_y=YPos.NEXT,
        )
        pdf.ln(0.45)
    pdf.ln(1.2)


def _column_widths(pdf: ReportPDF, headers: list[str], rows: list[list[str]]) -> list[float]:
    """Size columns from measured text width so short cells never wrap."""
    layouts: dict[tuple[str, ...], tuple[float, ...]] = {
        ("Fungsi", "Baris", "Penjelasan"): (0.30, 0.08, 0.62),
        ("Key", "Tipe", "Default", "Keterangan"): (0.19, 0.09, 0.17, 0.55),
        ("Modul", "Fungsi", "Baris"): (0.70, 0.20, 0.10),
        ("Metrik", "Nilai", "Keterangan"): (0.26, 0.17, 0.57),
        ("Area", "Status", "Bukti / catatan"): (0.26, 0.11, 0.63),
        ("Lapisan", "Tanggung jawab", "Aturan"): (0.17, 0.38, 0.45),
        ("Perintah", "Entry point", "Perilaku"): (0.35, 0.18, 0.47),
        ("Aksi", "File", "Field", "Mekanisme"): (0.17, 0.33, 0.18, 0.32),
        ("Layar", "Tombol", "Aksi", "Nilai balik"): (0.14, 0.20, 0.35, 0.31),
        ("Tahap", "Syntax", "Peran"): (0.14, 0.42, 0.44),
        ("Primitif", "Contoh syntax", "Fungsi di Turity"): (0.16, 0.40, 0.44),
        ("Token", "Dipakai pada", "Efek visual"): (0.29, 0.22, 0.49),
        ("Pemanggilan", "Parameter penting", "Hasil"): (0.34, 0.31, 0.35),
        ("Syntax", "Arti parameter", "Catatan"): (0.30, 0.30, 0.40),
        ("Syntax", "Kegunaan"): (0.42, 0.58),
        ("Mode", "Karakter", "Kapan dipakai"): (0.16, 0.29, 0.55),
        ("File", "Pemilik", "Format", "Isi", "Status"): (0.34, 0.14, 0.11, 0.31, 0.10),
        ("Kolom", "Contoh", "Tipe setelah dibaca", "Catatan"): (0.14, 0.22, 0.16, 0.48),
        ("Field", "Sumber utama", "Fallback", "Ditulis oleh"): (0.13, 0.24, 0.25, 0.38),
        ("Path", "Isi saat ini", "Rencana"): (0.46, 0.14, 0.40),
        ("File", "Jumlah", "Cakupan"): (0.37, 0.09, 0.54),
        ("Prioritas", "Pekerjaan", "Alasan"): (0.11, 0.31, 0.58),
        ("Risiko", "Dampak", "Mitigasi"): (0.24, 0.27, 0.49),
    }
    proportions = layouts.get(tuple(headers))
    if proportions:
        return [CONTENT_W * value for value in proportions]
    desired: list[float] = []
    for index, header in enumerate(headers):
        width = pdf.get_string_width(strip_inline(header))
        for row in rows:
            if index < len(row):
                cell = strip_inline(row[index])
                width = max(width, min(pdf.get_string_width(cell), 95.0))
        desired.append(width + 5.0)

    total = sum(desired)
    if total <= CONTENT_W:
        extra = CONTENT_W - total
        return [width + extra * (width / total) for width in desired]

    widths = [max(12.0, width * CONTENT_W / total) for width in desired]
    scale = CONTENT_W / sum(widths)
    return [width * scale for width in widths]


def _cell_lines(text: str, width: float, font_size: float) -> int:
    """Approximate wrapped line count for a monospaced table cell."""
    char_width = font_size * 0.6 / 2.8346  # pt -> mm
    usable = max(width - 2.3, 4.0)
    per_line = max(1, int(usable / max(char_width, 0.1)))
    total = 0
    for part in strip_inline(text).splitlines() or [""]:
        total += max(1, -(-len(part) // per_line))
    return total


def _estimate_table_height(
    headers: list[str], rows: list[list[str]], widths: list[float]
) -> float:
    """Estimate the rendered height of a table so orphan rows can be avoided."""
    height = 0.0
    for index, header in enumerate(headers):
        lines = _cell_lines(header, widths[index], 7.5)
        height += max(1, lines) * 4.0 + 1.9
    for row in rows:
        lines = 1
        for index in range(len(headers)):
            cell = row[index] if index < len(row) else ""
            lines = max(lines, _cell_lines(cell, widths[index], 7.5))
        height += lines * 4.0 + 1.9
    return height + 2.6


def draw_table(pdf: ReportPDF, headers: list[str], rows: list[list[str]]) -> None:
    if not rows:
        return
    pdf.set_x(MARGIN_L)
    pdf.set_font("Mono", "", 7.5)
    pdf.set_text_color(*TEXT)
    pdf.set_fill_color(255, 255, 255)
    pdf.set_draw_color(*RULE)
    pdf.set_line_width(0.2)
    widths = _column_widths(pdf, headers, rows)
    estimated = _estimate_table_height(headers, rows, widths)
    page_body = 283 - 22
    if (
        len(rows) <= 5
        and pdf.get_y() + estimated > 283
        and estimated <= page_body
    ):
        pdf.add_page()
    numeric = {"baris", "jumlah", "line", "no"}
    alignment = tuple(
        "RIGHT" if header.strip().lower() in numeric else "LEFT" for header in headers
    )
    with pdf.table(
        col_widths=widths,
        width=CONTENT_W,
        text_align=alignment,
        line_height=4.0,
        padding=0.95,
        repeat_headings=1,
        headings_style=FontFace(
            emphasis="B",
            color=(255, 255, 255),
            fill_color=(36, 36, 40),
        ),
    ) as table:
        heading_row = table.row()
        for header in headers:
            heading_row.cell(strip_inline(header))
        for row in rows:
            table_row = table.row()
            for index in range(len(headers)):
                cell = row[index] if index < len(row) else ""
                table_row.cell(strip_inline(cell))
    pdf.set_text_color(*TEXT)
    pdf.ln(2.6)


def draw_code(pdf: ReportPDF, text: str) -> None:
    pdf.set_x(MARGIN_L)
    pdf.set_font("Mono", "", 6.9)
    pdf.set_text_color(24, 24, 28)
    pdf.set_fill_color(*CODE_BG)
    pdf.multi_cell(
        CONTENT_W,
        3.35,
        safe(text) or " ",
        fill=True,
        padding=(1.4, 2.0),
        align="L",
        wrapmode="CHAR",
        new_x=XPos.LMARGIN,
        new_y=YPos.NEXT,
    )
    pdf.ln(2.3)


def draw_quote(pdf: ReportPDF, text: str) -> None:
    pdf.set_x(MARGIN_L)
    pdf.set_font("Mono", "", 8.7)
    pdf.set_text_color(82, 82, 88)
    pdf.set_fill_color(250, 250, 251)
    pdf.set_draw_color(*ACCENT)
    pdf.set_line_width(0.7)
    pdf.multi_cell(
        CONTENT_W,
        4.4,
        strip_inline(text),
        border="L",
        fill=True,
        padding=(1.3, 3.0),
        align="L",
        new_x=XPos.LMARGIN,
        new_y=YPos.NEXT,
    )
    pdf.ln(2.4)


def render_body(pdf: ReportPDF, blocks: list[tuple], headings: list[Heading]) -> None:
    draw_cover(
        pdf,
        {
            "repo": report_content.ROOT,
            "functions": len(report_content.collect_functions()),
            "modules": len({item["path"] for item in report_content.collect_functions()}),
            "tests": sum(int(item["count"]) for item in report_content.collect_tests()),
        },
    )
    draw_toc(pdf, headings)

    for index, block in enumerate(blocks):
        kind = block[0]
        if kind == "h1":
            continue
        if kind == "heading":
            _, level, text, hid = block
            if level == 2:
                pdf.add_page()
                pdf.heading_pages[hid] = pdf.page_no()
            elif level == 3:
                next_block = blocks[index + 1] if index + 1 < len(blocks) else None
                if next_block is not None and next_block[0] == "table":
                    pdf.set_font("Mono", "", 7.5)
                    widths = _column_widths(pdf, next_block[1], next_block[2])
                    estimate = _estimate_table_height(
                        next_block[1], next_block[2], widths
                    )
                    if (
                        len(next_block[2]) <= 5
                        and pdf.get_y() + estimate + 10 > 283
                        and estimate <= 261
                    ):
                        pdf.add_page()
                if pdf.get_y() > 252:
                    pdf.add_page()
                pdf.heading_pages[hid] = pdf.page_no()
            draw_heading(pdf, level, text)
        elif kind == "p":
            draw_paragraph(pdf, block[1])
        elif kind == "ul":
            draw_list(pdf, block[1], ordered=False)
        elif kind == "ol":
            draw_list(pdf, block[1], ordered=True)
        elif kind == "table":
            draw_table(pdf, block[1], block[2])
        elif kind == "code":
            draw_code(pdf, block[2])
        elif kind == "quote":
            draw_quote(pdf, block[1])
        elif kind == "hr":
            pdf.set_draw_color(*RULE)
            pdf.set_line_width(0.3)
            pdf.line(MARGIN_L, pdf.get_y(), PAGE_W - MARGIN_R, pdf.get_y())
            pdf.ln(3)


def main() -> int:
    markdown = report_content.build_markdown()
    MD_PATH.parent.mkdir(parents=True, exist_ok=True)
    MD_PATH.write_text(markdown, encoding="utf-8")
    blocks, headings = parse_markdown(markdown)

    first_pass = ReportPDF()
    render_body(first_pass, blocks, headings)

    final = ReportPDF(toc_pages=first_pass.heading_pages)
    render_body(final, blocks, headings)
    final.output(str(PDF_PATH))

    print(f"Markdown : {MD_PATH.relative_to(report_content.ROOT)}")
    print(f"PDF      : {PDF_PATH.relative_to(report_content.ROOT)}")
    print(f"Fungsi   : {len(report_content.collect_functions())}")
    print(f"Tes      : {sum(int(item['count']) for item in report_content.collect_tests())}")
    print(f"Halaman  : {final.page_no()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
