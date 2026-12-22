"""The comparison as a LaTeX or Markdown table, rounded like the plot."""

import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from resultsCompare.io.json_loader import load_results
from resultsCompare.plotting.vertical import (
    _common_exponent,
    _latex_error,
    build_rows,
    error_decimals,
    format_limit,
)

FORMATS = ("latex", "markdown")
MISSING = "--"
UNPUBLISHED = r"$^{*}$"


def _cells(entry: dict, names: List[str], precision: Optional[int]) -> List[str]:
    """The value with its total uncertainty, then one cell for each source."""
    if entry.get("limit"):
        limit = format_limit(entry["value"], entry["limit"], entry["cl"], precision)
        return [limit] + [MISSING] * len(names)

    total = {"plus": entry["err_plus"], "minus": entry["err_minus"]}
    sources = entry.get("sources", {})
    errors = [total] + [sources[n] for n in names if n in sources]

    exponent = _common_exponent(entry["value"], total["minus"], total["plus"])
    scale = 10.0**exponent
    decimals = precision
    if decimals is None:
        decimals = error_decimals(*(v / scale for e in errors for v in e.values()))

    def error(err: Dict[str, float]) -> str:
        scaled = {k: v / scale for k, v in err.items()}
        return _latex_error(scaled, decimals or 0)

    value = entry["value"] / scale
    number = f"{value:g}" if decimals is None else f"{value:.{decimals}f}"
    times = rf" \times 10^{{{exponent}}}" if exponent else ""
    first = f"{number} {error(total)}"
    if exponent:
        first = f"({first})"

    return [f"${first}{times}$"] + [
        f"${error(sources[n])}{times}$" if n in sources else MISSING for n in names
    ]


def _escape_latex(text: str) -> str:
    """Escape characters special to LaTeX, leaving $math$ as it is."""
    parts = re.split(r"(?<!\\)(\$[^$]*\$)", text)
    parts[::2] = [re.sub(r"(?<!\\)([&%#_])", r"\\\1", p) for p in parts[::2]]
    return "".join(parts)


# A row is its cells, the heading of a group, or None for a rule
Row = Union[List[str], str, None]


def _build(data: dict, breakdown: bool) -> Tuple[List[str], List[Row], bool]:
    cfg, meta = data["plot"], data["metadata"]
    results, theory = data["results"], data["theory"]
    precision = cfg.get("precision")
    groups = cfg.get("groups") or {}

    names: List[str] = []
    if breakdown:
        names = list(dict.fromkeys(n for e in results + theory for n in e["sources"]))
    references = any(e.get("source") for e in results + theory)

    heading = meta.get("observable") or "Value"
    if meta.get("units"):
        heading = f"{heading} [{meta['units']}]"
    header = ["Result", heading] + names + (["Reference"] if references else [])

    def row(entry: dict, name: str) -> List[str]:
        cells = [name] + _cells(entry, names, precision)
        if references:
            cells.append(entry.get("source") or MISSING)
        return cells

    rows: List[Row] = []
    unpublished = False
    # build_rows runs from the bottom of the plot to the top
    for kind, item in reversed(build_rows(results, cfg.get("group_headings", False))):
        if kind == "heading":
            if rows:
                rows.append(None)
            rows.append((groups.get(item) or {}).get("label") or item)
            continue
        name = item["name"]
        if not item.get("is_published", True):
            name += UNPUBLISHED
            unpublished = True
        rows.append(row(item, name))

    if theory:
        rows.append(None)
        rows += [row(t, t["name"]) for t in theory]

    return header, rows, unpublished


def _note(data: dict) -> str:
    # A table needs its footnote even if the plot's key is turned off
    return data["plot"].get("unpublished_label") or "Not published"


def _latex(data: dict, header: List[str], rows: List[Row], note: bool) -> str:
    bold = {r["name"] for r in data["results"] if r.get("is_this_work")}

    def line(cells: List[str]) -> str:
        escaped = [_escape_latex(c.replace("\n", " ")) for c in cells]
        if cells[0].replace(UNPUBLISHED, "") in bold:
            escaped[0] = rf"\textbf{{{escaped[0]}}}"
        return " & ".join(escaped) + r" \\"

    columns = "l" + "c" * (len(header) - 1)
    out = [
        r"% Needs \usepackage{booktabs}",
        rf"\begin{{tabular}}{{{columns}}}",
        r"\toprule",
        line(header),
        r"\midrule",
    ]
    for row in rows:
        if row is None:
            out.append(r"\midrule")
        elif isinstance(row, str):
            title = _escape_latex(row)
            out.append(rf"\multicolumn{{{len(header)}}}{{l}}{{\textit{{{title}}}}} \\")
        else:
            out.append(line(row))
    out += [r"\bottomrule", r"\end{tabular}"]
    if note:
        out.append("\n" + f"{UNPUBLISHED} {_escape_latex(_note(data))}.")
    return "\n".join(out) + "\n"


def _markdown(data: dict, header: List[str], rows: List[Row], note: bool) -> str:
    bold = {r["name"] for r in data["results"] if r.get("is_this_work")}

    def line(cells: List[str]) -> str:
        escaped = [c.replace("|", r"\|").replace("\n", " ") for c in cells]
        if cells[0].replace(UNPUBLISHED, "") in bold:
            escaped[0] = f"**{escaped[0]}**"
        return "| " + " | ".join(escaped) + " |"

    out = [line(header), "|" + " --- |" * len(header)]
    for row in rows:
        # Markdown tables have no rules; group headings mark the breaks
        if isinstance(row, str):
            out.append(line([f"*{row}*"] + [""] * (len(header) - 1)))
        elif row is not None:
            out.append(line(row))
    if note:
        out.append("\n" + f"{UNPUBLISHED} {_note(data)}.")
    return "\n".join(out) + "\n"


def table_format(path: Union[str, Path]) -> str:
    """The format that goes with a file name."""
    return "markdown" if Path(path).suffix.lower() in (".md", ".markdown") else "latex"


def make_table(
    source: Union[str, Path, Dict[str, Any]],
    format: str = "latex",
    breakdown: bool = True,
    **settings: Any,
) -> str:
    """
    Return the comparison as a table.

    Args:
        source: A results file, or a dict laid out like one
        format: "latex" or "markdown"
        breakdown: Add a column for each named uncertainty source
        settings: Any setting of the "plot" block, such as group_headings
    """
    if format not in FORMATS:
        raise ValueError(f"format must be one of: {', '.join(FORMATS)}")
    data = load_results(source, **settings)
    header, rows, unpublished = _build(data, breakdown)
    write = _latex if format == "latex" else _markdown
    return write(data, header, rows, unpublished)
