"""Unit and rendering tests for the Scan Result feature."""

from __future__ import annotations

import io
import unittest

from rich.cells import cell_len

from turity.features.scan_result import (
    ScanSummary,
    format_summary_lines,
    run_summary_screen,
)
from turity.features.scan_result.logic import build_breakdown_rows
from turity.features.scan_result.ui.summary_screen import summary_frame
from turity.shared.ui import theme


class ScanResultTests(unittest.TestCase):
    def test_summary_lines_and_breakdown_tags(self) -> None:
        summary = ScanSummary(
            total_files=12,
            language_count=4,
            languages_breakdown={
                "Python": 5,
                "JavaScript": 3,
                "HTML": 2,
                "Kotlin": 2,
            },
        )
        rows = build_breakdown_rows(summary.languages_breakdown)
        self.assertEqual(
            rows,
            [
                ("Python", "PY", 5),
                ("JavaScript", "JS", 3),
                ("HTML", "HTML", 2),
                ("Kotlin", "K", 2),
            ],
        )
        lines = format_summary_lines(summary)
        self.assertIn("Total files: 12", lines)
        self.assertIn("Language variety: 4", lines)
        self.assertTrue(any("Python [PY] 5" in line for line in lines))
        self.assertTrue(any("Kotlin [K] 2" in line for line in lines))

    def test_summary_screen_renders_without_clipping(self) -> None:
        summary = ScanSummary(
            total_files=14,
            language_count=2,
            languages_breakdown={"Python": 10, "TypeScript": 4},
        )
        for theme_key in ("dark", "light", "dark_inverted", "light_inverted"):
            for width, height in ((100, 34), (80, 24), (60, 20)):
                con = theme.make_console(
                    theme_key, width=width, height=height, record=True, file=io.StringIO()
                )
                con.print(
                    summary_frame(
                        con,
                        summary,
                        "/workspace/ecommerce-api",
                        scan_id="TR-009",
                        duration=18,
                    ),
                    height=height,
                )
                txt = con.export_text()
                lines = txt.splitlines()
                self.assertEqual(len(lines), height, f"{theme_key} {width}x{height}")
                self.assertTrue(all(cell_len(line) <= width for line in lines))
                self.assertIn("SCAN SUMMARY", txt)
                self.assertIn("■ TURITY", txt)
                if width >= 80:
                    self.assertIn("ecommerce-api", txt)
                else:
                    self.assertIn("mmerce-api", txt)

    def test_summary_hides_unavailable_symbol_counts(self) -> None:
        summary = ScanSummary(
            total_files=7,
            language_count=1,
            languages_breakdown={"Python": 7},
        )
        con = theme.make_console("dark", width=100, height=34, record=True, file=io.StringIO())
        con.print(summary_frame(con, summary, "/workspace/app"), height=34)
        txt = con.export_text()
        self.assertNotIn("Number of functions", txt)
        self.assertNotIn("Number of variables", txt)

        lines = "\n".join(format_summary_lines(summary))
        self.assertNotIn("Number of functions", lines)
        self.assertNotIn("Number of variables", lines)

    def test_summary_includes_recorded_findings_when_available(self) -> None:
        summary = ScanSummary(
            total_files=142,
            language_count=2,
            languages_breakdown={},
            total_findings=18,
        )
        con = theme.make_console("dark", width=100, height=34, record=True, file=io.StringIO())
        con.print(
            summary_frame(
                con,
                summary,
                "/workspace/ecommerce-api",
                scan_id="TR-006",
                duration=222,
            ),
            height=34,
        )
        txt = con.export_text()
        self.assertIn("Total findings", txt)
        self.assertIn("18", txt)

        lines = format_summary_lines(summary)
        self.assertIn("Total findings: 18", lines)

    def test_summary_hides_unavailable_findings(self) -> None:
        summary = ScanSummary(
            total_files=7,
            language_count=1,
            languages_breakdown={"Python": 7},
        )
        lines = "\n".join(format_summary_lines(summary))
        self.assertNotIn("Total findings", lines)

    def test_empty_summary_shows_empty_state(self) -> None:
        con = theme.make_console("dark", width=100, height=34, record=True, file=io.StringIO())
        con.print(summary_frame(con, None, "/workspace/empty"), height=34)
        txt = con.export_text()
        self.assertIn("No scan summary is available.", txt)
        self.assertIn("Done", txt)

    def test_run_summary_screen_returns_on_enter_esc_ctrl_c(self) -> None:
        summary = ScanSummary(
            total_files=3,
            language_count=1,
            languages_breakdown={"Python": 3},
        )
        con = theme.make_console("dark", width=100, height=34, file=io.StringIO())
        for raw_key in ("\r", "\x1b", "\x03"):
            run_summary_screen(
                con,
                summary,
                "/workspace/proj",
                scan_id="TR-001",
                duration=2,
                key_reader=lambda k=raw_key: k,
            )


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
