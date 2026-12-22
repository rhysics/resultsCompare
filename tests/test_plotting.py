import matplotlib.pyplot as plt
import pytest
from matplotlib.text import Annotation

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
    assert vertical.format_value(*args) == (expected, [])


def sym(x):
    return {"plus": x, "minus": x}


def test_sources_are_listed_under_the_total():
    sources = {"stat": sym(0.2), "syst": sym(0.3), "lumi": sym(0.1), "th": sym(0.1)}
    value, lines = vertical.format_value(1.0, 0.4, 0.4, sources=sources)
    assert value == r"$1.00 \pm 0.40$"
    assert lines == [
        r"$\pm 0.20$ (stat) $\pm 0.30$ (syst) $\pm 0.10$ (lumi)",
        r"$\pm 0.10$ (th)",
    ]


def test_a_single_source_is_not_listed():
    _, lines = vertical.format_value(1.0, 0.4, 0.4, sources={"stat": sym(0.2)})
    assert lines == []


def test_small_numbers_share_an_exponent():
    value, _ = vertical.format_value(2.31e-8, 4e-10, 4e-10)
    assert value == r"($2.310 \pm 0.040$) $\times 10^{-8}$"


def test_format_limit():
    assert vertical.format_limit(2e-8, "upper", 95) == (
        r"$< 2 \times 10^{-8}$ (95% CL)"
    )
    assert vertical.format_limit(4.5, "lower", 90) == r"$> 4.5$ (90% CL)"


def test_breakdown_can_be_set_per_result(several, draw):
    several["results"][0]["show_breakdown"] = True
    assert all_text(draw()).count("(stat)") == 1
    several["results"][0]["show_breakdown"] = False
    assert all_text(draw(show_breakdown=True)).count("(stat)") == 2


@pytest.mark.parametrize("layout", ["right", "below", "outside", "outside_below"])
def test_limits_point_to_allowed_values(several, draw, layout):
    for entry, kind in zip(several["results"], ["upper", "lower"]):
        del entry["uncertainties"]
        entry.update(limit=kind, cl=95)

    fig = draw(layout=layout)
    ax = fig.axes[0]
    arrows = [a for a in ax.texts if isinstance(a, Annotation)]

    # Drawn bottom to top: the lower limit (B), then the upper limit (A)
    assert arrows[0].xy[0] > arrows[0].xyann[0]
    assert arrows[1].xy[0] < arrows[1].xyann[0]
    x_min, x_max = ax.get_xlim()
    assert all(x_min < a.xy[0] < x_max for a in arrows)


def test_only_limits(several, draw):
    several["theory"] = []
    for entry in several["results"]:
        del entry["uncertainties"]
        entry.update(limit="upper", cl=90, value=2e-8)
    assert "90% CL" in all_text(draw())


def test_group_headings(draw):
    fig = draw(
        group_headings=True,
        groups={"LHC": {"label": "Hadron colliders", "color": "red"}},
    )
    heights = {t.get_text(): t.get_position()[1] for t in fig.axes[0].texts}

    # Each heading sits above its own results and below the previous group
    assert heights["LEP"] > heights["A"] > heights["Hadron colliders"]
    assert heights["Hadron colliders"] > heights["B"] > heights["C"]


def test_one_separator_per_group_boundary():
    results = [{"group": g, "subgroup": None} for g in ["a", "b", "b"]]
    for headings in (False, True):
        rows = vertical.build_rows(results, headings)
        assert len(vertical.compute_separators(rows)[0]) == 1


def add_theories(data, count, **style):
    base = data["theory"][0]
    data["theory"] = [
        {**base, "name": f"T{i}", "value": 1.0 + 0.001 * i, "style": dict(style)}
        for i in range(count)
    ]


def test_several_theories_get_different_colors(several, draw):
    add_theories(several, 3)
    colors = {t.get_color() for t in draw().axes[0].texts if t.get_text()[0] == "T"}
    assert len(colors) == 3


@pytest.mark.parametrize("position", ["top", "inside"])
def test_crowded_theory_labels_do_not_overlap(several, draw, position):
    add_theories(several, 4, label_position=position)
    ax = draw().axes[0]
    boxes = [t.get_window_extent() for t in ax.texts if t.get_text()[0] == "T"]

    assert not any(a.overlaps(b) for i, a in enumerate(boxes) for b in boxes[:i])
    if position == "inside":
        assert all(box.y1 <= ax.get_window_extent().y1 for box in boxes)


def test_theory_legend_replaces_labels(several, draw):
    add_theories(several, 3)
    ax = draw(theory_legend=True, unpublished_label="").axes[0]
    labels = [t.get_text() for t in ax.get_legend().get_texts()]

    assert [label.split(":")[0] for label in labels] == ["T0", "T1", "T2"]
    assert not any(t.get_text().startswith("T") for t in ax.texts)
    ax.figure.canvas.draw()
    gap = ax.xaxis.label.get_window_extent().y0 - ax.get_legend().get_window_extent().y1
    assert 0 <= gap < 20
