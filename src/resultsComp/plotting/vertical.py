import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import AutoMinorLocator

try:
    import mplhep as hep
    HAS_MPLHEP = True
except ImportError:
    HAS_MPLHEP = False


def compute_separators(results):
    """
    Compute y positions for group and subgroup separators.
    """
    group_seps = []
    subgroup_seps = []

    prev_group = None
    prev_subgroup = None

    for i, r in enumerate(results):
        if prev_group is not None and r["group"] != prev_group:
            group_seps.append(i - 0.5)
        elif prev_subgroup is not None and r["subgroup"] != prev_subgroup:
            subgroup_seps.append(i - 0.5)

        prev_group = r["group"]
        prev_subgroup = r["subgroup"]

    return group_seps, subgroup_seps


def plot_vertical_comparison(data: dict, output: str, collaboration: str | None = None):
    """
    Create a vertical comparison plot from normalized results dict.

    Args:
        data (dict): Output from load_results_json()
        output (str): Filename for saved plot
        collaboration (str, optional): One of
            'plothist', 'CMS', 'ATLAS', 'LHCb', 'ALICE', 'DUNE'.
            If provided, applies mplhep style and adds a collaboration label.
    """
    results = data["results"]
    theory = data.get("theory", [])
    meta = data.get("metadata", {})
    plot_cfg = data.get("plot", {})

    x_min = plot_cfg.get("x_min")
    x_max = plot_cfg.get("x_max")
    layout = plot_cfg.get("layout", "right")

    # --------------------------------------------------
    # mplhep style and label
    # --------------------------------------------------
    if collaboration and HAS_MPLHEP:
        coll_upper = collaboration.upper()
        if coll_upper in ["CMS", "ATLAS", "LHCb", "ALICE", "DUNE", "PLOTHIST"]:
            hep.style.use(coll_upper)
            # Add the collaboration label
            # label_x = 0.02 if coll_upper != "LHCb" else 0.1  # tweak position for LHCb
            hep.cms.label(ax=None, data=False, lumi=None, loc=0)
        else:
            raise ValueError(
                f"Unknown collaboration: {collaboration}. "
                "Supported: plothist, CMS, ATLAS, LHCb, ALICE, DUNE."
            )

    n = len(results)
    fig, ax = plt.subplots(figsize=(8, 0.5 * n + 1))

    # --------------------------------------------------
    # Axes setup
    # --------------------------------------------------
    ax.set_xlim(x_min, x_max)
    ax.set_xticks(np.linspace(x_min, x_max, 3))
    ax.xaxis.set_minor_locator(AutoMinorLocator())

    ax.set_ylim(-0.5, n - 0.5)
    ax.set_yticks([])
    ax.tick_params(axis="y", which="both", left=False)

    ax.set_xlabel(meta.get("observable", ""), fontsize=14)

    # --------------------------------------------------
    # Theory bands
    # --------------------------------------------------
    for t in theory:
        x0 = t["value"] - t["err_minus"]
        x1 = t["value"] + t["err_plus"]

        style = t.get("style", {})
        color = style.get("color", "gray")
        alpha = style.get("alpha", 0.3)

        ax.axvspan(x0, x1, color=color, alpha=alpha)

        label_y = n - 0.4
        label_x = t["value"]

        ax.text(
            label_x,
            label_y,
            t["name"],
            ha="center",
            va="bottom",
            fontsize=13,
            color=color,
        )

    # --------------------------------------------------
    # Results (top to bottom)
    # --------------------------------------------------
    for y, r in enumerate(reversed(results)):
        x = r["value"]
        err = [[r["err_minus"]], [r["err_plus"]]]

        style = r.get("style", {})
        color = style.get("color", "black")
        marker = style.get("marker", "o")

        fillstyle = "full" if r["is_published"] else "none"

        ax.errorbar(
            x,
            y,
            xerr=err,
            fmt=marker,
            color=color,
            markersize=7,
            linewidth=3,
            fillstyle=fillstyle,
        )

        # Labels
        if layout == "right":
            ax.text(
                x_min + 0.01 * (x_max - x_min),
                y,
                r["name"],
                ha="left",
                va="center",
                fontsize=13,
                fontweight="bold",
            )

            ax.text(
                x_max - 0.01 * (x_max - x_min),
                y,
                f"{x:.5f} ± {max(r['err_plus'], r['err_minus']):.5f}",
                ha="right",
                va="center",
                fontsize=13,
            )

    # --------------------------------------------------
    # Group & subgroup separators
    # --------------------------------------------------
    group_seps, subgroup_seps = compute_separators(list(reversed(results)))

    for y in subgroup_seps:
        ax.axhline(y=y, color="gray", lw=0.8, alpha=0.4)

    for y in group_seps:
        ax.axhline(y=y, color="gray", lw=1.2, ls="--", alpha=0.6)

    fig.tight_layout()
    plt.savefig(output)
    plt.close()
    print(f"Vertical comparison plot saved to: {output}")