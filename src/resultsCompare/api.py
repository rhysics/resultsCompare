"""Plotting from Python: notebooks, scripts and larger figures."""

from pathlib import Path
from typing import Any, Dict, Optional, Union

import matplotlib.pyplot as plt

from resultsCompare.io.json_loader import load_results
from resultsCompare.plotting.vertical import PlotResult, render


def plot_comparison(
    source: Union[str, Path, Dict[str, Any]],
    ax: Any = None,
    pull_ax: Any = None,
    collaboration: Optional[str] = None,
    **settings: Any,
) -> PlotResult:
    """
    Draw a comparison and return (figure, ax, pull_ax). Nothing is saved.

    Args:
        source: A results JSON file, or a dict laid out like one
        ax: Axes to draw on; a new figure is made if not given
        pull_ax: Axes for the pull panel, needed with `ax` when pull is on
        collaboration: mplhep collaboration style
        settings: Any setting of the "plot" block, such as layout or pull

    Save new figures with bbox_inches="tight", as some text lies outside the axes.
    """
    data = load_results(source, **settings)
    with plt.rc_context():
        return render(data, data["plot"], collaboration, ax, pull_ax)
