"""Unit tests for the Scanning traversal and streaming engine."""

from __future__ import annotations

import os
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

from turity.features.scanner.logic.models import (
    STATUS_CANCELLED,
    STATUS_DONE,
    STATUS_ERR,
    ScanConfig,
    ScanProgress,
)
from turity.features.scanner.logic.scanner_engine import scan_directory

DEFAULT_LANGS = {
    ".py": "Python",
    ".js": "JavaScript",
    ".ts": "TypeScript",
    ".html": "HTML",
    ".css": "CSS",
}


class ScannerEngineTests(unittest.TestCase):
    def test_directory_name_and_nested_file_count(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir) / "my_project"
            (root / "src" / "ui").mkdir(parents=True)
            (root / "src" / "app.py").write_text("x = 1\ndef run():\n    return x\n", encoding="utf-8")
            (root / "src" / "ui" / "Card.tsx").write_text(
                "export const Card = () => <div>Hi</div>;\n", encoding="utf-8"
            )

            cfg = ScanConfig(target_dir=Path(str(root) + "/"), enabled_languages=DEFAULT_LANGS)
            result = scan_directory(cfg)

            self.assertEqual(result.status, STATUS_DONE)
            self.assertEqual(result.directory_name, "my_project")
            self.assertEqual(result.total_files, 2)
            self.assertEqual(result.discovered_files, 2)
            self.assertEqual(result.languages, ["Python", "TypeScript"])

        # Filesystem root name fallback ("/")
        with patch("os.walk", return_value=[]):
            root_cfg = ScanConfig(target_dir=Path("/"), enabled_languages=DEFAULT_LANGS)
            root_res = scan_directory(root_cfg)
            self.assertEqual(root_res.directory_name, "/")

    def test_no_programming_language_files_returns_err(self) -> None:
        # Empty directory -> ERR
        with tempfile.TemporaryDirectory() as tmpdir:
            cfg = ScanConfig(target_dir=Path(tmpdir), enabled_languages=DEFAULT_LANGS)
            result = scan_directory(cfg)

            self.assertEqual(result.status, STATUS_ERR)
            self.assertEqual(result.total_files, 0)
            self.assertEqual(result.discovered_files, 0)
            self.assertIn("No programming language files detected", result.note)

        # Non-programming files only (e.g. .txt, .html, .css) -> ERR
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "notes.txt").write_text("hello", encoding="utf-8")
            (root / "index.html").write_text("<div>Hi</div>", encoding="utf-8")
            (root / "style.css").write_text("body { color: red; }", encoding="utf-8")
            cfg = ScanConfig(target_dir=root, enabled_languages=DEFAULT_LANGS)
            result = scan_directory(cfg)

            self.assertEqual(result.status, STATUS_ERR)
            self.assertIn("No programming language files detected", result.note)

    def test_unreadable_target_root_returns_err(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir) / "locked"
            root.mkdir()
            cfg = ScanConfig(target_dir=root, enabled_languages=DEFAULT_LANGS)
            with patch("turity.features.scanner.logic.scanner_engine.os.access", return_value=False):
                result = scan_directory(cfg)

            self.assertEqual(result.status, STATUS_ERR)
            self.assertEqual(result.total_files, 0)
            self.assertIn("unreadable", result.note.lower())

        # Also verify root on_walk_error fallback when permissions vanish mid-walk
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir) / "race_locked"
            root.mkdir()
            cfg = ScanConfig(target_dir=root, enabled_languages=DEFAULT_LANGS)

            def fake_walk(top, *, topdown=True, followlinks=False, onerror=None):
                if onerror is not None:
                    err = PermissionError(13, "Permission denied", str(top))
                    onerror(err)
                return iter(())

            with patch("os.walk", side_effect=fake_walk):
                result = scan_directory(cfg)
            self.assertEqual(result.status, STATUS_ERR)
            self.assertEqual(result.total_files, 0)

    def test_exclusions_symlinks_binary_and_oversized_guard(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            for ignored in (".git", "node_modules", "__pycache__", ".venv"):
                d = root / ignored
                d.mkdir()
                (d / "skip.py").write_text("a = 1\n", encoding="utf-8")

            real_dir = root / "real"
            real_dir.mkdir()
            good = real_dir / "ok.py"
            good.write_text("x = 1\n", encoding="utf-8")
            (root / "link_dir").symlink_to(real_dir)
            (root / "link_file.py").symlink_to(good)
            (root / "bin.py").write_bytes(b"def f():\x00pass\n")
            (root / "big.py").write_text("a = 1\n" * 100, encoding="utf-8")

            cfg = ScanConfig(
                target_dir=root,
                enabled_languages=DEFAULT_LANGS,
                max_file_bytes=64,
            )
            result = scan_directory(cfg)

            self.assertEqual(result.status, STATUS_DONE)
            self.assertEqual(result.total_files, 1)
            self.assertEqual(result.skipped_files, 2)
            self.assertTrue(any("oversized" in w for w in result.warnings))
            self.assertTrue(any("binary" in w for w in result.warnings))

    def test_discovery_and_skipped_files_accounting(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "a.py").write_text("a = 1\n", encoding="utf-8")
            (root / "b.py").write_bytes(b"\x00binary")
            (root / "c.py").write_text("c = 1\n", encoding="utf-8")
            (root / "d.py").write_text("d = 1\n", encoding="utf-8")
            (root / "e.py").write_text("e = 1\n", encoding="utf-8")

            opened: list[str] = []
            orig_read_bytes = Path.read_bytes

            def tracking_read_bytes(self: Path) -> bytes:
                opened.append(self.name)
                return orig_read_bytes(self)

            cfg = ScanConfig(
                target_dir=root,
                enabled_languages=DEFAULT_LANGS,
            )
            with patch.object(Path, "read_bytes", tracking_read_bytes):
                result = scan_directory(cfg)

            self.assertEqual(result.status, STATUS_DONE)
            self.assertEqual(result.discovered_files, 5)
            self.assertEqual(result.skipped_files, 1)
            self.assertEqual(result.total_files, 4)
            self.assertEqual(opened, ["a.py", "b.py", "c.py", "d.py", "e.py"])

    def test_scan_processes_more_than_500_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            for index in range(520):
                (root / f"file_{index:04d}.py").write_text("x = 1\n", encoding="utf-8")

            result = scan_directory(
                ScanConfig(target_dir=root, enabled_languages=DEFAULT_LANGS)
            )

        self.assertEqual(result.status, STATUS_DONE)
        self.assertEqual(result.total_files, 520)
        self.assertEqual(result.discovered_files, 520)
        self.assertFalse(any("Capped" in warning for warning in result.warnings))

    def test_timeout_guard_aborts_with_err(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "a.py").write_text("a = 1\n", encoding="utf-8")
            (root / "b.py").write_text("b = 2\n", encoding="utf-8")

            ticks = iter([0.0, 0.1, 0.2, 500.0, 500.1, 500.2])
            cfg = ScanConfig(
                target_dir=root,
                timeout_seconds=10,
                enabled_languages=DEFAULT_LANGS,
            )
            with patch(
                "turity.features.scanner.logic.scanner_engine.time.monotonic",
                side_effect=lambda: next(ticks, 500.2),
            ):
                result = scan_directory(cfg)

            self.assertEqual(result.status, STATUS_ERR)
            self.assertIn("Timeout", result.note)

    def test_cancel_event_stops_mid_scan(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            for name in ("a.py", "b.py", "c.py"):
                (root / name).write_text("x = 1\n", encoding="utf-8")

            cancel = threading.Event()
            seen_files: list[str] = []

            def on_progress(prog: ScanProgress) -> None:
                if prog.phase == "scanning":
                    seen_files.append(prog.current_file)
                    if len(seen_files) == 1:
                        cancel.set()

            cfg = ScanConfig(target_dir=root, enabled_languages=DEFAULT_LANGS)
            result = scan_directory(cfg, cancel_event=cancel, on_progress=on_progress)

            self.assertEqual(result.status, STATUS_CANCELLED)
            self.assertEqual(result.total_files, 1)
            self.assertIn("Cancelled", result.note)

    def test_unreadable_file_and_non_utf8_and_python_syntax_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            (root / "a_unreadable.py").write_text("x = 1\n", encoding="utf-8")
            (root / "b_badutf8.py").write_bytes(b"# \xff\xfe\nx = 1\n")
            (root / "c_broken.py").write_text("def ok():\n    x = 1\nclass Bad(:\n", encoding="utf-8")

            orig_read_bytes = Path.read_bytes

            def flaky_read_bytes(self: Path) -> bytes:
                if self.name == "a_unreadable.py":
                    raise PermissionError("denied")
                return orig_read_bytes(self)

            cfg = ScanConfig(target_dir=root, enabled_languages=DEFAULT_LANGS)
            with patch.object(Path, "read_bytes", flaky_read_bytes):
                result = scan_directory(cfg)

            self.assertEqual(result.status, STATUS_DONE)
            self.assertEqual(result.skipped_files, 1)
            self.assertEqual(result.total_files, 2)
            self.assertTrue(any("unreadable" in w for w in result.warnings))


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
