import csv
import re
from datetime import datetime

from turity.shared.database.common import (
    HISTORY_PATH,
    _atomic_write,
    _path,
)

HISTORY_COLUMNS = [
    "scan_id",  # "TR-001"
    "date",  # "2026-12-01 19:24"
    "username",
    "directory",
    "status",  # "DONE" or "ERR"
    "total_files",
    "languages",  # "Python;JavaScript" in the file, a list after reading
    "critical",
    "high",
    "medium",
    "low",
    "total_findings",
    "duration_seconds",
    "pdf_path",  # empty until the report is exported
    "note",  # error reason when status is "ERR"
]

INT_COLUMNS = [
    "total_files",
    "critical",
    "high",
    "medium",
    "low",
    "total_findings",
    "duration_seconds",
]


# history.csv


def _ensure_history_file(path=None):
    path = _path(path, HISTORY_PATH)
    if not path.exists() or path.stat().st_size == 0:

        def write(file):
            csv.writer(file).writerow(HISTORY_COLUMNS)

        _atomic_write(path, write)


def read_history(newest_first=True, path=None):

    path = _path(path, HISTORY_PATH)
    _ensure_history_file(path)
    records = []
    with open(path, "r", encoding="utf-8", newline="") as file:
        for raw in csv.DictReader(file):
            row = {column: (raw.get(column) or "") for column in HISTORY_COLUMNS}
            for column in INT_COLUMNS:
                try:
                    row[column] = int(row[column])
                except (TypeError, ValueError):
                    row[column] = 0
            row["languages"] = [
                name for name in str(row["languages"]).split(";") if name
            ]
            records.append(row)
    if newest_first:
        records.reverse()
    return records


def _write_history(records, path=None):
    path = _path(path, HISTORY_PATH)

    def write(file):
        writer = csv.DictWriter(file, fieldnames=HISTORY_COLUMNS)
        writer.writeheader()
        for record in records:
            row = {column: record.get(column, "") for column in HISTORY_COLUMNS}
            if not isinstance(row["languages"], str):
                row["languages"] = ";".join(sorted(row["languages"]))
            writer.writerow(row)

    _atomic_write(path, write)


def next_scan_id(path=None):
    """Next free TR-### id based on the highest id already in history."""
    highest = 0
    for record in read_history(newest_first=False, path=path):
        match = re.fullmatch(r"TR-(\d+)", str(record["scan_id"]))
        if match:
            highest = max(highest, int(match.group(1)))
    return f"TR-{highest + 1:03d}"


def append_history(record, path=None):
    """Add one scan to history.csv. Missing columns are written as empty.

    `languages` may be a list or a set; it is stored joined by ';'.
    `date` defaults to now and `scan_id` to the next free number.
    """
    path = _path(path, HISTORY_PATH)
    _ensure_history_file(path)
    row = {column: record.get(column, "") for column in HISTORY_COLUMNS}
    if not row["scan_id"]:
        row["scan_id"] = next_scan_id(path)
    if not row["date"]:
        row["date"] = datetime.now().strftime("%Y-%m-%d %H:%M")
    if not isinstance(row["languages"], str):
        row["languages"] = ";".join(sorted(row["languages"]))
    with open(path, "a", encoding="utf-8", newline="") as file:
        csv.DictWriter(file, fieldnames=HISTORY_COLUMNS).writerow(row)
    return row["scan_id"]


def find_history(scan_id, path=None):
    """Return one record by id, or None when it does not exist."""
    for record in read_history(newest_first=False, path=path):
        if record["scan_id"] == scan_id:
            return record
    return None


def set_history_pdf(scan_id, pdf_path, path=None):
    """Store the exported PDF path on an existing scan row."""
    records = read_history(newest_first=False, path=path)
    found = False
    for record in records:
        if record["scan_id"] == scan_id:
            record["pdf_path"] = str(pdf_path)
            found = True
    if found:
        _write_history(records, path)
    return found
