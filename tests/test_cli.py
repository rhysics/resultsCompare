import json
import sys

import pytest

from resultsCompare import cli
from resultsCompare.plotting.vertical import COLLABORATIONS, LAYOUTS


def run(monkeypatch, *args):
    monkeypatch.setattr(sys, "argv", ["resultsCompare", *args])
    cli.main()


def test_new_filter_plot(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    run(monkeypatch, "new_results", "--json_file", "r.json")
    run(monkeypatch, "plot", "r.json", "-o", "r.png")
    run(monkeypatch, "filter", "r.json", "--group", "Example group", "-o", "f.json")
    run(monkeypatch, "plot", "f.json", "-o", "f.png")
    run(monkeypatch, "filter", "f.json", "--group", "Example group", "-o", "g.json")

    assert (tmp_path / "f.png").stat().st_size > 0
    original = json.loads((tmp_path / "r.json").read_text())
    assert json.loads((tmp_path / "g.json").read_text()) == original


def test_experiment_and_pull_options(monkeypatch, tmp_path, several, write_json):
    path = write_json(several)
    for i, pull in enumerate([["--pull"], ["--pull", "A"], ["--pull", "1.2"]]):
        out = tmp_path / f"{i}.png"
        run(monkeypatch, "plot", path, "--experiment", "FCC", *pull, "-o", str(out))
        assert out.stat().st_size > 0


@pytest.mark.parametrize("collab", list(COLLABORATIONS))
@pytest.mark.parametrize("layout", LAYOUTS)
def test_every_collaboration_and_layout(
    monkeypatch, tmp_path, several, write_json, collab, layout
):
    out = tmp_path / "plot.png"
    run(
        monkeypatch,
        "plot",
        write_json(several),
        "--collab",
        collab,
        "--layout",
        layout,
        "-o",
        str(out),
    )
    assert out.stat().st_size > 0


@pytest.mark.parametrize(
    "args",
    [
        ["plot", "missing.json"],
        ["new_results", "--json_file", "exists.json"],
        ["filter", "exists.json", "-o", "out.json"],
        ["plot", "exists.json"],
    ],
)
def test_user_errors_print_without_traceback(monkeypatch, tmp_path, capsys, args):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "exists.json").write_text("not json")

    with pytest.raises(SystemExit) as exit_info:
        run(monkeypatch, *args)

    assert exit_info.value.code == 1
    assert capsys.readouterr().err.startswith("Error: ")
