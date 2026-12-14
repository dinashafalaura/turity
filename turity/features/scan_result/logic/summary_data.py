"""Domain model and display formatting for the Scan Result feature."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ScanSummary:
    """Display metrics for a completed scan."""

    total_files: int
    language_count: int
    languages_breakdown: dict[str, int]
    total_functions: int | None = None
    total_variables: int | None = None
    total_findings: int | None = None


LANGUAGE_TAGS: dict[str, tuple[str, int]] = {
    "Python": ("PY", 1),
    "JavaScript": ("JS", 2),
    "TypeScript": ("TS", 3),
    "Go": ("GO", 4),
    "Java": ("JAVA", 5),
    "PHP": ("PHP", 6),
    "Ruby": ("RB", 7),
    "Rust": ("RS", 8),
    "C": ("C", 9),
    "C++": ("CPP", 10),
    "HTML": ("HTML", 11),
    "CSS": ("CSS", 12),
}


def build_breakdown_rows(
    breakdown: dict[str, int],
) -> list[tuple[str, str, int]]:
    """Create display rows in the supplied mapping order."""
    rows: list[tuple[str, str, int]] = []
    for language, files in breakdown.items():
        label = LANGUAGE_TAGS.get(language)
        tag = label[0] if label is not None else language[:1].upper()
        rows.append((language, tag, files))
    return rows


def format_summary_lines(summary: ScanSummary) -> list[str]:
    """Convert the supplied metrics and language breakdown into display text."""
    breakdown_text = ", ".join(
        f"{language} [{tag}] {files}"
        for language, tag, files in build_breakdown_rows(summary.languages_breakdown)
    )
    if not breakdown_text:
        breakdown_text = "None"

    lines = [f"Total files: {summary.total_files}"]
    if summary.total_functions is not None:
        lines.append(f"Number of functions: {summary.total_functions}")
    if summary.total_variables is not None:
        lines.append(f"Number of variables: {summary.total_variables}")
    if summary.total_findings is not None:
        lines.append(f"Total findings: {summary.total_findings}")
    lines.append(f"Language variety: {summary.language_count}")
    lines.append(f"Files by language: {breakdown_text}")
    return lines
