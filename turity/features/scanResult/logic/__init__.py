"""Materials 2, 3, 4, 7, 9, 10, 11, 12, 14: typed data, functions, loops,
arrays, sorting, linear search, and modules for scan-summary display.
"""

from importlib import import_module
from typing import Any

__all__ = [
    "demoSummary",
    "languageLabels",
    "ScanSummary",
    "buildBreakdownRows",
    "formatSummaryLines",
]


def __getattr__(name: str) -> Any:
    """Load public summary objects only when the caller requests them."""
    if name in __all__:
        summaryModule = import_module("turity.features.scanResult.logic.summaryData")
        return getattr(summaryModule, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
