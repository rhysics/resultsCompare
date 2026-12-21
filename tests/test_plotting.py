import matplotlib.pyplot as plt
import pytest

from resultsCompare.io.json_loader import load_results_json
from resultsCompare.plotting import vertical


@pytest.fixture
def draw(several, write_json):
    """Draw a plot and return its figure without saving it."""

    def make(collaboration=None, **plot):
        several["plot"].update(plot)
        data = load_results_json(write_json(several))
        return vertical._draw(data, data["plot"], data["plot"]["layout"], collaboration)

    yield make
    plt.close("all")


def all_text(fig):
    return " ".join(t.get_text() for t in fig.axes[0].texts)


@pytest.mark.parametrize("collab", ["CMS", "ATLAS", "LHCb", "ALICE", "DUNE"])
def test_simulation_is_opt_in(draw, collab):
    assert "Simulation" not in all_text(draw(collab))
    assert "Simulation" in all_text(draw(collab, simulation=True))


def test_no_energy_unless_given(draw):
    assert "TeV" not in all_text(draw("CMS"))
    assert "13.6 TeV" in all_text(draw("CMS", com="13.6"))
    assert "(500 GeV)" in all_text(draw("CMS", com="500 GeV"))
    assert "138" in all_text(draw("CMS", lumi=138))


@pytest.mark.parametrize("layout", ["right", "below"])
def test_automatic_limits_keep_bars_clear_of_text(draw, layout):
    fig = draw(layout=layout)
    ax = fig.axes[0]
    renderer = fig.canvas.get_renderer()

    rows = [t for t in ax.texts if t.get_text() in ("A", "B", "C")]
    left_edge = max(t.get_window_extent(renderer).x1 for t in rows)
    lowest = ax.transData.transform((1.0 - 0.1, 0))[0]

    assert lowest > left_edge


def test_warns_when_results_are_out_of_range(draw):
    with pytest.warns(UserWarning, match="outside the x-axis range"):
        draw(x_min=1.05, x_max=2.0)


def test_optional_settings(draw):
    fig = draw(
        show_breakdown=True,
        show_source=True,
        subgroup_separators=True,
    )
    assert "(stat)" in all_text(fig)
    assert "arXiv" in all_text(fig)


@pytest.mark.parametrize("band", ["filled", "hatched", "dotted"])
@pytest.mark.parametrize("position", ["top", "inside"])
def test_theory_styles(several, draw, band, position):
    several["theory"][0]["style"] = {"band": band, "label_position": position}
    draw()


def test_collaboration_style_does_not_leak(several, write_json, tmp_path):
    before = plt.rcParams["font.size"]
    data = load_results_json(write_json(several))
    vertical.plot_vertical_comparison(
        data, str(tmp_path / "a.png"), collaboration="CMS"
    )
    assert plt.rcParams["font.size"] == before


@pytest.mark.parametrize(
    "args, expected",
    [
        ((0.23153, 0.00016, 0.00016), r"$0.23153 \pm 0.00016$"),
        ((80.4, 9.0, 9.0), r"$80.4 \pm 9.0$"),
        ((125.0, 110.0, 110.0), r"$125 \pm 110$"),
        ((1.0, 0.1, 0.2), r"$1.00 ^{+0.20}_{-0.10}$"),
        ((3.0, 0.0, 0.0), r"$3 \pm 0$"),
    ],
)
def test_format_value(args, expected):
    assert vertical.format_value(*args) == expected
