import copy
import json

import matplotlib
import pytest

matplotlib.use("Agg")

from resultsCompare.io.json_writer import write_empty_results_file  # noqa: E402


@pytest.fixture
def template(tmp_path):
    """The contents of a freshly generated template file."""
    path = tmp_path / "template.json"
    write_empty_results_file(str(path))
    return json.loads(path.read_text())


@pytest.fixture
def write_json(tmp_path):
    def write(data, name="results.json"):
        path = tmp_path / name
        path.write_text(json.dumps(data))
        return str(path)

    return write


@pytest.fixture
def several(template):
    """A file with several results in two groups."""
    data = copy.deepcopy(template)
    base = data["results"][0]
    rows = [("A", "LEP", "x"), ("B", "LHC", "y"), ("C", "LHC", "x")]
    data["results"] = [
        {
            **base,
            "name": name,
            "order": i,
            "value": 1.0 + 0.1 * i,
            "uncertainties": {
                "total": {"plus": 0.2, "minus": 0.1},
                "stat": 0.05,
                "syst": 0.08,
            },
            "group": group,
            "subgroup": subgroup,
            "is_this_work": name == "C",
            "is_published": name != "C",
        }
        for i, (name, group, subgroup) in enumerate(rows)
    ]
    return data
