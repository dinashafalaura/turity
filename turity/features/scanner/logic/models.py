"""Domain models and status constants for the Scanning feature."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from turity.shared.constants import MAX_FILES, SCAN_TIMEOUT_SECONDS

PHASE_DISCOVERING = "discovering"
PHASE_SCANNING = "scanning"
PHASE_FINALIZING = "finalizing"

STATUS_DONE = "DONE"
STATUS_CANCELLED = "CANCELLED"
STATUS_ERR = "ERR"


@dataclass(frozen=True)
class ScanConfig:
    target_dir: Path
    max_files: int = MAX_FILES
    timeout_seconds: int = SCAN_TIMEOUT_SECONDS
    enabled_languages: dict[str, str] = field(default_factory=dict)
    username: str = ""
    max_file_bytes: int = 2 * 1024 * 1024


@dataclass(frozen=True)
class FileMetrics:
    path: Path
    rel_path: str
    language: str
    skipped_reason: str | None = None


@dataclass(frozen=True)
class ScanProgress:
    phase: str
    current_file: str
    current_language: str
    files_scanned: int
    total_files: int
    discovered_files: int
    elapsed_seconds: float
    tech_stack: tuple[str, ...] = ()


@dataclass
class ScanResult:
    scan_id: str | None
    status: str
    directory_name: str
    directory_path: str
    total_files: int
    discovered_files: int
    truncated_by_max_files: bool
    tech_stack: list[str]
    languages: list[str]
    duration_seconds: int
    skipped_files: int
    warnings: list[str]
    file_metrics: list[FileMetrics] = field(default_factory=list)
    note: str = ""
