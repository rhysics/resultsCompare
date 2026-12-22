from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from resultsCompare.data.schema import (
    AsymmetricError,
    Metadata,
    PlotConfig,
    ResultEntry,
    ResultsFile,
)
from resultsCompare.io.files import read_data


def _normalize_error(err) -> Optional[Dict[str, float]]:
    """
    Convert symmetric or asymmetric error into a standard dict.
    """
    if err is None:
        return None
    if isinstance(err, AsymmetricError):
        return {"plus": err.plus, "minus": err.minus}
    return {"plus": err, "minus": err}


def read_results_file(path: str) -> Tuple[Dict[str, Any], ResultsFile]:
    """
    Read and validate a results file: JSON, YAML or CSV.

    Returns both the file contents as written and the validated model.
    """
    file = Path(path)

    if not file.exists():
        raise FileNotFoundError(f"Results file not found: {file}")

    raw = read_data(file)

    return raw, _validate(raw)


def _validate(raw: Any) -> ResultsFile:
    try:
        return ResultsFile.model_validate(raw)
    except ValueError as e:
        raise ValueError(f"Invalid results format:\n{e}") from e


def _sort_results(results: List[ResultEntry], plot: PlotConfig) -> List[ResultEntry]:
    """
    Sort by `order`. If group_order or subgroup_order is set, keep groups together,
    listed names first and in the listed order.
    """
    by_order = sorted(results, key=lambda r: r.order)

    # Headings need each group to be contiguous
    if not (plot.group_order or plot.subgroup_order or plot.group_headings):
        return by_order

    # Unlisted names follow the listed ones, in order of first appearance
    groups = list(dict.fromkeys(plot.group_order + [r.group for r in by_order]))
    subgroups = list(
        dict.fromkeys(plot.subgroup_order + [r.subgroup for r in by_order])
    )

    def key(r: ResultEntry) -> Tuple[int, int]:
        # Subgroups are only rearranged when subgroup_order asks for it
        sub = subgroups.index(r.subgroup) if plot.subgroup_order else 0
        return groups.index(r.group), sub

    return sorted(by_order, key=key)


def load_results_json(path: str) -> Dict[str, Any]:
    """
    Load, validate, and normalize a results JSON file.

    Returns a dict ready for plotting.
    """
    return load_results(path)


def load_results(
    source: Union[str, Path, Dict[str, Any]], **settings: Any
) -> Dict[str, Any]:
    """
    Load results from a file, or from a dict laid out like the file.

    Keyword arguments override settings of the "plot" block and are validated
    like them; those given as None are ignored.
    """
    if isinstance(source, dict):
        raw, data = source, None
    else:
        raw, data = read_results_file(str(source))

    settings = {k: v for k, v in settings.items() if v is not None}
    if settings or data is None:
        if isinstance(raw, dict) and settings:
            raw = {**raw, "plot": {**(raw.get("plot") or {}), **settings}}
        data = _validate(raw)

    plot = data.plot or PlotConfig()

    # -----------------------------
    # Normalize results
    # -----------------------------
    norm_results = []
    for r in _sort_results(data.results, plot):
        sources: Dict[str, Dict[str, float]] = {}
        total: Optional[Dict[str, float]] = {"plus": 0.0, "minus": 0.0}  # limits
        if r.uncertainties is not None:
            total = _normalize_error(r.uncertainties.total)
            for name, part in r.uncertainties.sources.items():
                normalized = _normalize_error(part)
                assert normalized is not None  # nulls are left out of sources
                sources[name] = normalized
        assert total is not None  # required by the schema

        # The entry's own style wins over its group's
        group = plot.groups.get(r.group) if r.group is not None else None
        style = group.model_dump(exclude={"label"}, exclude_none=True) if group else {}
        if r.style:
            style.update(r.style.model_dump(exclude_none=True))

        norm_results.append(
            {
                "name": r.name,
                "value": r.value,
                "err_plus": total["plus"],
                "err_minus": total["minus"],
                "sources": sources,
                "show_breakdown": r.show_breakdown,
                "limit": r.limit,
                "cl": r.cl,
                "group": r.group,
                "subgroup": r.subgroup,
                "is_published": r.is_published,
                "is_this_work": r.is_this_work,
                "style": style,
                "source": r.source,
            }
        )

    # -----------------------------
    # Normalize theory bands
    # -----------------------------
    norm_theory = []
    for t in data.theory or []:
        err = _normalize_error(t.uncertainties.total)
        assert err is not None
        parts = t.uncertainties.sources.items()

        norm_theory.append(
            {
                "name": t.name,
                "value": t.value,
                "err_plus": err["plus"],
                "err_minus": err["minus"],
                "sources": {name: _normalize_error(part) for name, part in parts},
                "source": t.source,
                "style": t.style.model_dump(exclude_none=True) if t.style else {},
            }
        )

    return {
        "metadata": (data.metadata or Metadata()).model_dump(),
        "results": norm_results,
        "theory": norm_theory,
        "plot": plot.model_dump(),
    }
