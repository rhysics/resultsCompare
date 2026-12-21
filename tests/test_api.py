import matplotlib.pyplot as plt
import pytest

from resultsCompare import load_results, plot_comparison
from resultsCompare.plotting.vertical import compute_pull


@pytest.fixture(autouse=True)
def close_figures():
    yield
    plt.close("all")


def texts(ax):
    return [t.get_text() for t in ax.texts]


def test_dict_and_keyword_settings(several):
    before = dict(several["plot"])
    result = plot_comparison(several, layout="outside", experiment="Belle II")

    assert "Belle II" in " ".join(texts(result.ax))
    assert result.pull_ax is None
    assert several["plot"] == before  # the caller's dict is not changed


def test_path_source(several, write_json):
    assert len(load_results(write_json(several))["results"]) == 3


def test_keyword_settings_are_validated(several):
    with pytest.raises(ValueError, match="Invalid results JSON"):
        plot_comparison(several, layuot="below")


def test_draws_on_the_given_axes(several):
    fig, (first, second) = plt.subplots(1, 2, figsize=(14, 4))
    result = plot_comparison(several, ax=second)

    assert result.figure is fig and result.ax is second
    assert not first.texts and "A" in texts(second)
    assert tuple(fig.get_size_inches()) == (14, 4)


def test_small_axes_warns(several):
    _, ax = plt.subplots(figsize=(2, 1))
    with pytest.warns(UserWarning, match="too"):
        plot_comparison(several, ax=ax)


def test_own_axes_need_a_pull_axes(several):
    _, (ax, pull_ax) = plt.subplots(1, 2, figsize=(12, 4))
    with pytest.raises(ValueError, match="pull_ax"):
        plot_comparison(several, ax=ax, pull=True, pull_reference=1.0)
    assert not ax.texts

    result = plot_comparison(
        several, ax=ax, pull_ax=pull_ax, pull=True, pull_reference=1.0
    )
    assert result.pull_ax is pull_ax and pull_ax.lines


@pytest.mark.parametrize("layout", ["right", "below", "outside", "outside_below"])
def test_pull_panel_is_clear_of_the_values(several, layout):
    result = plot_comparison(
        several, layout=layout, pull=True, pull_reference=1.0, show_breakdown=True
    )
    edge = result.pull_ax.get_window_extent().x0

    assert edge > result.ax.get_window_extent().x1
    assert all(t.get_window_extent().x1 < edge for t in result.ax.texts)


@pytest.mark.parametrize("reference", ["Example theory", "A", 1.0, "1.0", None])
def test_pull_references(several, reference):
    assert plot_comparison(several, pull=True, pull_reference=reference).pull_ax


@pytest.mark.parametrize("reference", ["nobody", None])
def test_unusable_reference(several, reference):
    several["theory"] = []
    with pytest.raises(ValueError):
        plot_comparison(several, pull=True, pull_reference=reference)


def test_compute_pull():
    result = {"value": 2.0, "err_plus": 0.5, "err_minus": 0.25}
    reference = {"value": 1.0, "err_plus": 0.0, "err_minus": 9.0}

    # Above the reference, so the lower error of the result is the relevant one
    assert compute_pull(result, reference, False) == 4.0
    assert compute_pull(result, {**reference, "value": 3.0}, False) == -2.0
    assert compute_pull(result, {**reference, "err_plus": 0.25}, True) == (
        pytest.approx(2.828, abs=1e-3)
    )
    assert compute_pull({**result, "limit": "upper"}, reference, False) is None
