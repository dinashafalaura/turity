"""History data access and display logic."""

from __future__ import annotations

from datetime import datetime

from turity.features.scan_result.logic import ScanSummary
from turity.shared.database import read_history


def get_all_records() -> list[dict]:
    """Load every scan record, newest first."""
    return read_history(newest_first=True)


def _short_date(value: object) -> str:
    try:
        parsed = datetime.strptime(str(value)[:10], "%Y-%m-%d")
    except (TypeError, ValueError):
        return "previous"
    return parsed.strftime("%b %d")


def get_comparison(records: list[dict], current_index: int) -> str | None:
    """Compare a DONE scan with the previous DONE scan of the same directory."""
    if not 0 <= current_index < len(records):
        return None

    current = records[current_index]
    if current.get("status") != "DONE":
        return None

    directory = current.get("directory")
    previous = next(
        (
            record
            for record in records[current_index + 1 :]
            if record.get("status") == "DONE"
            and record.get("directory") == directory
        ),
        None,
    )
    if previous is None:
        return None

    diff = int(current.get("total_findings") or 0) - int(
        previous.get("total_findings") or 0
    )
    when = _short_date(previous.get("date"))

    if diff < 0:
        return f"Improved {diff} issues vs {when}"
    if diff > 0:
        return f"Regressed +{diff} issues vs {when}"
    return f"No change vs {when}"


def summary_from_history(record: dict) -> ScanSummary:
    """Build the scan-result display model from one stored history row."""
    languages = record.get("languages") or []
    if isinstance(languages, str):
        languages = [name for name in languages.split(";") if name]

    return ScanSummary(
        total_files=int(record.get("total_files") or 0),
        language_count=len(languages),
        languages_breakdown={},
        total_findings=int(record.get("total_findings") or 0),
    )
