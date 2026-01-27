import json
from pathlib import Path
from typing import Dict, Any, List

from resultsComp.data.schema import (
    ResultsFile,
    ResultEntry,
    TheoryEntry,
    AsymmetricError,
)


def _normalize_error(err) -> Dict[str, float]:
    """
    Convert symmetric or asymmetric error into a standard dict.
    """
    if isinstance(err, AsymmetricError):
        return {
            "plus": err.plus,
            "minus": err.minus,
        }
    else:
        return {
            "plus": err,
            "minus": err,
        }


def load_results_json(path: str) -> Dict[str, Any]:
    """
    Load, validate, and normalize a results JSON file.

    Returns a dict ready for plotting.
    """
    path = Path(path)

    if not path.exists():
        raise FileNotFoundError(f"Results file not found: {path}")

    with open(path) as f:
        raw = json.load(f)

    # -----------------------------
    # Schema validation
    # -----------------------------
    try:
        data = ResultsFile.model_validate(raw)
    except Exception as e:
        raise ValueError(f"Invalid results JSON format:\n{e}")

    # -----------------------------
    # Sort results by explicit order
    # -----------------------------
    results_sorted: List[ResultEntry] = sorted(data.results, key=lambda r: r.order)

    # -----------------------------
    # Normalize results
    # -----------------------------
    norm_results = []
    for r in results_sorted:
        total_err = _normalize_error(r.uncertainties.total)

        norm_results.append(
            {
                "name": r.name,
                "value": r.value,
                "err_plus": total_err["plus"],
                "err_minus": total_err["minus"],
                "group": r.group,
                "subgroup": r.subgroup,
                "is_published": r.is_published,
                "is_this_work": r.is_this_work,
                "style": r.style.model_dump() if r.style else {},
                "source": r.source,
            }
        )

    # -----------------------------
    # Normalize theory bands
    # -----------------------------
    norm_theory = []
    if data.theory:
        for t in data.theory:
            err = _normalize_error(t.uncertainties.total)
            norm_theory.append(
                {
                    "name": t.name,
                    "value": t.value,
                    "err_plus": err["plus"],
                    "err_minus": err["minus"],
                    "source": t.source,
                    "style": t.style.model_dump() if t.style else {},
                }
            )

    return {
        "metadata": data.metadata or {},
        "results": norm_results,
        "theory": norm_theory,
        "plot": data.plot or {},
    }
