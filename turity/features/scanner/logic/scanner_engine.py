"""Two-phase directory traversal and streaming scan engine."""

from __future__ import annotations

import os
import threading
import time
from collections.abc import Callable, Iterator
from pathlib import Path

from turity.features.scanner.logic.models import (
    PHASE_DISCOVERING,
    PHASE_FINALIZING,
    PHASE_SCANNING,
    STATUS_CANCELLED,
    STATUS_DONE,
    STATUS_ERR,
    FileMetrics,
    ScanConfig,
    ScanProgress,
    ScanResult,
)
from turity.features.scanner.logic.tech_stack import (
    MANIFEST_FILENAMES,
    build_effective_languages,
    detect_tech_stack,
)
from turity.shared.constants import (
    BINARY_EXTENSIONS,
    EXCLUDED_DIRS,
    NON_PROGRAMMING_LANGUAGES,
)


def _format_limit_mm_ss(seconds: int) -> str:
    mins, secs = divmod(max(0, int(seconds)), 60)
    return f"{mins:02d}:{secs:02d}"


def _make_result(
    *,
    status: str,
    directory_name: str,
    directory_path: str,
    total_files: int,
    discovered_files: int,
    truncated_by_max_files: bool,
    tech_stack: list[str],
    languages: list[str],
    started_at: float,
    skipped_files: int,
    warnings: list[str],
    file_metrics: list[FileMetrics],
    note: str = "",
) -> ScanResult:
    duration_seconds = max(0, int(time.monotonic() - started_at))
    return ScanResult(
        scan_id=None,
        status=status,
        directory_name=directory_name,
        directory_path=directory_path,
        total_files=total_files,
        discovered_files=discovered_files,
        truncated_by_max_files=truncated_by_max_files,
        tech_stack=tech_stack,
        languages=languages,
        duration_seconds=duration_seconds,
        skipped_files=skipped_files,
        warnings=warnings,
        file_metrics=file_metrics,
        note=note,
    )


def iter_scan(
    config: ScanConfig,
    *,
    cancel_event: threading.Event | None = None,
) -> Iterator[ScanProgress | ScanResult]:
    """Stream ``ScanProgress`` snapshots and finish by yielding ``ScanResult``."""
    started_at = time.monotonic()
    resolved = config.target_dir.resolve(strict=False)
    directory_name = resolved.name or str(resolved)
    directory_path = str(resolved)
    warnings: list[str] = []

    if (
        not resolved.exists()
        or not resolved.is_dir()
        or not os.access(resolved, os.R_OK | os.X_OK)
    ):
        yield _make_result(
            status=STATUS_ERR,
            directory_name=directory_name,
            directory_path=directory_path,
            total_files=0,
            discovered_files=0,
            truncated_by_max_files=False,
            tech_stack=[],
            languages=[],
            started_at=started_at,
            skipped_files=0,
            warnings=warnings,
            file_metrics=[],
            note=f"Directory is unreadable or does not exist: {resolved}",
        )
        return

    yield ScanProgress(
        phase=PHASE_DISCOVERING,
        current_file=f"Discovering files in {directory_name}...",
        current_language="",
        files_scanned=0,
        total_files=0,
        discovered_files=0,
        elapsed_seconds=0.0,
        tech_stack=(),
    )

    effective_langs = build_effective_languages(config.enabled_languages)
    manifest_paths: list[Path] = []
    eligible_entries: list[tuple[str, Path, str, str]] = []  # (rel_path, path, ext, lang)
    root_unreadable = False
    walk_skipped_dirs = 0

    def on_walk_error(err: OSError) -> None:
        nonlocal root_unreadable, walk_skipped_dirs
        if err.filename and Path(err.filename).resolve(strict=False) == resolved:
            root_unreadable = True
            return
        walk_skipped_dirs += 1
        warnings.append(f"Skipped unreadable directory: {err.filename or err}")

    # Phase 1: Discovery (pre-max_files)
    for dirpath, dirnames, filenames in os.walk(
        resolved, topdown=True, followlinks=False, onerror=on_walk_error
    ):
        if cancel_event is not None and cancel_event.is_set():
            yield _make_result(
                status=STATUS_CANCELLED,
                directory_name=directory_name,
                directory_path=directory_path,
                total_files=0,
                discovered_files=len(eligible_entries),
                truncated_by_max_files=False,
                tech_stack=[],
                languages=[],
                started_at=started_at,
                skipped_files=0,
                warnings=warnings,
                file_metrics=[],
                note="Cancelled by user",
            )
            return

        if time.monotonic() - started_at >= config.timeout_seconds:
            limit_str = _format_limit_mm_ss(config.timeout_seconds)
            yield _make_result(
                status=STATUS_ERR,
                directory_name=directory_name,
                directory_path=directory_path,
                total_files=0,
                discovered_files=len(eligible_entries),
                truncated_by_max_files=False,
                tech_stack=[],
                languages=[],
                started_at=started_at,
                skipped_files=0,
                warnings=warnings,
                file_metrics=[],
                note=f"Timeout limit ({limit_str})",
            )
            return

        current_dir = Path(dirpath)
        dirnames[:] = sorted(
            d
            for d in dirnames
            if d not in EXCLUDED_DIRS and not (current_dir / d).is_symlink()
        )

        for fname in sorted(filenames):
            fpath = current_dir / fname
            if fpath.is_symlink():
                continue
            if fname.lower() in MANIFEST_FILENAMES:
                manifest_paths.append(fpath)
            ext = fpath.suffix.lower()
            if ext in BINARY_EXTENSIONS:
                continue
            lang = effective_langs.get(ext)
            if lang is None:
                continue
            rel_path = fpath.relative_to(resolved).as_posix()
            eligible_entries.append((rel_path, fpath, ext, lang))

    if root_unreadable:
        yield _make_result(
            status=STATUS_ERR,
            directory_name=directory_name,
            directory_path=directory_path,
            total_files=0,
            discovered_files=0,
            truncated_by_max_files=False,
            tech_stack=[],
            languages=[],
            started_at=started_at,
            skipped_files=0,
            warnings=warnings,
            file_metrics=[],
            note=f"Directory is unreadable: {resolved}",
        )
        return

    eligible_entries.sort(key=lambda item: item[0])
    discovered_files = len(eligible_entries)
    truncated_by_max_files = discovered_files > config.max_files
    files_to_scan = eligible_entries[: config.max_files]
    if truncated_by_max_files:
        warnings.append(
            f"Capped scan at {config.max_files} / {discovered_files} eligible files."
        )

    # Phase 2: File validation & tech stack collection (post-max_files)
    total_to_scan = len(files_to_scan)
    analyzed_files = 0
    skipped_files = 0
    observed_languages: set[str] = set()
    file_metrics: list[FileMetrics] = []
    base_stack = tuple(detect_tech_stack(manifest_paths, []))

    for idx, (rel_path, fpath, ext, lang) in enumerate(files_to_scan, start=1):
        if cancel_event is not None and cancel_event.is_set():
            langs_sorted = sorted(observed_languages)
            yield _make_result(
                status=STATUS_CANCELLED,
                directory_name=directory_name,
                directory_path=directory_path,
                total_files=analyzed_files,
                discovered_files=discovered_files,
                truncated_by_max_files=truncated_by_max_files,
                tech_stack=detect_tech_stack(manifest_paths, langs_sorted),
                languages=langs_sorted,
                started_at=started_at,
                skipped_files=skipped_files,
                warnings=warnings,
                file_metrics=file_metrics,
                note="Cancelled by user",
            )
            return

        elapsed = time.monotonic() - started_at
        if elapsed >= config.timeout_seconds:
            langs_sorted = sorted(observed_languages)
            limit_str = _format_limit_mm_ss(config.timeout_seconds)
            yield _make_result(
                status=STATUS_ERR,
                directory_name=directory_name,
                directory_path=directory_path,
                total_files=analyzed_files,
                discovered_files=discovered_files,
                truncated_by_max_files=truncated_by_max_files,
                tech_stack=detect_tech_stack(manifest_paths, langs_sorted),
                languages=langs_sorted,
                started_at=started_at,
                skipped_files=skipped_files,
                warnings=warnings,
                file_metrics=file_metrics,
                note=f"Timeout limit ({limit_str})",
            )
            return

        yield ScanProgress(
            phase=PHASE_SCANNING,
            current_file=rel_path,
            current_language=lang,
            files_scanned=idx,
            total_files=total_to_scan,
            discovered_files=discovered_files,
            elapsed_seconds=elapsed,
            tech_stack=base_stack,
        )

        try:
            size = fpath.stat().st_size
        except OSError as exc:
            skipped_files += 1
            warnings.append(f"Skipped unreadable file: {rel_path} ({exc})")
            file_metrics.append(
                FileMetrics(path=fpath, rel_path=rel_path, language=lang, skipped_reason="unreadable")
            )
            continue

        if size > config.max_file_bytes:
            skipped_files += 1
            warnings.append(f"Skipped oversized file (>2 MB): {rel_path}")
            file_metrics.append(
                FileMetrics(path=fpath, rel_path=rel_path, language=lang, skipped_reason="oversized")
            )
            continue

        try:
            raw = fpath.read_bytes()
        except OSError as exc:
            skipped_files += 1
            warnings.append(f"Skipped unreadable file: {rel_path} ({exc})")
            file_metrics.append(
                FileMetrics(path=fpath, rel_path=rel_path, language=lang, skipped_reason="unreadable")
            )
            continue

        if b"\x00" in raw[:8192]:
            skipped_files += 1
            warnings.append(f"Skipped binary file: {rel_path}")
            file_metrics.append(
                FileMetrics(path=fpath, rel_path=rel_path, language=lang, skipped_reason="binary")
            )
            continue

        analyzed_files += 1
        observed_languages.add(lang)
        file_metrics.append(
            FileMetrics(
                path=fpath,
                rel_path=rel_path,
                language=lang,
            )
        )

    langs_sorted = sorted(observed_languages)
    final_stack = detect_tech_stack(manifest_paths, langs_sorted)

    yield ScanProgress(
        phase=PHASE_FINALIZING,
        current_file="Finalizing scan results...",
        current_language="",
        files_scanned=total_to_scan,
        total_files=total_to_scan,
        discovered_files=discovered_files,
        elapsed_seconds=time.monotonic() - started_at,
        tech_stack=tuple(final_stack),
    )

    has_programming_lang = any(
        lang not in NON_PROGRAMMING_LANGUAGES for lang in observed_languages
    )
    if analyzed_files == 0 or not has_programming_lang:
        yield _make_result(
            status=STATUS_ERR,
            directory_name=directory_name,
            directory_path=directory_path,
            total_files=analyzed_files,
            discovered_files=discovered_files,
            truncated_by_max_files=truncated_by_max_files,
            tech_stack=final_stack,
            languages=langs_sorted,
            started_at=started_at,
            skipped_files=skipped_files,
            warnings=warnings,
            file_metrics=file_metrics,
            note="No programming language files detected in directory.",
        )
        return

    yield _make_result(
        status=STATUS_DONE,
        directory_name=directory_name,
        directory_path=directory_path,
        total_files=analyzed_files,
        discovered_files=discovered_files,
        truncated_by_max_files=truncated_by_max_files,
        tech_stack=final_stack,
        languages=langs_sorted,
        started_at=started_at,
        skipped_files=skipped_files,
        warnings=warnings,
        file_metrics=file_metrics,
        note="",
    )


def scan_directory(
    config: ScanConfig,
    *,
    cancel_event: threading.Event | None = None,
    on_progress: Callable[[ScanProgress], None] | None = None,
) -> ScanResult:
    """Run ``iter_scan()`` synchronously and return the final ``ScanResult``."""
    final_result: ScanResult | None = None
    for item in iter_scan(config, cancel_event=cancel_event):
        if isinstance(item, ScanResult):
            final_result = item
        elif on_progress is not None:
            on_progress(item)
    if final_result is None:  # pragma: no cover - defensive
        raise RuntimeError("iter_scan ended without yielding ScanResult")
    return final_result
