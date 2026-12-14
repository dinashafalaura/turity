"""Tests for the History feature and its scan-result integration."""

from __future__ import annotations

import io
import unittest

from rich.cells import cell_len

from turity.features.history.logic.history_manager import (
    get_comparison,
    summary_from_history,
)
from turity.features.history.ui.history_screen import (
    ACTION_BACK,
    ACTION_OPEN,
    HistoryState,
    handle_history,
    history_frame,
    run_history,
)
from turity.shared.ui import keys, theme


def make_console(width: int = 100, height: int = 34):
    return theme.make_console(
        "dark",
        width=width,
        height=height,
        record=True,
        file=io.StringIO(),
    )


def record(
    scan_id: str = "TR-006",
    date: str = "2026-12-01 19:24",
    directory: str = "/workspace/ecommerce-api",
    status: str = "DONE",
    total_findings: int = 18,
    total_files: int = 142,
    duration_seconds: int = 222,
) -> dict:
    return {
        "scan_id": scan_id,
        "date": date,
        "username": "razzan",
        "directory": directory,
        "status": status,
        "total_files": total_files,
        "languages": ["Python", "JavaScript"],
        "critical": 2,
        "high": 4,
        "medium": 7,
        "low": 5,
        "total_findings": total_findings,
        "duration_seconds": duration_seconds,
        "pdf_path": "",
        "note": "" if status == "DONE" else "08:00",
    }


class HistoryLogicTests(unittest.TestCase):
    def test_comparison_uses_previous_done_scan_for_same_directory(self) -> None:
        records = [
            record("TR-006", "2026-12-01 19:24", "/workspace/ecommerce-api", total_findings=18),
            record("TR-005", "2026-11-30 14:10", "/workspace/payment-svc", total_findings=4),
            record("TR-003", "2026-11-28 16:40", "/workspace/ecommerce-api", total_findings=25),
        ]

        self.assertEqual(
            get_comparison(records, 0),
            "Improved -7 issues vs Nov 28",
        )

    def test_comparison_reports_regression_and_first_scan(self) -> None:
        regressed = [
            record("TR-006", "2026-12-01 19:24", total_findings=30),
            record("TR-003", "2026-11-28 16:40", total_findings=25),
        ]
        self.assertEqual(
            get_comparison(regressed, 0),
            "Regressed +5 issues vs Nov 28",
        )

        first = [record("TR-006", total_findings=18)]
        self.assertIsNone(get_comparison(first, 0))

    def test_comparison_skips_failed_and_unrelated_scans(self) -> None:
        records = [
            record("TR-006", "2026-12-01 19:24", total_findings=18),
            record("TR-005", "2026-11-30 14:10", status="ERR"),
            record("TR-004", "2026-11-29 21:05", "/workspace/other", total_findings=99),
            record("TR-003", "2026-11-28 16:40", total_findings=20),
        ]
        self.assertEqual(
            get_comparison(records, 0),
            "Improved -2 issues vs Nov 28",
        )
        self.assertIsNone(get_comparison(records[1:], 0))

    def test_summary_from_history_maps_recorded_metrics(self) -> None:
        summary = summary_from_history(record())

        self.assertEqual(summary.total_files, 142)
        self.assertEqual(summary.language_count, 2)
        self.assertEqual(summary.total_findings, 18)
        self.assertEqual(summary.languages_breakdown, {})
        self.assertIsNone(summary.total_functions)
        self.assertIsNone(summary.total_variables)


class HistoryScreenTests(unittest.TestCase):
    def test_handle_history_navigates_and_returns_actions(self) -> None:
        state = HistoryState([record("TR-006"), record("TR-005"), record("TR-004")])

        self.assertIsNone(handle_history(state, keys.DOWN))
        self.assertEqual(state.cursor, 1)
        self.assertIsNone(handle_history(state, keys.PAGE_DOWN))
        self.assertEqual(state.cursor, 2)
        self.assertIsNone(handle_history(state, keys.UP))
        self.assertEqual(state.cursor, 1)
        self.assertEqual(handle_history(state, keys.ENTER), ACTION_OPEN)
        self.assertEqual(handle_history(state, keys.ESC), ACTION_BACK)

        empty = HistoryState([])
        self.assertIsNone(handle_history(empty, keys.ENTER))

    def test_history_frame_renders_records_without_clipping(self) -> None:
        con = make_console()
        records = [
            record("TR-006"),
            record("TR-005", "2026-11-30 14:10", "/workspace/payment-svc"),
            record("TR-003", "2026-11-28 16:40", total_findings=25),
        ]
        con.print(history_frame(con, records, selected_index=0), height=34)
        text = con.export_text()

        self.assertIn("SCAN HISTORY", text)
        self.assertIn("ecommerce-api", text)
        self.assertIn("TR-006", text)
        self.assertIn("Improved", text)
        lines = text.splitlines()
        self.assertEqual(len(lines), 34)
        self.assertTrue(all(cell_len(line) <= 100 for line in lines))

    def test_history_frame_renders_empty_state(self) -> None:
        con = make_console()
        con.print(history_frame(con, [], selected_index=0), height=34)
        text = con.export_text()

        self.assertIn("No scans yet.", text)
        self.assertIn("0 RECORDS", text)

    def test_run_history_opens_done_record_and_returns_on_esc(self) -> None:
        con = make_console()
        records = [record("TR-006")]
        calls: list[tuple[object, str, str | None, int | None]] = []

        def fake_summary(
            console,
            summary,
            project_path,
            *,
            scan_id=None,
            duration=None,
            key_reader=None,
        ):
            calls.append((summary, project_path, scan_id, duration))

        key_iter = iter(["\r", "\x1b"])
        run_history(
            console=con,
            records=records,
            key_reader=lambda: next(key_iter),
            summary_runner=fake_summary,
        )

        self.assertEqual(len(calls), 1)
        summary, path, scan_id, duration = calls[0]
        self.assertEqual(path, "/workspace/ecommerce-api")
        self.assertEqual(scan_id, "TR-006")
        self.assertEqual(duration, 222)
        self.assertEqual(summary.total_findings, 18)

    def test_run_history_ignores_enter_for_failed_record(self) -> None:
        con = make_console()
        records = [record("TR-004", status="ERR")]
        calls: list[object] = []

        def fake_summary(*args, **kwargs):
            calls.append(args)

        key_iter = iter(["\r", "\x1b"])
        run_history(
            console=con,
            records=records,
            key_reader=lambda: next(key_iter),
            summary_runner=fake_summary,
        )

        self.assertEqual(calls, [])

    def test_run_history_ctrl_c_returns_cleanly(self) -> None:
        con = make_console()
        run_history(
            console=con,
            records=[],
            key_reader=lambda: "\x03",
        )


if __name__ == "__main__":
    unittest.main()
