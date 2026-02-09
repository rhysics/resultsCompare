import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import AutoMinorLocator

try:
    import mplhep as hep

    HAS_MPLHEP = True
except ImportError:
    HAS_MPLHEP = False


# --------------------------------------------------
# Helpers
# --------------------------------------------------
def format_value(val, err_minus, err_plus):
    if abs(err_plus - err_minus) < 1e-12:
        return f"{val:.5f} ± {err_plus:.5f}"
    return rf"${val:.5f}^{{+{err_plus:.5f}}}_{{-{err_minus:.5f}}}$"


def compute_separators(results):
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


# --------------------------------------------------
# Main plotting function
# --------------------------------------------------
def plot_vertical_comparison(
    data: dict,
    output: str,
    collaboration: str | None = None,
    layout: str | None = None,
    x_min: float | None = None,
    x_max: float | None = None,
):
    results = data["results"]
    theory = data.get("theory", [])
    meta = data.get("metadata", {})
    plot_cfg = data.get("plot", {})

    if x_min is None:
        x_min = plot_cfg["x_min"]
    if x_max is None:
        x_max = plot_cfg["x_max"]
    if layout is None:
        layout = plot_cfg.get("layout", "right")

    # --------------------------------------------------
    # mplhep style + label
    # --------------------------------------------------
    if collaboration and HAS_MPLHEP:
        coll = collaboration.upper()
        hep.style.use(coll)

    n = len(results)
    fig, ax = plt.subplots(figsize=(8, 0.5 * n + 1))

    if collaboration and HAS_MPLHEP:
        if coll == "CMS":
            hep.cms.label(ax=ax, data=False)
        elif coll == "ATLAS":
            hep.atlas.label(ax=ax, data=False)
        elif coll == "LHCb":
            hep.lhcb.label(ax=ax)
        elif coll == "ALICE":
            hep.alice.label(ax=ax)
        elif coll == "DUNE":
            hep.text(0.02, 0.96, "DUNE", transform=ax.transAxes, fontsize=14)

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
        ax.text(
            t["value"],
            n - 0.4,
            t["name"],
            ha="center",
            va="bottom",
            fontsize=13,
            color=color,
        )

    # --------------------------------------------------
    # Results
    # --------------------------------------------------
    x_range = x_max - x_min
    label_offset = 0.01 * x_range
    value_offset = 0.005 * x_range
    outside_offset = 0.02 * x_range

    ordered_results = list(reversed(results))

    for y, r in enumerate(ordered_results):
        x = r["value"]
        err_minus = r["err_minus"]
        err_plus = r["err_plus"]

        style = r.get("style", {})
        color = style.get("color", "black")
        marker = style.get("marker", "o")

        fillstyle = "full" if r.get("is_published", True) else "none"

        ax.errorbar(
            x,
            y,
            xerr=[[err_minus], [err_plus]],
            fmt=marker,
            color=color,
            markersize=7,
            linewidth=3,
            fillstyle=fillstyle,
        )

        label = r["name"]
        value_text = format_value(x, err_minus, err_plus)

        if layout == "right":
            ax.text(
                x_min + label_offset,
                y,
                label,
                ha="left",
                va="center",
                fontsize=13,
                fontweight="bold",
            )
            ax.text(
                x_max - value_offset,
                y,
                value_text,
                ha="right",
                va="center",
                fontsize=13,
            )

        elif layout == "below":
            ax.text(
                x_min + label_offset,
                y + 0.1,
                label,
                ha="left",
                va="center",
                fontsize=13,
                fontweight="bold",
            )
            ax.text(
                x_min + label_offset + 0.02 * x_range,
                y - 0.15,
                value_text,
                ha="left",
                va="top",
                fontsize=13,
            )

        elif layout == "outside":
            ax.text(
                x_min - outside_offset,
                y,
                label,
                ha="right",
                va="center",
                fontsize=14,
                fontweight="bold",
            )
            ax.text(
                x_max + outside_offset,
                y,
                value_text,
                ha="left",
                va="center",
                fontsize=14,
            )

        elif layout == "outside_below":
            ax.text(
                x_min - outside_offset,
                y + 0.1,
                label,
                ha="right",
                va="center",
                fontsize=13,
                fontweight="bold",
            )
            ax.text(
                x_min - outside_offset,
                y - 0.2,
                value_text,
                ha="right",
                va="top",
                fontsize=13,
            )

        else:
            raise ValueError(
                "layout must be one of: right, below, outside, outside_below"
            )

    # --------------------------------------------------
    # Group / subgroup separators
    # --------------------------------------------------
    group_seps, subgroup_seps = compute_separators(ordered_results)

    # for y in subgroup_seps:
    #     ax.axhline(y=y, color="gray", lw=0.8, alpha=0.4)

    for y in group_seps:
        ax.axhline(y=y, color="gray", lw=1.2, ls="--", alpha=0.6)

    fig.tight_layout()
    plt.savefig(output)
    plt.close()

    print(f"Vertical comparison plot saved to: {output}")
