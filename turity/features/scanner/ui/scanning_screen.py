"""Screen 02 · Turity TUI — Scanning (Figma 2229:50) and interactive controller."""

from __future__ import annotations

import contextlib
import errno
import io
import os
import select
import signal
import sys
import threading
import time
from collections.abc import Callable
from pathlib import Path

from rich.align import Align
from rich.cells import cell_len
from rich.console import Console
from rich.layout import Layout
from rich.table import Table
from rich.text import Text

from turity.features.scan_result import ScanSummary, run_summary_screen
from turity.features.scanner.database.scan_repository import (
    load_scan_config,
    record_scan_history,
)
from turity.features.scanner.logic.models import (
    PHASE_DISCOVERING,
    STATUS_CANCELLED,
    STATUS_ERR,
    ScanConfig,
    ScanProgress,
    ScanResult,
)
from turity.features.scanner.logic.scanner_engine import iter_scan
from turity.shared.ui import components as c
from turity.shared.ui import keys, layout, theme

_IS_WINDOWS = sys.platform == "win32"

ESC_CONFIRM_WINDOW_SECONDS = 3.0

SCANNING_HINTS = [
    ("Scanning in progress — History [H] disabled", ""),
    ("Esc×2 / Ctrl+C", "Cancel Scan"),
]
SUMMARY_HINTS = [
    ("Enter / Esc", "Back to Homepage"),
    ("Ctrl+C", "Back"),
]


def _format_mm_ss(seconds: float) -> str:
    total = max(0, int(seconds))
    mins, secs = divmod(total, 60)
    return f"{mins:02d}:{secs:02d}"


def _card_dimensions(
    width: int, height: int
) -> tuple[int, tuple[int, int], int, bool, bool]:
    compact_w = width < 70
    if compact_w:
        card_width = max(1, min(70, width - 4))
    elif width >= 96:
        card_width = max(1, min(92, width - 6))
    else:
        card_width = max(1, min(70, width - 6, max(54, int(width * 0.72))))
    compact = (height <= 24) or compact_w
    padding = (0, 2) if compact else (1, 4)
    inner_width = max(16, card_width - 2 - (padding[1] * 2))
    return card_width, padding, inner_width, compact, compact_w


def _build_lock_notice(
    timeout_seconds: int,
    inner_width: int,
    *,
    esc_confirm: bool = False,
) -> Align:
    if esc_confirm:
        full_warn = "Press [Esc] again to cancel scan  ·  Scanning continues..."
        if cell_len(full_warn) + 2 <= inner_width:
            caption = full_warn
        else:
            caption = c.middle_truncate(
                "Press [Esc] again to cancel", max(10, inner_width - 2)
            )
        return Align.center(Text(f" {caption} ", style="t.banner.warn", no_wrap=True))

    limit_str = _format_mm_ss(timeout_seconds)
    full_notice = (
        f"History [H] is unavailable while scan is running  ·  "
        f"Auto-timeout guard at {limit_str}"
    )
    if cell_len(full_notice) + 2 <= inner_width:
        caption = full_notice
    else:
        short_notice = f"History [H] disabled · Timeout {limit_str}"
        caption = c.middle_truncate(short_notice, max(10, inner_width - 2))
    return Align.center(Text(f" {caption} ", style="t.banner.warn.muted", no_wrap=True))


def build_scanning_screen(
    progress: ScanProgress,
    config: ScanConfig,
    *,
    frame: int = 0,
    esc_confirm: bool = False,
    width: int = 100,
    height: int = 34,
) -> Layout:
    """Build Screen 02 (Figma 2229:50) for discovery or active progress."""
    card_width, padding, inner_width, compact, compact_w = _card_dimensions(
        width, height
    )
    target_str = str(config.target_dir)

    if progress.total_files > 0:
        pct = max(
            0,
            min(100, int(round((progress.files_scanned / progress.total_files) * 100))),
        )
    else:
        pct = 0

    is_analyzing = progress.phase != PHASE_DISCOVERING and progress.total_files > 0

    meta = c.scan_progress_meta(
        progress.current_file,
        pct,
        progress.elapsed_seconds,
        config.timeout_seconds,
        inner_width,
        rel_path=progress.current_file if is_analyzing else None,
        done=progress.files_scanned if is_analyzing else None,
        total=progress.total_files if is_analyzing else None,
    )

    items: list[object] = [
        c.square_loader(frame, compact=compact_w),
        c.doto_title(
            "SCANNING VULNERABILITIES...",
            c.middle_truncate(target_str, inner_width),
            max_width=inner_width,
            subtitle_style="t.text",
            trailing_blank=not compact,
        ),
        c.scan_progress_bar(progress.files_scanned, progress.total_files, inner_width),
        meta,
    ]
    if not compact:
        items.append(Text(""))
    items.append(
        _build_lock_notice(config.timeout_seconds, inner_width, esc_confirm=esc_confirm)
    )

    panel = c.card(*items, width=card_width, padding=padding)
    return layout.main_screen(
        Align.center(panel),
        target_str,
        history_disabled=True,
        hints=SCANNING_HINTS,
        center_body=True,
        width=width,
        height=height,
        include_version=False,
    )


def _format_files_summary(result: ScanResult) -> str:
    if result.skipped_files > 0:
        return f"{result.total_files} / {result.discovered_files} files ({result.skipped_files} skipped)"
    return f"{result.total_files} / {result.total_files} files"


def build_scan_summary_screen(
    result: ScanResult,
    *,
    width: int = 100,
    height: int = 34,
) -> Layout:
    """Build completion summary or alert-error pop-up card."""
    card_width, padding, inner_width, compact, compact_w = _card_dimensions(
        width, height
    )
    is_compact_summary = compact_w or height <= 20

    if result.status == STATUS_ERR:
        note_lower = result.note.lower()
        if "timeout" in note_lower:
            banner_title = "SCAN TIMEOUT"
        elif "no programming language" in note_lower:
            banner_title = "NO LANGUAGE DETECTED"
        else:
            banner_title = "SCAN ERROR"

        alert = c.alert_modal(
            banner_title,
            c.middle_truncate(
                result.note or "Scan failed due to an error.",
                max(12, card_width - 10),
            ),
            tone="error",
            detail=c.middle_truncate(
                f"Directory: {result.directory_name}",
                max(12, card_width - 8),
            ),
            buttons=[
                c.button(
                    "Enter / Esc  Back to Homepage",
                    primary=True,
                    compact=is_compact_summary,
                )
            ],
            width=card_width,
        )
        return layout.main_screen(
            Align.center(alert),
            result.directory_path,
            history_disabled=False,
            hints=SUMMARY_HINTS,
            center_body=True,
            width=width,
            height=height,
            include_version=False,
        )

    files_label = _format_files_summary(result)
    stack_label = ", ".join(result.tech_stack) if result.tech_stack else "None detected"
    scan_meta = (
        f"{result.scan_id or 'N/A'} · {c.format_duration(result.duration_seconds)}"
    )

    warn_msg: str | None = None
    warn_title = "WARN"
    if result.warnings:
        warn_msg = result.warnings[0]

    if is_compact_summary:
        val_max = max(10, inner_width - 11)
        grid = Table.grid(expand=True, padding=(0, 1))
        grid.add_column(width=10, no_wrap=True)
        grid.add_column(ratio=1, no_wrap=True)
        for lbl, val in (
            ("DIRECTORY", result.directory_name),
            ("FILES", files_label),
            ("STACK", stack_label),
            ("SCAN", scan_meta),
        ):
            grid.add_row(
                Text(lbl, style="t.label"),
                Text(c.middle_truncate(val, val_max), style="t.text", no_wrap=True),
            )
        items: list[object] = [
            c.section_header(Text("SCAN COMPLETE", style="t.title"), c.badge("DONE")),
            grid,
        ]
        if warn_msg:
            items.append(
                c.banner(
                    c.middle_truncate(warn_msg, max(10, inner_width - 8)),
                    tone="warning",
                    title="WARN",
                    flat=True,
                )
            )
        items.append(
            Text("Enter / Esc  Back to Homepage", style="t.muted", justify="center")
        )
    else:
        pairs = [
            ("Directory", result.directory_name),
            ("Files", files_label),
            ("Tech Stack", stack_label),
            ("Scan ID", scan_meta),
        ]
        items = [
            c.section_header(Text("SCAN COMPLETE", style="t.title"), c.badge("DONE")),
            c.kv_grid(pairs, columns=2),
        ]
        if warn_msg:
            items.append(
                c.banner(
                    warn_msg,
                    tone="warning",
                    title=warn_title,
                    flat=compact,
                )
            )
        if not compact:
            items.append(Text(""))
        items.append(
            Text("Enter / Esc  Back to Homepage", style="t.muted", justify="center")
        )

    panel = c.card(*items, width=card_width, padding=padding)
    return layout.main_screen(
        Align.center(panel),
        result.directory_path,
        history_disabled=False,
        hints=SUMMARY_HINTS,
        center_body=True,
        width=width,
        height=height,
        include_version=False,
    )


@contextlib.contextmanager
def _scoped_sigint_wakeup(cancel_event: threading.Event):
    """Install a race-free SIGINT wakeup (pipe on POSIX, Event on Windows)."""
    sigint_event = threading.Event()
    use_signal = (
        threading.current_thread() is threading.main_thread()
        and signal.getsignal(signal.SIGINT) != signal.SIG_IGN
    )
    if not use_signal:
        yield None, sigint_event
        return

    if _IS_WINDOWS:
        def _handle_win_sigint(_signum, _frame) -> None:
            cancel_event.set()
            sigint_event.set()

        prev_handler = signal.signal(signal.SIGINT, _handle_win_sigint)
        try:
            yield None, sigint_event
        finally:
            signal.signal(signal.SIGINT, prev_handler)
        return

    wake_r, wake_w = os.pipe()
    os.set_blocking(wake_r, False)
    os.set_blocking(wake_w, False)

    def _handle_sigint(_signum, _frame) -> None:
        cancel_event.set()
        sigint_event.set()
        try:
            os.write(wake_w, b"\x00")
        except OSError:
            pass

    prev_handler = signal.signal(signal.SIGINT, _handle_sigint)
    try:
        yield wake_r, sigint_event
    finally:
        signal.signal(signal.SIGINT, prev_handler)
        for fd in (wake_r, wake_w):
            try:
                os.close(fd)
            except OSError:
                pass


def _drain_pipe(fd: int | None) -> None:
    if fd is None:
        return
    while True:
        try:
            chunk = os.read(fd, 64)
            if not chunk:
                break
        except OSError:
            break


def _poll_tty_key(
    wake_r: int | None,
    sigint_event: threading.Event,
    timeout: float,
) -> str | None:
    """Wait up to ``timeout`` seconds for a TTY keypress or SIGINT wakeup."""
    if _IS_WINDOWS:
        try:
            if sigint_event.is_set():
                return keys.CTRL_C
            if keys.has_pending_input():
                return keys.read_key()
            sigint_event.wait(timeout)
            return keys.CTRL_C if sigint_event.is_set() else None
        except KeyboardInterrupt:
            return keys.CTRL_C

    if sigint_event.is_set():
        _drain_pipe(wake_r)
        return keys.CTRL_C

    try:
        stdin_fd = sys.stdin.fileno()
    except (OSError, ValueError, io.UnsupportedOperation) as exc:
        raise EOFError from exc

    watch = [stdin_fd] + ([wake_r] if wake_r is not None else [])
    try:
        rlist, _, _ = select.select(watch, [], [], timeout)
        if wake_r is not None and wake_r in rlist:
            _drain_pipe(wake_r)
        if sigint_event.is_set():
            return keys.CTRL_C
        if stdin_fd in rlist:
            return keys.read_key()
    except KeyboardInterrupt:
        return keys.CTRL_C
    except OSError as exc:
        if exc.errno in (errno.EIO, errno.EBADF):
            raise EOFError from exc
        raise
    return None


def _wait_for_dismiss(
    *,
    interactive_tty: bool,
    wake_r: int | None,
    sigint_event: threading.Event,
    key_reader: Callable[[], str] | None,
) -> None:
    """Block until Enter, Esc, or Ctrl+C dismisses the post-scan card."""
    sigint_event.clear()
    while True:
        if interactive_tty:
            pressed = _poll_tty_key(wake_r, sigint_event, timeout=0.1)
            if pressed is None:
                continue
        else:
            try:
                pressed = keys.read_key(key_reader)
            except KeyboardInterrupt:
                pressed = keys.CTRL_C
        if pressed in (keys.ENTER, keys.ESC, keys.CTRL_C) or sigint_event.is_set():
            sigint_event.clear()
            return


def _build_scan_summary(result: ScanResult) -> ScanSummary:
    """Map a completed scan to the Scan Result display model."""
    breakdown: dict[str, int] = {}
    for metric in result.file_metrics:
        if metric.skipped_reason is not None:
            continue
        breakdown[metric.language] = breakdown.get(metric.language, 0) + 1
    return ScanSummary(
        total_files=result.total_files,
        language_count=len(breakdown),
        languages_breakdown=breakdown,
    )


def _sync_show(active_console: Console, frame: Layout) -> None:
    """Render one frame using synchronized terminal updates when supported."""
    if active_console.is_terminal:
        active_console.file.write("\x1b[?2026h")
        try:
            layout.show(active_console, frame)
        finally:
            active_console.file.write("\x1b[?2026l")
            active_console.file.flush()
    else:
        layout.show(active_console, frame)


def _make_cancelled_fallback(config: ScanConfig, started_at: float) -> ScanResult:
    resolved = config.target_dir.resolve(strict=False)
    return ScanResult(
        scan_id=None,
        status=STATUS_CANCELLED,
        directory_name=resolved.name or str(resolved),
        directory_path=str(resolved),
        total_files=0,
        discovered_files=0,
        tech_stack=[],
        languages=[],
        duration_seconds=max(0, int(time.monotonic() - started_at)),
        skipped_files=0,
        warnings=[],
        note="Cancelled by user",
    )


def run_scanner(
    target_dir: Path,
    *,
    console: Console | None = None,
    key_reader: Callable[[], str] | None = None,
    poll_key: Callable[[], str | None] | None = None,
    cancel_event: threading.Event | None = None,
    config_path: Path | None = None,
    history_path: Path | None = None,
) -> ScanResult:
    """Run Screen 02 (Scanning) end-to-end and return the resulting ``ScanResult``.

    - ``key_reader`` is reserved strictly for post-scan confirmation/error prompts.
    - ``poll_key`` is the deterministic hook polled between active file steps in
      non-TTY/test mode (never falls back to ``key_reader`` mid-scan).
    - ``EOFError`` propagates unconditionally so callers exit cleanly.
    """
    config_warnings: list[str] = []
    config = load_scan_config(
        Path(target_dir), config_path=config_path, warnings=config_warnings
    )

    if console is None:
        theme_key = theme.load_saved_theme_key(config_path)
        active_console = theme.make_console(theme_key)
    else:
        theme_key = theme.DEFAULT_THEME
        active_console = console
    theme.ensure_console_theme(active_console, theme_key)

    stop_event = cancel_event if cancel_event is not None else threading.Event()
    interactive_tty = key_reader is None and poll_key is None and keys.is_tty()
    terminal_ctx = keys.raw_terminal() if interactive_tty else contextlib.nullcontext()
    started_at = time.monotonic()

    result: ScanResult | None = None

    with _scoped_sigint_wakeup(stop_event) as (wake_r, sigint_event):
        with terminal_ctx:
            try:
                if interactive_tty:
                    lock = threading.Lock()
                    latest_progress: list[ScanProgress | None] = [None]
                    final_box: list[ScanResult | None] = [None]
                    worker_err: list[BaseException | None] = [None]
                    done_event = threading.Event()

                    def _worker() -> None:
                        try:
                            for item in iter_scan(config, cancel_event=stop_event):
                                with lock:
                                    if isinstance(item, ScanResult):
                                        final_box[0] = item
                                    else:
                                        latest_progress[0] = item
                        except BaseException as exc:  # pragma: no cover - defensive
                            with lock:
                                worker_err[0] = exc
                        finally:
                            done_event.set()

                    thread = threading.Thread(target=_worker, daemon=True)
                    thread.start()

                    esc_armed_at: float | None = None
                    last_paint: tuple[object, ...] | None = None
                    if active_console.is_terminal:
                        active_console.show_cursor(False)
                    try:
                        while not done_event.is_set():
                            now = time.monotonic()
                            if (
                                esc_armed_at is not None
                                and (now - esc_armed_at) > ESC_CONFIRM_WINDOW_SECONDS
                            ):
                                esc_armed_at = None
                            with lock:
                                snap = latest_progress[0]
                            if snap is not None:
                                loader_frame = int((now - started_at) / 0.25) % 4
                                esc_confirm = esc_armed_at is not None
                                paint_key = (
                                    snap.phase,
                                    snap.files_scanned,
                                    snap.total_files,
                                    snap.discovered_files,
                                    snap.current_file,
                                    esc_confirm,
                                    loader_frame,
                                    active_console.width,
                                    active_console.height,
                                )
                                if paint_key != last_paint:
                                    _sync_show(
                                        active_console,
                                        build_scanning_screen(
                                            snap,
                                            config,
                                            frame=loader_frame,
                                            esc_confirm=esc_confirm,
                                            width=active_console.width,
                                            height=active_console.height,
                                        ),
                                    )
                                    last_paint = paint_key
                            pressed = _poll_tty_key(wake_r, sigint_event, timeout=0.05)
                            if pressed == keys.ESC:
                                press_now = time.monotonic()
                                if (
                                    esc_armed_at is not None
                                    and (press_now - esc_armed_at)
                                    <= ESC_CONFIRM_WINDOW_SECONDS
                                ):
                                    stop_event.set()
                                else:
                                    esc_armed_at = press_now
                            elif pressed == keys.CTRL_C or sigint_event.is_set():
                                stop_event.set()
                        thread.join(timeout=1.0)
                    except EOFError:
                        stop_event.set()
                        thread.join(timeout=1.0)
                        eof_res = final_box[0] or _make_cancelled_fallback(
                            config, started_at
                        )
                        eof_res.status = STATUS_ERR
                        eof_res.note = "Input stream closed (EOF)"
                        record_scan_history(
                            eof_res, config.username, history_path=history_path
                        )
                        raise
                    except KeyboardInterrupt:
                        stop_event.set()
                        thread.join(timeout=1.0)
                        with lock:
                            result = final_box[0] or _make_cancelled_fallback(
                                config, started_at
                            )
                        result.status = STATUS_CANCELLED
                        result.note = "Cancelled by user"
                    else:
                        with lock:
                            if worker_err[0] is not None:
                                err = worker_err[0]
                                result = _make_cancelled_fallback(config, started_at)
                                result.status = STATUS_ERR
                                result.note = str(err)
                            else:
                                result = final_box[0] or _make_cancelled_fallback(
                                    config, started_at
                                )
                    finally:
                        if active_console.is_terminal:
                            active_console.show_cursor(True)
                else:
                    # Deterministic synchronous stepping
                    step_idx = 0
                    esc_armed_at: float | None = None
                    for item in iter_scan(config, cancel_event=stop_event):
                        if isinstance(item, ScanResult):
                            result = item
                            break
                        now = time.monotonic()
                        if (
                            esc_armed_at is not None
                            and (now - esc_armed_at) > ESC_CONFIRM_WINDOW_SECONDS
                        ):
                            esc_armed_at = None
                        layout.show(
                            active_console,
                            build_scanning_screen(
                                item,
                                config,
                                frame=step_idx % 4,
                                esc_confirm=esc_armed_at is not None,
                                width=active_console.width,
                                height=active_console.height,
                            ),
                        )
                        step_idx += 1
                        if poll_key is not None:
                            try:
                                raw_polled = poll_key()
                            except KeyboardInterrupt:
                                raw_polled = keys.CTRL_C
                            except EOFError:
                                stop_event.set()
                                eof_res = _make_cancelled_fallback(config, started_at)
                                eof_res.status = STATUS_ERR
                                eof_res.note = "Input stream closed (EOF)"
                                record_scan_history(
                                    eof_res, config.username, history_path=history_path
                                )
                                raise
                            if raw_polled is not None:
                                norm = keys.normalize_key(
                                    raw_polled, raise_on_ctrl_c=False
                                )
                                if norm == keys.ESC:
                                    press_now = time.monotonic()
                                    if (
                                        esc_armed_at is not None
                                        and (press_now - esc_armed_at)
                                        <= ESC_CONFIRM_WINDOW_SECONDS
                                    ):
                                        stop_event.set()
                                    else:
                                        esc_armed_at = press_now
                                elif norm == keys.CTRL_C:
                                    stop_event.set()
                    if result is None:
                        result = _make_cancelled_fallback(config, started_at)
            except KeyboardInterrupt:
                stop_event.set()
                result = result or _make_cancelled_fallback(config, started_at)
                result.status = STATUS_CANCELLED
                result.note = "Cancelled by user"

            if config_warnings:
                result.warnings = [*config_warnings, *result.warnings]

            record_scan_history(result, config.username, history_path=history_path)

            if result.status == STATUS_CANCELLED:
                sigint_event.clear()
                return result

            if result.status == STATUS_ERR:
                layout.show(
                    active_console,
                    build_scan_summary_screen(
                        result,
                        width=active_console.width,
                        height=active_console.height,
                    ),
                )
                _wait_for_dismiss(
                    interactive_tty=interactive_tty,
                    wake_r=wake_r,
                    sigint_event=sigint_event,
                    key_reader=key_reader,
                )
                return result

    # Contexts are closed: normal Ctrl+C handling is active again.
    run_summary_screen(
        active_console,
        _build_scan_summary(result),
        result.directory_path,
        scan_id=result.scan_id,
        duration=result.duration_seconds,
        key_reader=key_reader,
    )
    return result
