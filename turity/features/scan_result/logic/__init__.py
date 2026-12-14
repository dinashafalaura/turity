"""Logic exports for the Scan Result feature."""

from turity.features.scan_result.logic.summary_data import (
    LANGUAGE_TAGS,
    ScanSummary,
    build_breakdown_rows,
    format_summary_lines,
)

__all__ = [
    "LANGUAGE_TAGS",
    "ScanSummary",
    "build_breakdown_rows",
    "format_summary_lines",
]
