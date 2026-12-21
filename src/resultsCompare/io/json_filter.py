import json
from typing import Optional

from resultsCompare.io.json_loader import read_results_file


def filter_results_json(
    input_file: str,
    output_file: str,
    group: Optional[str] = None,
    subgroup: Optional[str] = None,
) -> None:
    """
    Filter a results JSON by group and/or subgroup and write a new JSON file.

    Everything other than the dropped results is written back unchanged.

    Args:
        input_file: Input JSON filename
        output_file: Output JSON filename
        group: Group name to keep
        subgroup: Subgroup name to keep
    """
    if group is None and subgroup is None:
        raise ValueError("At least one of 'group' or 'subgroup' must be specified.")

    data, _ = read_results_file(input_file)

    filtered = [
        r
        for r in data["results"]
        if (group is None or r.get("group") == group)
        and (subgroup is None or r.get("subgroup") == subgroup)
    ]

    if not filtered:
        raise ValueError(f"No results matched group={group!r}, subgroup={subgroup!r}")

    with open(output_file, "w", encoding="utf-8") as f:
        json.dump({**data, "results": filtered}, f, indent=2, ensure_ascii=False)

    print(
        f"Wrote {len(filtered)} results to '{output_file}' "
        f"(group={group}, subgroup={subgroup})"
    )
