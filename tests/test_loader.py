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


def test_group_style_is_overridden_by_entry_style(several, write_json):
    several["plot"]["groups"] = {"LHC": {"color": "red", "marker": "s"}}
    several["results"][0]["style"] = {}
    several["results"][1]["style"] = {}
    several["results"][2]["style"] = {"color": "blue"}

    styles = [r["style"] for r in load_results_json(write_json(several))["results"]]

    assert styles == [
        {},
        {"color": "red", "marker": "s"},
        {"color": "blue", "marker": "s"},
    ]


def test_headings_keep_groups_together(several, write_json):
    several["plot"]["group_headings"] = True
    several["results"][0]["group"] = "LHC"
    several["results"][1]["group"] = "LEP"
    assert names(load_results_json(write_json(several))) == ["A", "C", "B"]


def test_any_uncertainty_source_in_written_order(template, write_json):
    template["results"][0]["uncertainties"] = {
        "total": 1,
        "lumi": 0.1,
        "stat": {"plus": 0.3, "minus": 0.2},
        "syst": None,
    }
    result = load_results_json(write_json(template))["results"][0]
    assert list(result["sources"]) == ["lumi", "stat"]


@pytest.mark.parametrize(
    "entry",
    [
        {"limit": "upper", "cl": 95},  # still has uncertainties
        {"limit": "upper", "uncertainties": None},  # no cl
        {"cl": 95},
        {"uncertainties": None},
        {"uncertainties": {"total": 1, "lumi": -1}},
    ],
)
def test_bad_limits_and_sources_are_rejected(template, write_json, entry):
    template["results"][0].update(entry)
    with pytest.raises(ValueError, match="Invalid results JSON"):
        load_results_json(write_json(template))


def test_filter_keeps_the_rest_of_the_file(several, write_json, tmp_path):
    out = tmp_path / "out.json"
    filter_results_json(write_json(several), str(out), group="LHC", subgroup="x")

    written = json.loads(out.read_text())
    assert written == {**several, "results": [several["results"][2]]}
