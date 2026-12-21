import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from resultsCompare.data.schema import (
    AsymmetricError,
    Metadata,
    PlotConfig,
    ResultEntry,
    ResultsFile,
)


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
    Read and validate a results JSON file.

    Returns both the file contents as written and the validated model.
    """
    file = Path(path)

    if not file.exists():
        raise FileNotFoundError(f"Results file not found: {file}")

    with open(file, encoding="utf-8") as f:
        try:
            raw = json.load(f)
        except json.JSONDecodeError as e:
            raise ValueError(f"{file} is not valid JSON: {e}") from e

    try:
        data = ResultsFile.model_validate(raw)
    except ValueError as e:
        raise ValueError(f"Invalid results JSON format:\n{e}") from e

    return raw, data


def _sort_results(results: List[ResultEntry], plot: PlotConfig) -> List[ResultEntry]:
    """
    Sort by `order`. If group_order or subgroup_order is set, keep groups together,
    listed names first and in the listed order.
    """
    by_order = sorted(results, key=lambda r: r.order)

    if not plot.group_order and not plot.subgroup_order:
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
    _, data = read_results_file(path)
    plot = data.plot or PlotConfig()

    # -----------------------------
    # Normalize results
    # -----------------------------
    norm_results = []
    for r in _sort_results(data.results, plot):
        total = _normalize_error(r.uncertainties.total)
        assert total is not None  # required by the schema

        norm_results.append(
            {
                "name": r.name,
                "value": r.value,
                "err_plus": total["plus"],
                "err_minus": total["minus"],
                "stat": _normalize_error(r.uncertainties.stat),
                "syst": _normalize_error(r.uncertainties.syst),
                "group": r.group,
                "subgroup": r.subgroup,
                "is_published": r.is_published,
                "is_this_work": r.is_this_work,
                "style": r.style.model_dump(exclude_none=True) if r.style else {},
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

        norm_theory.append(
            {
                "name": t.name,
                "value": t.value,
                "err_plus": err["plus"],
                "err_minus": err["minus"],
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
