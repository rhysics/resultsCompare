"""Results from a spreadsheet: one row per result."""

import csv
from pathlib import Path
from typing import Any, Callable, Dict

TRUE = ("true", "yes", "1")
FALSE = ("false", "no", "0")


def _boolean(text: str) -> bool:
    if text.lower() in TRUE + FALSE:
        return text.lower() in TRUE
    raise ValueError


FIELDS: Dict[str, Callable[[str], Any]] = {
    "name": str,
    "order": int,
    "value": float,
    "limit": str.lower,
    "cl": float,
    "group": str,
    "subgroup": str,
    "source": str,
    "is_published": _boolean,
    "is_this_work": _boolean,
    "show_breakdown": _boolean,
}
STYLE = ("color", "marker")
SIDES = ("_plus", "_minus")


def _entry(cells: Dict[str, str]) -> Dict[str, Any]:
    entry: Dict[str, Any] = {}
    errors: Dict[str, Any] = {}

    for column, text in cells.items():
        lower = column.lower()
        if not text:
            continue
        try:
            if lower in FIELDS:
                entry[lower] = FIELDS[lower](text)
            elif lower in STYLE:
                entry.setdefault("style", {})[lower] = text
            elif lower.endswith(SIDES):
                # total_plus and total_minus make an asymmetric "total"
                source, side = column.rsplit("_", 1)
                source = "total" if source.lower() == "total" else source
                errors.setdefault(source, {})[side.lower()] = float(text)
            else:
                # Any other column is an uncertainty source
                errors["total" if lower == "total" else column] = float(text)
        except ValueError:
            raise ValueError(f"column {column!r}: cannot read {text!r}") from None

    if errors:
        entry["uncertainties"] = errors
    return entry


def read_csv(path: Path) -> Dict[str, Any]:
    """
    Read a CSV file into the layout of a results file. It holds results only.
    Without an "order" column, the first row is at the top of the plot.
    """
    # utf-8-sig drops the byte order mark that Excel writes
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = [[cell.strip() for cell in row] for row in csv.reader(f)]
    rows = [row for row in rows if any(row)]
    if len(rows) < 2:
        raise ValueError(f"{path} needs a header row and at least one result")

    header, body = rows[0], rows[1:]
    # Spreadsheets often leave empty columns at the end
    while header and not header[-1]:
        header = header[:-1]
    lowered = [h.lower() for h in header]
    if "" in header or len(set(lowered)) != len(lowered):
        raise ValueError(f"{path}: column names must be present and different")
    if "name" not in lowered:
        raise ValueError(f"{path}: the header row needs a 'name' column")

    results = []
    for number, row in enumerate(body, start=1):
        if any(row[len(header) :]):
            raise ValueError(f"{path}, result {number}: more cells than columns")
        try:
            entry = _entry(dict(zip(header, row)))
        except ValueError as e:
            raise ValueError(f"{path}, result {number}: {e}") from None
        if "order" not in lowered:
            # A smaller order is drawn higher up
            entry["order"] = 10 * number
        results.append(entry)

    return {"results": results}
