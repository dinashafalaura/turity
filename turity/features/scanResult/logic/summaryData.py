"""Materials 2, 3, 4, 7, 9, 10, 11, 12: typed values and display formatting.

The supplied totals are displayed as received; this module does not count or
aggregate scan data.
"""

from dataclasses import dataclass


@dataclass
class ScanSummary:
    """Finished values filled by a counting module outside this feature."""

    totalFiles: int
    totalFunctions: int
    totalVariables: int
    languageCount: int
    languagesBreakdown: dict[str, int]


demoSummary = ScanSummary(
    totalFiles=142,
    totalFunctions=318,
    totalVariables=1204,
    languageCount=3,
    languagesBreakdown={"Python": 98, "JavaScript": 13, "HTML": 31},
)

languageLabels: dict[str, tuple[str, int]] = {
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


def formatSummaryLines(summary: ScanSummary) -> list[str]:
    """Convert the supplied metrics and language breakdown into display text."""
    breakdownText = ", ".join(
        f"{language} [{tag}] {files}"
        for language, tag, files in buildBreakdownRows(
            summary.languagesBreakdown
        )
    )
    if not breakdownText:
        breakdownText = "None"
    return [
        f"Total files: {summary.totalFiles}",
        f"Number of functions: {summary.totalFunctions}",
        f"Number of variables: {summary.totalVariables}",
        f"Language variety: {summary.languageCount}",
        f"Files by language: {breakdownText}",
    ]


def buildBreakdownRows(
    breakdown: dict[str, int],
) -> list[tuple[str, str, int]]:
    """Create display rows in the supplied mapping order."""
    rows: list[tuple[str, str, int]] = []
    for language, files in breakdown.items():
        label = languageLabels.get(language)
        tag = label[0] if label is not None else language[:1].upper()
        rows.append((language, tag, files))
    return rows


def runSelfCheck() -> None:
    """Verify display formatting and breakdown ordering with hardcoded checks."""
    summaryLines = formatSummaryLines(demoSummary)
    joinedLines = "\n".join(summaryLines)
    assert "Total files: 142" in joinedLines, "Total files line must match 142."
    assert "Number of functions: 318" in joinedLines, "Functions line must match 318."
    assert "Number of variables: 1204" in joinedLines, "Variables line must match 1204."
    assert "Language variety: 3" in joinedLines, "Language variety line must match 3."

    breakdownRows = buildBreakdownRows(demoSummary.languagesBreakdown)
    expectedRows = [
        ("Python", "PY", 98),
        ("JavaScript", "JS", 13),
        ("HTML", "HTML", 31),
    ]
    assert breakdownRows == expectedRows, "Known languages must follow LANGUAGE_LABELS order."

    mixedRows = buildBreakdownRows({"Kotlin": 5, "Elixir": 2, "Python": 10})
    expectedMixed = [
        ("Kotlin", "K", 5),
        ("Elixir", "E", 2),
        ("Python", "PY", 10),
    ]
    assert mixedRows == expectedMixed, "Breakdown rows must preserve supplied values and order."


if __name__ == "__main__":
    runSelfCheck()
    print("logic.summary self-check passed.")


