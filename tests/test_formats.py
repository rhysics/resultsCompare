import pytest
import yaml

from resultsCompare import load_results
from resultsCompare.io.json_filter import filter_results_json
from resultsCompare.io.json_writer import write_empty_results_file


@pytest.mark.parametrize("suffix", ["yaml", "yml"])
def test_yaml_template_matches_json(tmp_path, template, suffix):
    path = tmp_path / f"r.{suffix}"
    write_empty_results_file(str(path))

    assert yaml.safe_load(path.read_text()) == template
    assert load_results(path)["results"]


def test_yaml_scientific_notation_without_a_dot(tmp_path):
    # PyYAML reads 2e-8 as a string; it has to arrive as a number all the same
    path = tmp_path / "r.yaml"
    path.write_text(
        "results:\n"
        "  - {name: A, order: 1, value: 2e-8, limit: upper, cl: 95}\n"
        "  - {name: B, order: 2, value: 3e-8, uncertainties: {total: 1e-9}}\n"
    )
    first, second = load_results(path)["results"]

    assert first["value"] == 2e-8 and second["err_plus"] == 1e-9


@pytest.mark.parametrize("out", ["out.yaml", "out.json"])
def test_filter_between_formats(several, tmp_path, out):
    source = tmp_path / "in.yaml"
    source.write_text(yaml.safe_dump(several))
    filter_results_json(str(source), str(tmp_path / out), group="LEP")

    assert [r["name"] for r in load_results(tmp_path / out)["results"]] == ["A"]


@pytest.mark.parametrize("content", ["results: [", ""])
def test_bad_yaml(tmp_path, content):
    path = tmp_path / "bad.yaml"
    path.write_text(content)
    with pytest.raises(ValueError):
        load_results(path)
