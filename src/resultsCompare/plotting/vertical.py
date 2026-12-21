import math
import warnings
from typing import Any, Dict, List, Optional, Tuple, Union

import matplotlib.pyplot as plt
import mplhep as hep
import numpy as np
from matplotlib.ticker import AutoMinorLocator, MaxNLocator
from matplotlib.transforms import blended_transform_factory

LAYOUTS = ("right", "below", "outside", "outside_below")

# Collaboration name -> experiment label (None: style only, no label)
COLLABORATIONS: Dict[str, Optional[str]] = {
    "plothist": None,
    "CMS": "CMS",
    "ATLAS": "ATLAS",
    "LHCb": "LHCb",
    "ALICE": "ALICE",
    "DUNE": "DUNE",
}

FIG_WIDTH = 8.0
AXES_FRACTION = 0.775  # share of the figure width taken by the axes
PAD = 0.012  # gap between text and axes edge, in axes fraction
GAP = 0.025  # minimum gap between data and text, in axes fraction


# --------------------------------------------------
# Helpers
# --------------------------------------------------
def error_decimals(*errors: float) -> Optional[int]:
    """Decimals needed to show two significant figures of the smallest error."""
    nonzero = [e for e in errors if e > 0]
    if not nonzero:
        return None
    return max(0, 1 - math.floor(math.log10(min(nonzero))))


def _latex_error(err: Dict[str, float], decimals: int) -> str:
    plus = f"{err['plus']:.{decimals}f}"
    minus = f"{err['minus']:.{decimals}f}"
    if plus == minus:
        return rf"\pm {plus}"
    return rf"^{{+{plus}}}_{{-{minus}}}"


def format_value(
    val: float,
    err_minus: float,
    err_plus: float,
    precision: Optional[int] = None,
    stat: Optional[Dict[str, float]] = None,
    syst: Optional[Dict[str, float]] = None,
) -> str:
    """
    Format a result as mathtext. If both stat and syst are given, they are shown
    in place of the total uncertainty.
    """
    parts = [stat, syst] if stat and syst else [{"plus": err_plus, "minus": err_minus}]

    decimals = precision
    if decimals is None:
        decimals = error_decimals(*(e[side] for e in parts for side in e))

    value = f"{val:g}" if decimals is None else f"{val:.{decimals}f}"
    if decimals is None:
        decimals = 0

    if len(parts) == 2:
        stat_text, syst_text = (_latex_error(e, decimals) for e in parts)
        return (
            rf"${value} {stat_text}\,\mathrm{{(stat)}} "
            rf"{syst_text}\,\mathrm{{(syst)}}$"
        )
    return rf"${value} {_latex_error(parts[0], decimals)}$"


def _energy_label(com: Union[float, str, None], lumi: Optional[float]) -> str:
    """
    Right-hand experiment label. Built here because some mplhep versions print
    "13 TeV" when no energy is given.
    """
    parts = []
    if lumi is not None:
        parts.append(rf"{lumi:g} $\mathrm{{fb^{{-1}}}}$")
    if com is not None:
        # A bare number is in TeV; "500 GeV" and the like are used as written
        unit = "" if any(c.isalpha() for c in str(com)) else " TeV"
        parts.append(f"({com}{unit})")
    return " ".join(parts)


def compute_separators(results: List[dict]) -> Tuple[List[float], List[float]]:
    group_seps = []
    subgroup_seps = []

    for i in range(1, len(results)):
        prev, this = results[i - 1], results[i]
        if this["group"] != prev["group"]:
            group_seps.append(i - 0.5)
        elif this["subgroup"] != prev["subgroup"]:
            subgroup_seps.append(i - 0.5)

    return group_seps, subgroup_seps


def _row_texts(ax, y: float, r: dict, layout: str, cfg: dict) -> list:
    """
    Draw the text of one result. x is in axes fraction, y in data units.
    Returns a list of (text, side) with side "left" or "right".
    """
    trans = blended_transform_factory(ax.transAxes, ax.transData)
    value = format_value(
        r["value"],
        r["err_minus"],
        r["err_plus"],
        precision=cfg.get("precision"),
        stat=r.get("stat") if cfg.get("show_breakdown") else None,
        syst=r.get("syst") if cfg.get("show_breakdown") else None,
    )
    source = r.get("source") if cfg.get("show_source") else None

    def put(x, dy, text, side, ha, **kwargs):
        kwargs.setdefault("fontsize", 13)
        kwargs.setdefault("va", "center")
        artist = ax.text(x, y + dy, text, transform=trans, ha=ha, **kwargs)
        return artist, side

    name = {"fontweight": "bold"}
    small = {"fontsize": 9, "color": "dimgray"}
    texts = []

    if layout in ("right", "outside"):
        left_x, right_x = (PAD, 1 - PAD) if layout == "right" else (-PAD, 1 + PAD)
        left_ha, right_ha = (
            ("left", "right") if layout == "right" else ("right", "left")
        )
        name_dy = 0.13 if source else 0.0
        texts.append(put(left_x, name_dy, r["name"], "left", left_ha, **name))
        if source:
            texts.append(put(left_x, -0.24, source, "left", left_ha, **small))
        texts.append(put(right_x, 0.0, value, "right", right_ha))
    else:
        x, ha = (PAD, "left") if layout == "below" else (-PAD, "right")
        value_x = PAD + 0.02 if layout == "below" else x
        name_dy, value_dy = (0.27, -0.04) if source else (0.17, -0.2)
        texts.append(put(x, name_dy, r["name"], "left", ha, **name))
        texts.append(put(value_x, value_dy, value, "left", ha, fontsize=12))
        if source:
            texts.append(put(value_x, -0.33, source, "left", ha, **small))

    return texts


def _draw_band(ax, t: dict) -> str:
    x0 = t["value"] - t["err_minus"]
    x1 = t["value"] + t["err_plus"]

    style = t.get("style", {})
    color = style.get("color", "gray")
    band = style.get("band", "filled")

    if band == "hatched":
        ax.axvspan(
            x0,
            x1,
            facecolor="none",
            edgecolor=color,
            hatch="////",
            linewidth=0,
            alpha=style.get("alpha", 0.8),
            zorder=1,
        )
    elif band == "dotted":
        for x in (x0, x1):
            ax.axvline(
                x, color=color, ls=":", lw=1.8, alpha=style.get("alpha", 1.0), zorder=1
            )
    else:
        ax.axvspan(x0, x1, color=color, alpha=style.get("alpha", 0.3), lw=0, zorder=1)

    return color


def _auto_limits(
    lo: float,
    hi: float,
    left: float,
    right: float,
    x_min: Optional[float],
    x_max: Optional[float],
) -> Tuple[float, float]:
    """
    Choose the missing limits so that the data in [lo, hi] stays clear of the
    text occupying the fractions `left` and `right` of the axes.
    """
    if x_min is not None and x_max is not None:
        return x_min, x_max

    if hi <= lo:
        half = abs(lo) * 0.1 or 1.0
        lo, hi = lo - half, hi + half

    if x_min is not None:
        span = max(hi - x_min, hi - lo) / (1 - right)
        return x_min, x_min + span
    if x_max is not None:
        span = max(x_max - lo, hi - lo) / (1 - left)
        return x_max - span, x_max

    span = (hi - lo) / (1 - left - right)
    return lo - left * span, hi + right * span


def _raise_clear_of(fig, ax, label, obstacles: list) -> None:
    """Move a label up until it no longer overlaps any of the obstacles."""
    renderer = fig.canvas.get_renderer()  # type: ignore[attr-defined]
    for _ in range(20):
        box = label.get_window_extent(renderer)
        hits = [o for o in obstacles if box.overlaps(o.get_window_extent(renderer))]
        if not hits:
            return
        top = max(o.get_window_extent(renderer).y1 for o in hits)
        x, y = label.get_position()
        pixel_y = label.get_transform().transform((x, y))[1] + (top - box.y0) + 2
        label.set_position((x, ax.transData.inverted().transform((0, pixel_y))[1]))


# --------------------------------------------------
# Main plotting function
# --------------------------------------------------
def plot_vertical_comparison(
    data: dict,
    output: str,
    collaboration: Optional[str] = None,
    layout: Optional[str] = None,
    x_min: Optional[float] = None,
    x_max: Optional[float] = None,
    simulation: Optional[bool] = None,
    label: Optional[str] = None,
    com: Optional[str] = None,
    lumi: Optional[float] = None,
) -> None:
    """
    Plot the results in `data` (as returned by load_results_json) to `output`.

    Arguments left as None fall back to the "plot" block of the data.
    """
    cfg: Dict[str, Any] = dict(data.get("plot", {}))
    overrides = {
        "layout": layout,
        "x_min": x_min,
        "x_max": x_max,
        "simulation": simulation,
        "label": label,
        "com": com,
        "lumi": lumi,
    }
    cfg.update({k: v for k, v in overrides.items() if v is not None})

    layout = cfg.get("layout", "right")
    if layout not in LAYOUTS:
        raise ValueError(f"layout must be one of: {', '.join(LAYOUTS)}")
    if collaboration is not None and collaboration not in COLLABORATIONS:
        raise ValueError(f"collaboration must be one of: {', '.join(COLLABORATIONS)}")
    x_min, x_max = cfg.get("x_min"), cfg.get("x_max")
    if x_min is not None and x_max is not None and x_min >= x_max:
        raise ValueError("x_min must be smaller than x_max")

    # rc_context stops the collaboration style leaking into later plots
    with plt.rc_context():
        if collaboration:
            hep.style.use(collaboration)
        fig = _draw(data, cfg, layout, collaboration)
        try:
            fig.savefig(output, bbox_inches="tight")
        finally:
            plt.close(fig)

    print(f"Vertical comparison plot saved to: {output}")


def _draw(data: dict, cfg: dict, layout: str, collaboration: Optional[str]):
    meta = data.get("metadata", {})
    theory = data.get("theory", [])
    results = list(reversed(data["results"]))  # first result at the top
    n = len(results)

    inside_labels = any(
        t.get("style", {}).get("label_position") == "inside" for t in theory
    )
    # Stacked text reaches close to the frame, so leave room for the tick marks
    margin = 0.2 if layout in ("below", "outside_below") else 0.0
    y_bottom = -0.5 - margin
    y_top = n - 0.5 + margin + (0.7 if inside_labels else 0.0)

    two_line = cfg.get("show_source") or layout in ("below", "outside_below")
    row_height = 0.65 if two_line else 0.5
    height = row_height * (y_top - y_bottom) + 1.4

    fig, ax = plt.subplots(figsize=(FIG_WIDTH, height))
    fig.subplots_adjust(
        left=0.125,
        right=0.125 + AXES_FRACTION,
        bottom=0.9 / height,
        top=1 - 0.5 / height,
    )
    ax.set_ylim(y_bottom, y_top)
    ax.set_yticks([])
    ax.tick_params(axis="y", which="both", left=False, right=False)
    ax.tick_params(axis="x", which="both", labelsize=11)

    # --------------------------------------------------
    # Result text (placed first: its size sets the limits)
    # --------------------------------------------------
    texts = []
    for y, r in enumerate(results):
        texts += _row_texts(ax, y, r, layout, cfg)

    # Fraction of the axes covered by text on each side
    left: float = GAP
    right: float = GAP
    if layout in ("right", "below"):
        renderer = fig.canvas.get_renderer()  # type: ignore[attr-defined]
        axes_px = ax.get_window_extent(renderer).width

        def widest(side):
            widths = [
                t.get_window_extent(renderer).width for t, s in texts if s == side
            ]
            return max(widths, default=0.0)

        left_px, right_px = widest("left"), widest("right")
        # Widen the figure if the text would leave too little room for the data
        needed_px = (left_px + right_px) / 0.6
        if needed_px > axes_px:
            fig.set_size_inches(FIG_WIDTH * needed_px / axes_px, height)
            axes_px = needed_px
        left += PAD + left_px / axes_px
        if right_px:
            right += PAD + right_px / axes_px

    # --------------------------------------------------
    # Axis limits
    # --------------------------------------------------
    items = results + theory
    lo = min(i["value"] - i["err_minus"] for i in items)
    hi = max(i["value"] + i["err_plus"] for i in items)
    user_min, user_max = cfg.get("x_min"), cfg.get("x_max")
    x_min, x_max = _auto_limits(lo, hi, left, right, user_min, user_max)

    outside = [r["name"] for r in results if not x_min <= r["value"] <= x_max]
    if outside:
        warnings.warn(f"outside the x-axis range: {', '.join(outside)}", stacklevel=3)

    ax.set_xlim(x_min, x_max)
    if user_min is not None and user_max is not None:
        ax.set_xticks(np.linspace(x_min, x_max, 3))
    else:
        ax.xaxis.set_major_locator(MaxNLocator(nbins=4))
    ax.xaxis.set_minor_locator(AutoMinorLocator())

    xlabel = meta.get("observable", "")
    if meta.get("units"):
        xlabel = f"{xlabel} [{meta['units']}]".strip()
    ax.set_xlabel(xlabel, fontsize=14)

    # --------------------------------------------------
    # Results
    # --------------------------------------------------
    highlight = cfg.get("highlight_color", "gold")

    for y, r in enumerate(results):
        style = r.get("style", {})
        color = style.get("color", "black")
        marker = style.get("marker", "o")
        fillstyle = "full" if r.get("is_published", True) else "none"

        if r.get("is_this_work") and highlight:
            ax.axhspan(y - 0.5, y + 0.5, color=highlight, alpha=0.2, lw=0, zorder=0)

        ax.errorbar(
            r["value"],
            y,
            xerr=[[r["err_minus"]], [r["err_plus"]]],
            fmt=marker,
            color=color,
            markersize=7,
            linewidth=3,
            fillstyle=fillstyle,
            zorder=3,
        )

        # Ticks on the bar marking the statistical part
        stat = r.get("stat")
        if cfg.get("show_breakdown") and stat:
            ax.errorbar(
                r["value"],
                y,
                xerr=[[stat["minus"]], [stat["plus"]]],
                fmt="none",
                ecolor=color,
                elinewidth=0,
                capsize=6,
                capthick=1.5,
                zorder=3,
            )

    # --------------------------------------------------
    # Group / subgroup separators
    # --------------------------------------------------
    group_seps, subgroup_seps = compute_separators(results)

    for sep in group_seps:
        ax.axhline(y=sep, color="gray", lw=1.2, ls="--", alpha=0.6)

    if cfg.get("subgroup_separators"):
        for sep in subgroup_seps:
            ax.axhline(y=sep, color="gray", lw=0.8, ls=":", alpha=0.6)

    # --------------------------------------------------
    # Experiment label
    # --------------------------------------------------
    obstacles = []
    experiment = COLLABORATIONS.get(collaboration) if collaboration else None
    if experiment:
        artists = hep.label.exp_label(
            exp=experiment,
            text=cfg.get("label", ""),
            data=not cfg.get("simulation", False),
            rlabel=_energy_label(cfg.get("com"), cfg.get("lumi")),
            loc=0,
            ax=ax,
            fontsize=16,
        )
        obstacles = [a for a in artists if a is not None and a.get_text()]

    # --------------------------------------------------
    # Theory bands
    # --------------------------------------------------
    trans = blended_transform_factory(ax.transData, ax.transData)
    for t in theory:
        color = _draw_band(ax, t)
        inside = t.get("style", {}).get("label_position") == "inside"
        text = ax.text(
            t["value"],
            n - 0.35 if inside else y_top + 0.08,
            t["name"],
            transform=trans,
            ha="center",
            va="bottom",
            fontsize=13,
            color=color,
        )
        _raise_clear_of(fig, ax, text, obstacles)
        obstacles.append(text)

    return fig
