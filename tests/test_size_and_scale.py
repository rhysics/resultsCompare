import matplotlib.pyplot as plt
import pytest
from matplotlib.text import Annotation

from resultsCompare import plot_comparison


@pytest.fixture(autouse=True)
def close_figures():
    yield
    plt.close("all")


def saved_width(figure):
    figure.canvas.draw()
    return figure.get_tightbbox().width + 0.2


@pytest.mark.parametrize("width, inches", [("single", 3.5), ("double", 7.0), (10, 10)])
@pytest.mark.parametrize("layout", ["right", "below", "outside", "outside_below"])
@pytest.mark.parametrize("pull", [False, True])
def test_saved_figure_has_the_requested_width(several, width, inches, layout, pull):
    result = plot_comparison(
        several, width=width, layout=layout, pull=pull, pull_reference=1.0
    )
    assert saved_width(result.figure) == pytest.approx(inches, rel=0.08)


def test_font_size_scales_the_text(several):
    normal = plot_comparison(several).ax
    small = plot_comparison(several, font_size=6.5).ax

    assert small.texts[0].get_fontsize() == normal.texts[0].get_fontsize() / 2
    assert small.figure.get_size_inches()[1] < normal.figure.get_size_inches()[1]


def test_row_height(several):
    low = plot_comparison(several, row_height=0.4).figure
    high = plot_comparison(several, row_height=1.0).figure
    assert high.get_size_inches()[1] > low.get_size_inches()[1]


def test_log_axis_with_limits_over_decades(several):
    several["theory"] = []
    for entry, value in zip(several["results"], [1e-9, 1e-7, 1e-5]):
        del entry["uncertainties"]
        entry.update(limit="upper", cl=95, value=value)

    ax = plot_comparison(several, log_x=True).ax
    arrows = [a for a in ax.texts if isinstance(a, Annotation)]
    x_min, x_max = ax.get_xlim()

    assert ax.get_xscale() == "log"
    assert all(x_min < a.xy[0] < a.xyann[0] < x_max for a in arrows)
    # Arrows look equally long on a log axis
    ratios = [a.xyann[0] / a.xy[0] for a in arrows]
    assert ratios == pytest.approx([ratios[0]] * 3)


def test_log_axis_allows_a_bar_reaching_zero(several):
    several["theory"] = []
    several["results"][0]["uncertainties"] = {"total": 5.0}
    assert plot_comparison(several, log_x=True).ax.get_xlim()[0] > 0


@pytest.mark.parametrize("change", [{"x_min": 0}, {"x_min": -1}])
def test_log_axis_needs_positive_limits(several, change):
    with pytest.raises(ValueError, match="above zero"):
        plot_comparison(several, log_x=True, **change)


@pytest.mark.parametrize("width", [0, -1, "triple"])
def test_bad_width(several, width):
    with pytest.raises(ValueError, match="Invalid results"):
        plot_comparison(several, width=width)
