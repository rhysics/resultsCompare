import json

import pytest

from resultsCompare.io.json_filter import filter_results_json
from resultsCompare.io.json_loader import load_results_json


def names(data):
    return [r["name"] for r in data["results"]]


def test_unset_style_keys_are_dropped(template, write_json):
    template["results"][0]["style"] = {"color": "red"}
    template["theory"][0]["style"] = {"color": "blue"}

    data = load_results_json(write_json(template))

    assert data["results"][0]["style"] == {"color": "red"}
    assert data["theory"][0]["style"] == {"color": "blue"}


@pytest.mark.parametrize(
    "order, expected",
    [
        ({}, ["A", "B", "C"]),
        ({"group_order": ["LHC", "LEP"]}, ["B", "C", "A"]),
        ({"group_order": ["LHC"], "subgroup_order": ["x", "y"]}, ["C", "B", "A"]),
        ({"subgroup_order": ["x", "y"]}, ["A", "C", "B"]),
    ],
)
def test_ordering(several, write_json, order, expected):
    several["plot"].update(order)
    assert names(load_results_json(write_json(several))) == expected


@pytest.mark.parametrize(
    "key, value",
    [
        ("is_publised", False),
        ("uncertainties", {"total": -1}),
        ("uncertainties", {"total": {"plus": 1, "minus": -1}}),
        ("value", float("nan")),
        ("style", {"color": "not-a-color"}),
        ("style", {"marker": "not-a-marker"}),
    ],
)
def test_bad_results_are_rejected(template, write_json, key, value):
    template["results"][0][key] = value
    with pytest.raises(ValueError, match="Invalid results JSON"):
        load_results_json(write_json(template))


@pytest.mark.parametrize(
    "plot", [{"layout": "sideways"}, {"x_min": 1, "x_max": 0}, {"xmin": 0}]
)
def test_bad_plot_config_is_rejected(template, write_json, plot):
    template["plot"] = plot
    with pytest.raises(ValueError, match="Invalid results JSON"):
        load_results_json(write_json(template))


def test_filter_keeps_the_rest_of_the_file(several, write_json, tmp_path):
    out = tmp_path / "out.json"
    filter_results_json(write_json(several), str(out), group="LHC", subgroup="x")

    written = json.loads(out.read_text())
    assert written == {**several, "results": [several["results"][2]]}
