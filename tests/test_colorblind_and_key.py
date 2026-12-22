import sys

import pytest
from matplotlib.colors import to_hex

from resultsCompare import cli, plot_comparison
from resultsCompare.plotting.colorblind import BANDS, colorblind_safe


def legend_texts(ax):
    legend = ax.get_legend()
    return [] if legend is None else [t.get_text() for t in legend.get_texts()]


def test_key_for_unpublished_results(several):
    assert legend_texts(plot_comparison(several).ax) == ["Not published"]
    result = plot_comparison(several, unpublished_label="Internal")
    assert legend_texts(result.ax) == ["Internal"]
    assert plot_comparison(several, unpublished_label="").ax.get_legend() is None


def test_no_key_when_all_published(several):
    for r in several["results"]:
        r["is_published"] = True
    assert plot_comparison(several).ax.get_legend() is None


def test_key_shares_the_theory_legend(several):
    texts = legend_texts(plot_comparison(several, theory_legend=True).ax)
    assert len(texts) == 2
    assert texts[0].startswith("Example theory") and texts[1] == "Not published"


@pytest.mark.parametrize("limit", ["upper", "lower"])
def test_key_for_unpublished_limit(limit):
    data = {
        "results": [
            {
                "name": "L",
                "order": 1,
                "value": 1.0,
                "limit": limit,
                "cl": 95,
                "is_published": False,
            }
        ]
    }
    legend = plot_comparison(data).ax.get_legend()
    # The attribute was renamed in matplotlib 3.7
    handles = getattr(legend, "legend_handles", None) or legend.legendHandles
    assert handles[0].get_marker() == ("<" if limit == "upper" else ">")


def test_colorblind_replaces_named_colors_only():
    data = {
        "results": [{"style": {"color": "tab:red"}}, {"style": {"color": "#ff0000"}}],
        "theory": [{"style": {}}, {"style": {"color": "Green", "band": "filled"}}],
    }
    cfg = {"groups": {"g": {"color": "blue", "label": None}}}
    new, settings = colorblind_safe(data, cfg)

    assert [r["style"]["color"] for r in new["results"]] == ["#D55E00", "#ff0000"]
    assert new["theory"][0]["style"] == {"color": "#0072B2", "band": BANDS[0]}
    assert new["theory"][1]["style"] == {"color": "#009E73", "band": "filled"}
    assert settings["groups"]["g"]["color"] == "#0072B2"
    # The originals are left alone
    assert data["results"][0]["style"]["color"] == "tab:red"
    assert cfg["groups"]["g"]["color"] == "blue"


def test_single_theory_without_color_stays_gray():
    data = {"results": [], "theory": [{"style": {}}]}
    new, _ = colorblind_safe(data, {})
    assert new["theory"][0]["style"] == {}


def test_colorblind_plot(several):
    several["results"][0]["style"] = {"color": "red"}
    ax = plot_comparison(several, colorblind=True).ax
    assert "#d55e00" in {to_hex(line.get_color()) for line in ax.lines}


def test_colorblind_and_version_options(
    monkeypatch, tmp_path, several, write_json, capsys
):
    out = tmp_path / "c.png"
    argv = ["resultsCompare", "plot", write_json(several), "--colorblind"]
    monkeypatch.setattr(sys, "argv", [*argv, "-o", str(out)])
    cli.main()
    assert out.stat().st_size > 0

    monkeypatch.setattr(sys, "argv", ["resultsCompare", "--version"])
    with pytest.raises(SystemExit) as exit_info:
        cli.main()
    assert exit_info.value.code == 0
    assert "resultsCompare " in capsys.readouterr().out
