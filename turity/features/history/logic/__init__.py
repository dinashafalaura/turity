"""Logic untuk fitur History [H].

    from turity.features.history.logic import (
        get_all_records,
        get_record_by_id,
        format_duration,
        format_vulnerabilities,
        get_pdf_status,
        get_comparison,
        seed_demo_records,
    )
"""

from turity.features.history.logic.historyManager import (
    format_duration,
    format_vulnerabilities,
    get_all_records,
    get_comparison,
    get_pdf_status,
    get_record_by_id,
    seed_demo_records,
)

__all__ = [
    "get_all_records",
    "get_record_by_id",
    "format_duration",
    "format_vulnerabilities",
    "get_pdf_status",
    "get_comparison",
    "seed_demo_records",
]
