import json
import sys

import pytest

from resultsCompare import cli, load_results, make_table
from resultsCompare.data.checks import find_problems


def run(monkeypatch, *args):
    monkeypatch.setattr(sys, "argv", ["resultsCompare", *args])
    cli.main()


def results(*entries, **extra):
    rows = [{"order": i, "value": 1.0, **e} for i, e in enumerate(entries)]
    return {"results": rows, **extra}


def test_latex_table(several):
    several["metadata"] = {"observable": "$R_{K}$", "units": "%"}
    several["results"][0]["name"] = "A & B_1 ($x_2$)"
    table = make_table(several, group_headings=True)

    assert r"Result & $R_{K}$ [\%] & stat & syst & Reference \\" in table
    assert r"A \& B\_1 ($x_2$) & " in table
    assert r"\multicolumn{5}{l}{\textit{LHC}} \\" in table
    assert r"\textbf{C$^{*}$}" in table
    assert "$^{*}$ Not published." in table
    assert "$1.000 ^{+0.200}_{-0.100}$" in table
    # Same order as the plot: the smallest `order` is at the top
    assert table.index("\nA ") < table.index(r"\textbf{C")


def test_table_limits_and_common_factor():
    data = results(
        {"name": "L", "value": 4e-8, "limit": "upper", "cl": 90},
        {"name": "M", "value": 3e-8, "uncertainties": {"total": 5e-9, "stat": 4e-9}},
    )
    table = make_table(data)
    assert r"$< 4 \times 10^{-8}$ (90\% CL) & -- \\" in table
    assert r"$(3.00 \pm 0.50) \times 10^{-8}$ & $\pm 0.40 \times 10^{-8}$" in table


def test_markdown_table(several):
    several["results"][0]["name"] = "A|B"
    table = make_table(several, format="markdown", breakdown=False)
    assert "stat" not in table
    assert r"| A\|B |" in table
    assert "| **C$^{*}$** |" in table
    assert "| Example theory |" in table


def test_unknown_table_format(several):
    with pytest.raises(ValueError, match="format"):
        make_table(several, format="html")


def test_table_command(monkeypatch, tmp_path, several, write_json, capsys):
    path = write_json(several)
    run(monkeypatch, "table", path)
    assert r"\begin{tabular}" in capsys.readouterr().out

    tex, md = tmp_path / "t.tex", tmp_path / "t.md"
    run(monkeypatch, "table", path, "-o", str(tex), "-o", str(md), "--units", "GeV")
    assert r"\begin{tabular}" in tex.read_text()
    assert md.read_text().startswith("| Result |")
    assert "[GeV]" in md.read_text()


def test_several_plot_outputs(monkeypatch, tmp_path, several, write_json):
    path = write_json(several)
    png, pdf = tmp_path / "a.png", tmp_path / "a.pdf"
    run(monkeypatch, "plot", path, "-o", str(png), "-o", str(pdf))
    assert png.read_bytes().startswith(b"\x89PNG")
    assert pdf.read_bytes().startswith(b"%PDF")


def test_check_finds_likely_mistakes():
    data = results(
        {"name": "A", "uncertainties": {"total": 0.5, "stat": 0.3, "syst": 0.3}},
        {"name": "A", "uncertainties": {"total": 0.1, "stat": 0.3}},
        {"name": "B", "uncertainties": {"total": 0.0}},
        theory=[
            {
                "name": "T",
                "value": 1.0,
                "uncertainties": {"total": 1.0, "pdf": 0.1, "scale": 0.1},
            }
        ],
        plot={"group_order": ["Missing"]},
    )
    found = "\n".join(find_problems(load_results(data)))
    for text in (
        "A: total uncertainty is 0.5",
        "stat uncertainty 0.3 is larger",
        "B: total uncertainty is zero",
        "T: total uncertainty is 1,",
        "A: name used 2 times",
        "no result has group 'Missing'",
    ):
        assert text in found
    assert len(found.splitlines()) == 6


def test_check_allows_rounding_and_one_partial_source():
    data = results(
        {"name": "A", "uncertainties": {"total": 0.33, "stat": 0.27, "syst": 0.19}},
        {"name": "B", "uncertainties": {"total": 0.3, "stat": 0.1}},
        {"name": "C", "limit": "upper", "cl": 95},
    )
    assert find_problems(load_results(data)) == []


def test_check_command(monkeypatch, several, write_json, capsys):
    run(monkeypatch, "check", write_json(several))
    assert "is valid: 3 results, 1 theory" in capsys.readouterr().out

    several["results"][0]["valeu"] = 1
    with pytest.raises(SystemExit):
        run(monkeypatch, "check", write_json(several))


def test_csv(tmp_path):
    path = tmp_path / "r.csv"
    path.write_text(
        "\ufeffName,Value,total_plus,total_minus,stat,CL,limit,"
        "is_this_work,color,,\n"
        "Top,1.5,0.2,0.1,0.05,,,yes,tab:red,,\n"
        ",,,,,,,,,,\n"
        "Bottom,2,,,,95,Upper,,,,\n",
        encoding="utf-8",
    )
    data = load_results(path)
    bottom, top = sorted(data["results"], key=lambda r: r["name"])
    assert (top["err_plus"], top["err_minus"]) == (0.2, 0.1)
    assert top["sources"] == {"stat": {"plus": 0.05, "minus": 0.05}}
    assert top["is_this_work"] and top["style"] == {"color": "tab:red"}
    assert (bottom["limit"], bottom["cl"]) == ("upper", 95)
    # Results are listed from the top of the plot down
    assert [r["name"] for r in data["results"]] == ["Top", "Bottom"]


@pytest.mark.parametrize(
    "text, message",
    [
        ("name,value,total\n", "at least one result"),
        ("value,total\n1,0.1\n", "'name' column"),
        ("name,value,Value\nA,1,1\n", "different"),
        ("name,value,total\nA,x,0.1\n", "result 1: column 'value'"),
        ("name,value,total\nA,1,0.1,7\n", "more cells"),
        ("name,value,total,is_this_work\nA,1,0.1,maybe\n", "is_this_work"),
    ],
)
def test_bad_csv(tmp_path, text, message):
    path = tmp_path / "r.csv"
    path.write_text(text)
    with pytest.raises(ValueError, match=message):
        load_results(path)


def test_filter_from_csv_but_not_to_it(monkeypatch, tmp_path):
    source = tmp_path / "r.csv"
    source.write_text("name,value,total,group\nA,1,0.1,g\nB,2,0.1,h\n")
    out = tmp_path / "f.json"
    run(monkeypatch, "filter", str(source), "--group", "g", "-o", str(out))
    assert json.loads(out.read_text())["results"][0]["value"] == 1.0

    with pytest.raises(SystemExit):
        run(monkeypatch, "filter", str(source), "--group", "g", "-o", "x.csv")
