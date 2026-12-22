"""Mistakes that pass validation but are probably not intended."""

import math
from collections import Counter
from typing import List

# Relative difference put down to rounding
TOLERANCE = 0.05


def _uncertainty_warnings(entry: dict) -> List[str]:
    name, sources = entry["name"], entry["sources"]
    found = []
    for side in ("plus", "minus"):
        total = entry[f"err_{side}"]
        parts = [e[side] for e in sources.values()]
        if len(parts) > 1:
            combined = math.hypot(*parts)
            if abs(combined - total) > TOLERANCE * total:
                found.append(
                    f"{name}: total uncertainty is {total:g}, but the sources add "
                    f"in quadrature to {combined:.3g}"
                )
        elif parts and parts[0] > total * (1 + TOLERANCE):
            found.append(
                f"{name}: {next(iter(sources))} uncertainty {parts[0]:g} is larger "
                f"than the total, {total:g}"
            )
    # Symmetric errors would give the same message for both sides
    return list(dict.fromkeys(found))


def find_problems(data: dict) -> List[str]:
    """Warnings about data as returned by load_results."""
    results, theory, plot = data["results"], data["theory"], data["plot"]
    found: List[str] = []

    for entry in results + theory:
        if entry.get("limit"):
            continue
        if entry["err_plus"] == 0 and entry["err_minus"] == 0 and entry in results:
            found.append(f"{entry['name']}: total uncertainty is zero")
        found += _uncertainty_warnings(entry)

    counts = Counter(e["name"] for e in results + theory)
    found += [f"{n}: name used {c} times" for n, c in counts.items() if c > 1]

    for setting, key in (
        ("group_order", "group"),
        ("groups", "group"),
        ("subgroup_order", "subgroup"),
    ):
        used = {r[key] for r in results}
        found += [
            f"{setting}: no result has {key} {name!r}"
            for name in plot.get(setting) or []
            if name not in used
        ]

    return found
