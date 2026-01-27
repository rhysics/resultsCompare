import json
from typing import Optional

from resultsComp.io.json_loader import load_results_json


def filter_results_json(
    input_file: str,
    output_file: str,
    group: Optional[str] = None,
    subgroup: Optional[str] = None,
) -> None:
    """
    Filter a results JSON by group and/or subgroup and write a new JSON file.

    Args:
        input_file: Input JSON filename
        output_file: Output JSON filename
        group: Group name to keep
        subgroup: Subgroup name to keep
    """
    if group is None and subgroup is None:
        raise ValueError("At least one of 'group' or 'subgroup' must be specified.")

    data = load_results_json(input_file)

    filtered_results = []
    for r in data["results"]:
        if group is not None and r["group"] != group:
            continue
        if subgroup is not None and r["subgroup"] != subgroup:
            continue
        filtered_results.append(r)

    if not filtered_results:
        raise ValueError(
            f"No results matched group={group!r}, subgroup={subgroup!r}"
        )

    output_data = {
        "metadata": data.get("metadata", {}),
        "plot": data.get("plot", {}),
        "theory": data.get("theory", []),
        "results": filtered_results,
    }

    with open(output_file, "w") as f:
        json.dump(output_data, f, indent=2)

    print(
        f"Wrote {len(filtered_results)} results to '{output_file}' "
        f"(group={group}, subgroup={subgroup})"
    )
