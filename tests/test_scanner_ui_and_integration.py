"""UI, DB resilience, PTY SIGINT, and EOF tests for Screen 02 (Scanning)."""

from __future__ import annotations

import contextlib
import io
import os
import select
import signal
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

try:
    import fcntl
    import pty
    import termios
except ImportError:  # pragma: no cover - POSIX-only modules
    fcntl = None  # type: ignore[assignment]
    pty = None  # type: ignore[assignment]
    termios = None  # type: ignore[assignment]

from rich.cells import cell_len

from turity.features.scanner.database.scan_repository import (
    load_scan_config,
    record_scan_history,
)
from turity.features.scanner.logic.models import (
    PHASE_SCANNING,
    STATUS_CANCELLED,
    STATUS_DONE,
    STATUS_ERR,
    ScanConfig,
    ScanProgress,
    ScanResult,
)
from turity.features.scanner.ui.scanning_screen import (
    build_scan_summary_screen,
    build_scanning_screen,
    run_scanner,
)
from turity.shared import database
from turity.shared.ui import components as c
from turity.shared.ui import theme


class ScannerUIAndIntegrationTests(unittest.TestCase):
    def test_scanning_screen_renders_figma_2229_50_copy_and_elements(self) -> None:
        cfg = ScanConfig(
            target_dir=Path("/workspace/ecommerce-api"),
            timeout_seconds=480,
        )
        prog = ScanProgress(
            phase=PHASE_SCANNING,
            current_file="src/auth/login.py",
            current_language="Python",
            files_scanned=91,
            total_files=142,
            discovered_files=142,
            elapsed_seconds=134.0,
        )
        con = theme.make_console("dark", width=100, height=34, record=True, file=io.StringIO())
        con.print(build_scanning_screen(prog, cfg, frame=3, width=100, height=34), height=34)
        text = con.export_text()

        for expected in (
            "SCANNING VULNERABILITIES...",
            "disabled while scanning",
            "Analyzing src/auth/login.py  (91 / 142 files)",
            "64%",
            "02:14 / 08:00 max",
            "History [H] is unavailable while scan is running",
            "Esc×2 / Ctrl+C Cancel Scan",
            "TURITY TUI · LOCAL-FIRST",
            "██  ██  ██  ██",
        ):
            self.assertIn(expected, text)

        # First Esc renders double-Esc confirmation notice
        con_esc = theme.make_console("dark", width=100, height=34, record=True, file=io.StringIO())
        con_esc.print(
            build_scanning_screen(prog, cfg, frame=3, esc_confirm=True, width=100, height=34),
            height=34,
        )
        self.assertIn("Press [Esc] again to cancel scan", con_esc.export_text())

    def test_compact_60x20_header_card_and_summary_no_clipping(self) -> None:
        self.assertLessEqual(cell_len(c.middle_truncate("a" * 80, 15)), 15)
        self.assertLessEqual(cell_len(c.middle_truncate("漢字" * 20, 11)), 11)

        cfg = ScanConfig(
            target_dir=Path("/workspace/very-long-ecommerce-api-project-name"),
            timeout_seconds=480,
        )
        prog_full = ScanProgress(
            phase=PHASE_SCANNING,
            current_file="src/deeply/nested/module/authentication/handler.py",
            current_language="Python",
            files_scanned=410,
            total_files=820,
            discovered_files=820,
            elapsed_seconds=65.0,
        )
        summary = ScanResult(
            scan_id="TR-007",
            status=STATUS_DONE,
            directory_name="ecommerce-api",
            directory_path="/workspace/ecommerce-api",
            total_files=820,
            discovered_files=820,
            tech_stack=["React", "FastAPI", "Python", "TypeScript"],
            languages=["Python", "TypeScript"],
            duration_seconds=45,
            skipped_files=0,
            warnings=[],
        )

        for theme_key in ("dark", "light", "dark_inverted", "light_inverted"):
            for width, height in ((100, 34), (80, 24), (60, 20)):
                con = theme.make_console(
                    theme_key, width=width, height=height, record=True, file=io.StringIO()
                )
                con.print(
                    build_scanning_screen(prog_full, cfg, frame=1, width=width, height=height),
                    height=height,
                )
                active_txt = con.export_text()
                lines = active_txt.splitlines()
                self.assertEqual(len(lines), height, f"{theme_key} {width}x{height}")
                self.assertTrue(all(cell_len(line) <= width for line in lines))
                self.assertIn("■ TURITY", active_txt)
                self.assertNotIn("■ TURIT…", active_txt)
                self.assertIn("410 / 820 files", active_txt)
                self.assertNotIn("capped", active_txt.lower())
                self.assertIn("┌", active_txt)
                self.assertIn("└", active_txt)

                con2 = theme.make_console(
                    theme_key, width=width, height=height, record=True, file=io.StringIO()
                )
                con2.print(
                    build_scan_summary_screen(summary, width=width, height=height),
                    height=height,
                )
                sum_txt = con2.export_text()
                sum_lines = sum_txt.splitlines()
                self.assertEqual(len(sum_lines), height)
                self.assertTrue(all(cell_len(line) <= width for line in sum_lines))
                self.assertIn("■ TURITY", sum_txt)
                self.assertIn("┌", sum_txt)
                self.assertIn("└", sum_txt)
                self.assertIn("ecommerce-api", sum_txt)
                self.assertIn("820 / 820 files", sum_txt)
                self.assertNotIn("capped", sum_txt.lower())

    def test_no_programming_language_alert_modal_renders_across_viewports(self) -> None:
        err_result = ScanResult(
            scan_id=None,
            status=STATUS_ERR,
            directory_name="empty-docs",
            directory_path="/workspace/empty-docs",
            total_files=0,
            discovered_files=0,
            tech_stack=[],
            languages=[],
            duration_seconds=0,
            skipped_files=0,
            warnings=[],
            note="No programming language files detected in directory.",
        )
        for width, height in ((100, 34), (80, 24), (60, 20)):
            con = theme.make_console(
                "dark", width=width, height=height, record=True, file=io.StringIO()
            )
            con.print(
                build_scan_summary_screen(err_result, width=width, height=height),
                height=height,
            )
            txt = con.export_text()
            lines = txt.splitlines()
            self.assertEqual(len(lines), height)
            self.assertTrue(all(cell_len(line) <= width for line in lines))
            self.assertIn("NO LANGUAGE DETECTED", txt)
            self.assertIn("ERR", txt)
            self.assertIn("empty-docs", txt)

    def test_poll_key_cancels_while_key_reader_only_handles_confirmation(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir) / "proj"
            root.mkdir()
            for name in ("a.py", "b.py", "c.py"):
                (root / name).write_text("x = 1\n", encoding="utf-8")
            cfg_path = Path(tmpdir) / "configs.json"
            hist_path = Path(tmpdir) / "history.csv"
            con = theme.make_console("dark", width=100, height=34, record=True, file=io.StringIO())

            # key_reader has ONLY one Enter for post-scan dismissal; must NOT be consumed mid-scan
            confirm_keys = iter(["\r"])
            res = run_scanner(
                root,
                console=con,
                key_reader=lambda: next(confirm_keys),
                config_path=cfg_path,
                history_path=hist_path,
            )
            self.assertEqual(res.status, STATUS_DONE)
            self.assertEqual(res.total_files, 3)

            # Single Esc shows warning notice and does NOT cancel scan
            single_esc_poll = iter([None, "\x1b", None, None])
            confirm_single = iter(["\r"])
            res_single = run_scanner(
                root,
                console=con,
                poll_key=lambda: next(single_esc_poll, None),
                key_reader=lambda: next(confirm_single),
                config_path=cfg_path,
                history_path=hist_path,
            )
            self.assertEqual(res_single.status, STATUS_DONE)
            self.assertIn("Press [Esc] again to cancel", con.export_text())

            # Double Esc cancels mid-scan deterministically
            poll_seq = iter([None, "\x1b", "\x1b"])
            res_cancel = run_scanner(
                root,
                console=con,
                poll_key=lambda: next(poll_seq, None),
                config_path=cfg_path,
                history_path=hist_path,
            )
            self.assertEqual(res_cancel.status, STATUS_CANCELLED)

    def test_repository_resilience_corrupt_bool_config_and_unwritable_history(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            for payload in (
                "{broken json",
                "[]",
                '{"languages": null, "scan": null}',
                '{"languages": {".py": null}, "scan": {"timeout_seconds": false}}',
            ):
                bad_cfg = root / "bad.json"
                bad_cfg.write_text(payload, encoding="utf-8")
                warnings: list[str] = []
                cfg = load_scan_config(root, config_path=bad_cfg, warnings=warnings)
                self.assertEqual(cfg.timeout_seconds, 480)
                self.assertIn(".py", cfg.enabled_languages)

            # Normal history write uses "directory" column
            hist = root / "history.csv"
            sample = ScanResult(
                scan_id=None,
                status=STATUS_DONE,
                directory_name="app",
                directory_path="/tmp/app",
                total_files=4,
                discovered_files=4,
                    tech_stack=["Python"],
                languages=["Python"],
                duration_seconds=2,
                skipped_files=0,
                warnings=[],
            )
            scan_id = record_scan_history(sample, "Asep", history_path=hist)
            self.assertEqual(scan_id, "TR-001")
            rows = database.read_history(path=hist)
            self.assertEqual(rows[0]["directory"], "/tmp/app")

            # Unwritable history degrades gracefully across DONE, CANCELLED, ERR
            for st in (STATUS_DONE, STATUS_CANCELLED, STATUS_ERR):
                sample.status = st
                sample.scan_id = None
                sample.warnings = []
                with patch(
                    "turity.features.scanner.database.scan_repository.database.append_history",
                    side_effect=PermissionError("read-only"),
                ):
                    sid = record_scan_history(sample, "Asep", history_path=hist)
                self.assertIsNone(sid)
                self.assertTrue(any("History write skipped" in w for w in sample.warnings))

    @unittest.skipUnless(sys.platform != "win32" and pty is not None, "POSIX PTY tests")
    def test_controlling_pty_sigint_burst_cancels_and_returns_to_ready(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir) / "proj"
            root.mkdir()
            for idx in range(40):
                (root / f"mod_{idx:02d}.py").write_text("x = 1\ndef f():\n    return x\n", encoding="utf-8")

            fake_home = Path(tmpdir) / "home"
            fake_home.mkdir()
            repo_root = Path(__file__).resolve().parents[1]
            master_fd, slave_fd = pty.openpty()

            def _preexec() -> None:
                os.setsid()
                fcntl.ioctl(slave_fd, termios.TIOCSCTTY, 0)

            script = (
                "import time\n"
                "from pathlib import Path\n"
                "from turity.features.homepage.ui.homepage import run_homepage\n"
                "orig = Path.read_bytes\n"
                "def slow(self):\n"
                "    if self.suffix == '.py':\n"
                "        time.sleep(0.03)\n"
                "    return orig(self)\n"
                "Path.read_bytes = slow\n"
                "run_homepage()\n"
                "print('EXITED_CLEANLY')\n"
            )
            env = dict(os.environ)
            env["HOME"] = str(fake_home)
            proc = subprocess.Popen(
                [sys.executable, "-c", script],
                cwd=str(repo_root),
                env=env,
                stdin=slave_fd,
                stdout=slave_fd,
                stderr=slave_fd,
                preexec_fn=_preexec,
                close_fds=True,
            )
            os.close(slave_fd)

            chunks: list[bytes] = []

            def drain(secs: float) -> None:
                end = time.monotonic() + secs
                while time.monotonic() < end:
                    r, _, _ = select.select([master_fd], [], [], 0.05)
                    if not r:
                        continue
                    try:
                        c_bytes = os.read(master_fd, 65536)
                    except OSError:
                        break
                    if not c_bytes:
                        break
                    chunks.append(c_bytes)

            def wait_for(marker: bytes, secs: float = 5.0, start_idx: int = 0) -> None:
                end = time.monotonic() + secs
                while time.monotonic() < end:
                    if marker in b"".join(chunks[start_idx:]):
                        return
                    r, _, _ = select.select([master_fd], [], [], 0.05)
                    if not r:
                        continue
                    try:
                        c_bytes = os.read(master_fd, 65536)
                    except OSError:
                        break
                    if not c_bytes:
                        break
                    chunks.append(c_bytes)
                raise AssertionError(
                    f"Timed out waiting for {marker!r}; got tail: "
                    f"{b''.join(chunks)[-1200:]!r}"
                )

            try:
                wait_for(b"TURITY")
                # Enter target path -> starts scanning immediately on Enter
                os.write(master_fd, f"{root}\r".encode("utf-8"))
                wait_for(b"SCANNING VULNERABILITIES")
                ready_mark = len(chunks)
                # Send SIGINT burst during active scan -> must cancel & return to Homepage (not exit app)
                os.write(master_fd, b"\x03")
                os.kill(proc.pid, signal.SIGINT)
                wait_for(b"DIRECTORY PATH TO SCAN", start_idx=ready_mark)
                self.assertIsNone(proc.poll(), "App exited during scan SIGINT instead of returning to Homepage")
                # Now in Homepage: Ctrl+C exits cleanly
                os.write(master_fd, b"\x03")
                deadline = time.monotonic() + 5.0
                rc = proc.poll()
                while rc is None and time.monotonic() < deadline:
                    drain(0.1)
                    rc = proc.poll()
                if rc is None:
                    rc = proc.wait(timeout=1)
                drain(0.1)
            finally:
                os.close(master_fd)
                if proc.poll() is None:
                    proc.kill()

            out = b"".join(chunks).decode("utf-8", errors="replace")
            self.assertEqual(rc, 0)
            self.assertNotIn("Traceback", out)
            self.assertIn("EXITED_CLEANLY", out)

    def test_eoferror_and_eio_propagate_cleanly(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir) / "proj"
            root.mkdir()
            (root / "a.py").write_text("x = 1\n", encoding="utf-8")
            cfg_path = Path(tmpdir) / "configs.json"
            hist_path = Path(tmpdir) / "history.csv"
            con = theme.make_console("dark", width=100, height=34, file=io.StringIO())

            # Mid-scan EOFError propagates
            with self.assertRaises(EOFError):
                run_scanner(
                    root,
                    console=con,
                    poll_key=lambda: (_ for _ in ()).throw(EOFError()),
                    config_path=cfg_path,
                    history_path=hist_path,
                )

            # Post-scan summary EOFError propagates
            with self.assertRaises(EOFError):
                run_scanner(
                    root,
                    console=con,
                    key_reader=lambda: (_ for _ in ()).throw(EOFError()),
                    config_path=cfg_path,
                    history_path=hist_path,
                )

            # Empty non-TTY stdin (io.StringIO("")) propagates EOFError cleanly
            with patch.object(sys, "stdin", io.StringIO("")):
                with self.assertRaises(EOFError):
                    run_scanner(
                        root,
                        console=con,
                        config_path=cfg_path,
                        history_path=hist_path,
                    )

    def test_done_scan_opens_result_summary(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir) / "proj"
            root.mkdir()
            (root / "a.py").write_text("x = 1\n", encoding="utf-8")
            (root / "b.py").write_text("y = 2\n", encoding="utf-8")
            cfg_path = Path(tmpdir) / "configs.json"
            hist_path = Path(tmpdir) / "history.csv"
            con = theme.make_console("dark", width=100, height=34, record=True, file=io.StringIO())

            res = run_scanner(
                root,
                console=con,
                key_reader=iter(["\r"]).__next__,
                config_path=cfg_path,
                history_path=hist_path,
            )
            self.assertEqual(res.status, STATUS_DONE)
            txt = con.export_text()
            self.assertIn("SCAN SUMMARY", txt)
            self.assertIn("Python", txt)
            self.assertIn("TR-001", txt)

    def test_interactive_tty_skips_redundant_repaints_when_unchanged(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir) / "proj"
            root.mkdir()
            (root / "a.py").write_text("x = 1\n", encoding="utf-8")
            cfg_path = Path(tmpdir) / "configs.json"
            hist_path = Path(tmpdir) / "history.csv"
            con = theme.make_console("dark", width=100, height=34, file=io.StringIO())

            snap = ScanProgress(
                phase=PHASE_SCANNING,
                current_file="a.py",
                current_language="Python",
                files_scanned=1,
                total_files=1,
                discovered_files=1,
                elapsed_seconds=0.1,
            )
            done_res = ScanResult(
                scan_id="TR-001",
                status=STATUS_DONE,
                directory_name="proj",
                directory_path=str(root),
                total_files=1,
                discovered_files=1,
                    tech_stack=["Python"],
                languages=["Python"],
                duration_seconds=0,
                skipped_files=0,
                warnings=[],
            )
            polls = iter([None] * 8)

            def slow_poll(*_args, **_kwargs):
                try:
                    return next(polls)
                except StopIteration:
                    return None

            def fake_iter_scan(_cfg, *, cancel_event=None):
                yield snap
                time.sleep(0.08)
                yield done_res

            with (
                patch("turity.features.scanner.ui.scanning_screen.keys.is_tty", return_value=True),
                patch("turity.features.scanner.ui.scanning_screen.keys.raw_terminal", return_value=contextlib.nullcontext()),
                patch("turity.features.scanner.ui.scanning_screen._poll_tty_key", side_effect=slow_poll),
                patch("turity.features.scanner.ui.scanning_screen.iter_scan", side_effect=fake_iter_scan),
                patch("turity.features.scanner.ui.scanning_screen.run_summary_screen"),
                patch("turity.features.scanner.ui.scanning_screen.layout.show") as show_mock,
                patch("turity.features.scanner.ui.scanning_screen.time.monotonic", return_value=100.0),
            ):
                run_scanner(
                    root,
                    console=con,
                    config_path=cfg_path,
                    history_path=hist_path,
                )

            self.assertEqual(show_mock.call_count, 1)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
