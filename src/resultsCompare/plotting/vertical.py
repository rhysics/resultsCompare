import math
import os
import warnings
from typing import Any, Dict, List, NamedTuple, Optional, Sequence, Tuple, Union

import matplotlib.pyplot as plt
import mplhep as hep
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.ticker import AutoMinorLocator, MaxNLocator
from matplotlib.transforms import blended_transform_factory

from resultsCompare.plotting.colorblind import colorblind_safe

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
SOURCES_PER_LINE = 3
PULL_WIDTH = 2.0  # inches, at the default figure width
BASE_FONT = 13.0  # size of names and values; other sizes are relative to it
# Journal column widths: inches, and the font size that goes with each
COLUMNS = {"single": (3.5, 8.0), "double": (7.0, 10.0)}
TIGHT_PAD = 0.1  # inches that savefig(bbox_inches="tight") adds on each side
NARROW = 'too narrow for the text: try layout "below" or a smaller font_size'
# Colors for theory bands that set none, used when there are several
THEORY_COLORS = ("tab:green", "tab:purple", "tab:orange", "tab:cyan", "tab:pink")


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


def _common_exponent(*numbers: float) -> int:
    """Power of ten to factor out of very small or very large numbers, else 0."""
    largest = max((abs(x) for x in numbers), default=0.0)
    if largest == 0:
        return 0
    exponent = math.floor(math.log10(largest))
    return exponent if exponent < -3 or exponent >= 5 else 0


def format_value(
    val: float,
    err_minus: float,
    err_plus: float,
    precision: Optional[int] = None,
    sources: Optional[Dict[str, Dict[str, float]]] = None,
) -> Tuple[str, List[str]]:
    """
    Format a result as mathtext. Returns the value with its total uncertainty,
    and, with two or more named sources, the lines listing them.
    """
    parts = [("", {"plus": err_plus, "minus": err_minus})]
    if sources is not None and len(sources) > 1:
        parts += list(sources.items())

    sizes = [e[side] for _, e in parts for side in ("plus", "minus")]
    exponent = _common_exponent(val, err_minus, err_plus)
    scale = 10.0**exponent

    decimals = precision
    if decimals is None:
        decimals = error_decimals(*(v / scale for v in sizes))
    number = f"{val / scale:g}" if decimals is None else f"{val / scale:.{decimals}f}"

    errors = [
        _latex_error({k: v / scale for k, v in e.items()}, decimals or 0)
        for _, e in parts
    ]
    value = f"${number} {errors[0]}$"
    listed = [f"${error}$ ({name})" for error, (name, _) in zip(errors[1:], parts[1:])]
    lines = [
        " ".join(listed[i : i + SOURCES_PER_LINE])
        for i in range(0, len(listed), SOURCES_PER_LINE)
    ]

    if exponent:
        times = rf"$\times 10^{{{exponent}}}$"
        value = f"({value}) {times}"
        if lines:
            lines[0] = "[" + lines[0]
            lines[-1] = f"{lines[-1]}] {times}"
    return value, lines


def format_limit(
    value: float, limit: str, cl: float, precision: Optional[int] = None
) -> str:
    """Format a limit, keeping the digits given unless a precision is set."""
    exponent = _common_exponent(value)
    mantissa = value / 10.0**exponent
    number = f"{mantissa:g}" if precision is None else f"{mantissa:.{precision}f}"
    if exponent:
        number += rf" \times 10^{{{exponent}}}"
    sign = "<" if limit == "upper" else ">"
    return rf"${sign} {number}$ ({cl:g}% CL)"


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


def figure_size(cfg: dict) -> Tuple[Optional[float], float]:
    """The requested width in inches, if any, and the font scale."""
    width, font = cfg.get("width"), cfg.get("font_size")
    if isinstance(width, str):
        width, column_font = COLUMNS[width]
        font = font or column_font
    return width, (font or BASE_FONT) / BASE_FONT


def build_rows(results: List[dict], headings: bool) -> List[Tuple[str, Any]]:
    """
    The rows of the plot from bottom to top: ("result", result) and, if headings
    are wanted, ("heading", group name) above each group.
    """
    rows: List[Tuple[str, Any]] = []
    previous = None
    for r in results:  # top to bottom
        if headings and r["group"] is not None and r["group"] != previous:
            rows.append(("heading", r["group"]))
        previous = r["group"]
        rows.append(("result", r))
    return rows[::-1]


def compute_separators(
    rows: List[Tuple[str, Any]],
) -> Tuple[List[float], List[float]]:
    """Heights of the lines between groups and between subgroups."""
    group_seps: List[float] = []
    subgroup_seps: List[float] = []
    previous = None

    for y in reversed(range(len(rows))):  # top to bottom
        kind, item = rows[y]
        if kind == "heading":
            if previous is not None:
                group_seps.append(y + 0.5)
                previous = None  # the line for this group is already placed
            continue
        if previous is not None:
            if item["group"] != previous["group"]:
                group_seps.append(y + 0.5)
            elif item["subgroup"] != previous["subgroup"]:
                subgroup_seps.append(y + 0.5)
        previous = item

    return group_seps, subgroup_seps


def _wants_breakdown(r: dict, cfg: dict) -> bool:
    own = r.get("show_breakdown")
    return bool(cfg.get("show_breakdown")) if own is None else own


def _draw_limit(ax, y: float, r: dict, end: float, color: str, s: float) -> None:
    """A bar at the limit with an arrow towards the allowed values."""
    x = r["value"]
    ax.plot([x, x], [y - 0.2, y + 0.2], color=color, lw=3 * s, zorder=3)
    ax.annotate(
        "",
        xy=(end, y),
        xytext=(x, y),
        arrowprops={
            "arrowstyle": "-|>",
            "color": color,
            # An open head marks unpublished results, like the open markers
            "fc": color if r.get("is_published", True) else "white",
            "lw": 2.5 * s,
            "shrinkA": 0,
            "shrinkB": 0,
            "mutation_scale": 16 * s,
        },
        zorder=3,
    )


# A line of text: the string and its matplotlib text properties
Line = Tuple[str, Dict[str, Any]]


def _row_columns(
    r: dict, layout: str, cfg: dict, scale: float
) -> Tuple[List[Line], List[Line]]:
    """
    The lines of text of one result, as a left and a right column. The "below"
    layouts put everything in the left column.
    """
    name: Line = (r["name"], {"fontsize": 13 * scale, "fontweight": "bold"})
    small = {"fontsize": 9 * scale, "color": "dimgray"}
    source = r.get("source") if cfg.get("show_source") else None

    breakdown: List[str] = []
    if r.get("limit"):
        value = format_limit(r["value"], r["limit"], r["cl"], cfg.get("precision"))
    else:
        value, breakdown = format_value(
            r["value"],
            r["err_minus"],
            r["err_plus"],
            precision=cfg.get("precision"),
            sources=r.get("sources") if _wants_breakdown(r, cfg) else None,
        )
    values: List[Line] = [(value, {"fontsize": 13 * scale})]
    values += [(line, {"fontsize": 9 * scale}) for line in breakdown]
    sources: List[Line] = [(source, small)] if source else []

    if layout in ("right", "outside"):
        return [name] + sources, values
    values[0] = (value, {"fontsize": 12 * scale})
    return [name] + values + sources, []


def _line_height(line: Line) -> float:
    """Height of a line in points, with room for asymmetric errors."""
    return 1.3 * line[1]["fontsize"]


def _row_texts(ax, y: float, columns, layout: str, row_inches: float) -> list:
    """
    Draw the text of one result. x is in axes fraction, y in data units.
    Returns a list of (text, side) with side "left" or "right".
    """
    trans = blended_transform_factory(ax.transAxes, ax.transData)
    inside = layout in ("right", "below")
    texts = []

    for side, lines in zip(("left", "right"), columns):
        x = (PAD if inside else -PAD) if side == "left" else 1 - PAD
        ha = ("left" if inside else "right") if side == "left" else "right"
        if side == "right" and not inside:
            x, ha = 1 + PAD, "left"

        # Centre the stack of lines on the row
        top = sum(map(_line_height, lines)) / 2
        for i, line in enumerate(lines):
            text, style = line
            height = _line_height(line)
            indent = 0.02 if layout == "below" and i else 0.0
            artist = ax.text(
                x + indent,
                y + (top - height / 2) / 72 / row_inches,
                text,
                transform=trans,
                ha=ha,
                va="center",
                **style,
            )
            texts.append((artist, side))
            top -= height

    return texts


def _theory_colors(theory: list) -> List[str]:
    """Each band's own color, or a default that tells several bands apart."""
    return [
        t.get("style", {}).get("color")
        or (THEORY_COLORS[i % len(THEORY_COLORS)] if len(theory) > 1 else "gray")
        for i, t in enumerate(theory)
    ]


def _draw_band(ax, t: dict, color: str) -> None:
    x0 = t["value"] - t["err_minus"]
    x1 = t["value"] + t["err_plus"]

    style = t.get("style", {})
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


def _legend_handle(t: dict, color: str):
    """A legend key drawn the same way as the band."""
    style = t.get("style", {})
    band = style.get("band", "filled")

    if band == "hatched":
        return Patch(
            facecolor="none",
            edgecolor=color,
            hatch="////",
            linewidth=0,
            alpha=style.get("alpha", 0.8),
        )
    if band == "dotted":
        alpha = style.get("alpha", 1.0)
        return Line2D([], [], color=color, ls=":", lw=1.8, alpha=alpha)
    return Patch(color=color, alpha=style.get("alpha", 0.3), lw=0)


def _unpublished_handle(results: list, s: float):
    """A key like the open markers, or open arrowheads, on the plot."""
    hidden = [r for r in results if not r.get("is_published", True)]
    measured = [r for r in hidden if not r.get("limit")]
    if measured:
        marker = measured[0].get("style", {}).get("marker", "o")
    else:
        marker = "<" if hidden[0]["limit"] == "upper" else ">"
    return Line2D(
        [],
        [],
        ls="none",
        marker=marker,
        color="black",
        fillstyle="none",
        markersize=7 * s,
    )


def _theory_entries(theory: list, colors: list, cfg: dict) -> Tuple[list, list]:
    labels = []
    for t in theory:
        value, _ = format_value(
            t["value"], t["err_minus"], t["err_plus"], cfg.get("precision")
        )
        labels.append(f"{t['name']}: {value}")
    return [_legend_handle(t, c) for t, c in zip(theory, colors)], labels


def _draw_legend(ax, handles: list, labels: list, scale: float, ncol: int):
    # Just below the x-axis label, which is only placed once the figure is drawn
    ax.figure.canvas.draw()
    bottom = ax.xaxis.label.get_window_extent().y0
    y = ax.transAxes.inverted().transform((0, bottom))[1]
    return ax.legend(
        handles,
        labels,
        loc="upper center",
        bbox_to_anchor=(0.5, y - 0.02),
        ncol=ncol,
        frameon=False,
        fontsize=11 * scale,
    )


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


def _find_reference(data: dict, cfg: dict) -> Tuple[dict, Optional[str]]:
    """The pull reference, and its name if it is one of the results."""
    reference = cfg.get("pull_reference")
    theory = data.get("theory", [])

    if reference is None:
        if len(theory) != 1:
            raise ValueError("set pull_reference: there is not exactly one theory")
        return theory[0], None

    if isinstance(reference, str):
        matches = [t for t in theory if t["name"] == reference]
        results = [r for r in data["results"] if r["name"] == reference]
        if len(matches) + len(results) > 1:
            raise ValueError(f"pull reference {reference!r} is ambiguous")
        if matches:
            return matches[0], None
        if results:
            if results[0].get("limit"):
                raise ValueError("a limit cannot be the pull reference")
            return results[0], reference
        try:
            reference = float(reference)
        except ValueError:
            raise ValueError(f"no theory or result named {reference!r}") from None

    return {"value": reference, "err_plus": 0.0, "err_minus": 0.0}, None


def compute_pull(r: dict, reference: dict, include_reference: bool) -> Optional[float]:
    """
    (result - reference) / uncertainty, using the uncertainties on the sides that
    face each other. With include_reference the two are added in quadrature,
    which assumes they are independent. None for limits and zero uncertainty.
    """
    if r.get("limit"):
        return None
    difference = r["value"] - reference["value"]
    error = r["err_minus"] if difference > 0 else r["err_plus"]
    if include_reference:
        other = reference["err_plus"] if difference > 0 else reference["err_minus"]
        error = math.hypot(error, other)
    return difference / error if error > 0 else None


def _draw_pulls(pull_ax, rows: list, data: dict, cfg: dict, s: float) -> None:
    reference, own_name = _find_reference(data, cfg)
    highlight = cfg.get("highlight_color", "gold")
    largest = 0.0

    pull_ax.axvspan(-2, 2, color="gray", alpha=0.12, lw=0)
    pull_ax.axvspan(-1, 1, color="gray", alpha=0.18, lw=0)
    pull_ax.axvline(0, color="gray", lw=1)

    for y, (kind, r) in enumerate(rows):
        if kind != "result":
            continue
        if r.get("is_this_work") and highlight:
            pull_ax.axhspan(
                y - 0.5, y + 0.5, color=highlight, alpha=0.2, lw=0, zorder=0
            )
        if r["name"] == own_name:
            continue
        pull = compute_pull(r, reference, cfg.get("pull_reference_error", False))
        if pull is None:
            continue
        largest = max(largest, abs(pull))
        style = r.get("style", {})
        pull_ax.plot(
            pull,
            y,
            marker=style.get("marker", "o"),
            color=style.get("color", "black"),
            markersize=7 * s,
            fillstyle="full" if r.get("is_published", True) else "none",
            ls="none",
            zorder=3,
        )

    half = max(3, math.ceil(largest + 0.5))
    pull_ax.set_xlim(-half, half)
    pull_ax.xaxis.set_major_locator(MaxNLocator(nbins=5, integer=True))
    pull_ax.set_yticks([])
    pull_ax.tick_params(axis="y", which="both", left=False, right=False)
    pull_ax.tick_params(axis="x", which="both", labelsize=11 * s)
    pull_ax.set_xlabel(r"Pull [$\sigma$]", fontsize=14 * s)


def _raise_clear_of(ax, label, obstacles: list) -> None:
    """Move a label up until it no longer overlaps any of the obstacles."""
    for _ in range(20):
        box = label.get_window_extent()
        hits = [o for o in obstacles if box.overlaps(o.get_window_extent())]
        if not hits:
            return
        top = max(o.get_window_extent().y1 for o in hits)
        x, y = label.get_position()
        pixel_y = label.get_transform().transform((x, y))[1] + (top - box.y0) + 2
        label.set_position((x, ax.transData.inverted().transform((0, pixel_y))[1]))


# --------------------------------------------------
# Main plotting function
# --------------------------------------------------
def plot_vertical_comparison(
    data: dict,
    output: Union[str, Sequence[str]],
    collaboration: Optional[str] = None,
    layout: Optional[str] = None,
    x_min: Optional[float] = None,
    x_max: Optional[float] = None,
    simulation: Optional[bool] = None,
    label: Optional[str] = None,
    com: Optional[str] = None,
    lumi: Optional[float] = None,
    experiment: Optional[str] = None,
    pull: Optional[bool] = None,
    pull_reference: Union[float, str, None] = None,
    width: Union[float, str, None] = None,
    font_size: Optional[float] = None,
    log_x: Optional[bool] = None,
    colorblind: Optional[bool] = None,
) -> None:
    """
    Plot the results in `data` (as returned by load_results_json) to `output`,
    a file name or several of them.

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
        "experiment": experiment,
        "pull": pull,
        "pull_reference": pull_reference,
        "width": width,
        "font_size": font_size,
        "log_x": log_x,
        "colorblind": colorblind,
    }
    cfg.update({k: v for k, v in overrides.items() if v is not None})
    outputs = [output] if isinstance(output, (str, os.PathLike)) else list(output)

    # rc_context stops the collaboration style leaking into later plots
    with plt.rc_context():
        fig = render(data, cfg, collaboration).figure
        try:
            for path in outputs:
                fig.savefig(path, bbox_inches="tight")
                print(f"Vertical comparison plot saved to: {path}")
        finally:
            plt.close(fig)


class PlotResult(NamedTuple):
    figure: Any
    ax: Any
    pull_ax: Any  # None without a pull panel


def render(
    data: dict,
    cfg: dict,
    collaboration: Optional[str] = None,
    ax: Any = None,
    pull_ax: Any = None,
) -> PlotResult:
    """Check the settings and draw normalized data, on `ax` if given."""
    layout = cfg.get("layout", "right")
    if layout not in LAYOUTS:
        raise ValueError(f"layout must be one of: {', '.join(LAYOUTS)}")
    if collaboration is not None and collaboration not in COLLABORATIONS:
        raise ValueError(f"collaboration must be one of: {', '.join(COLLABORATIONS)}")
    x_min, x_max = cfg.get("x_min"), cfg.get("x_max")
    if x_min is not None and x_max is not None and x_min >= x_max:
        raise ValueError("x_min must be smaller than x_max")
    if cfg.get("log_x"):
        given = [x for x in (x_min, x_max) if x is not None]
        values = [i["value"] for i in data["results"] + data.get("theory", [])]
        if any(x <= 0 for x in given + values):
            raise ValueError("a log x-axis needs values and limits above zero")
    if cfg.get("pull"):
        _find_reference(data, cfg)  # fail before anything is drawn
        if ax is not None and pull_ax is None:
            raise ValueError("with your own ax, pass pull_ax for the pull panel")

    if collaboration:
        hep.style.use(collaboration)
    if cfg.get("colorblind"):
        data, cfg = colorblind_safe(data, cfg)
    fig = _draw(data, cfg, layout, collaboration, ax, pull_ax)

    if ax is None:
        ax = fig.axes[0]
        pull_ax = fig.axes[1] if cfg.get("pull") else None
    return PlotResult(fig, ax, pull_ax if cfg.get("pull") else None)


def _draw(
    data: dict,
    cfg: dict,
    layout: str,
    collaboration: Optional[str],
    ax: Any = None,
    pull_ax: Any = None,
):
    meta = data.get("metadata", {})
    theory = data.get("theory", [])
    rows = build_rows(data["results"], cfg.get("group_headings", False))
    results = [item for kind, item in rows if kind == "result"]
    n = len(rows)
    groups = cfg.get("groups") or {}
    width, s = figure_size(cfg)
    log_x = cfg.get("log_x", False)

    legend = bool(theory) and cfg.get("theory_legend", False)
    inside_labels = 0
    if not legend:
        inside_labels = sum(
            t.get("style", {}).get("label_position") == "inside" for t in theory
        )
    # Stacked text reaches close to the frame, so leave room for the tick marks
    margin = 0.2 if layout in ("below", "outside_below") else 0.0
    y_bottom = -0.5 - margin
    # Room for every inside label, in case they have to be stacked
    headroom = 0.7 + 0.5 * (inside_labels - 1) if inside_labels else 0.0
    y_top = n - 0.5 + margin + headroom

    columns = [
        _row_columns(item, layout, cfg, s) if kind == "result" else None
        for kind, item in rows
    ]
    tallest = max(
        sum(map(_line_height, lines)) for c in columns if c is not None for lines in c
    )
    base = 0.65 if layout in ("below", "outside_below") else 0.5
    row_height = cfg.get("row_height") or max(base * s, tallest / 72 + 0.14 * s)

    owns_figure = ax is None
    if owns_figure:
        height = row_height * (y_top - y_bottom) + 1.4 * s
        fig, ax = plt.subplots(figsize=(width or FIG_WIDTH, height))
        fig.subplots_adjust(
            left=0.125,
            right=0.125 + AXES_FRACTION,
            bottom=0.9 * s / height,
            top=1 - 0.5 * s / height,
        )
    else:
        fig = ax.figure
        fig.canvas.draw()  # settle the size of the caller's axes
        inches = ax.get_window_extent().height / fig.dpi
        row_height = inches / (y_top - y_bottom)
        if row_height < tallest / 72:
            warnings.warn("the axes is too short for the text", stacklevel=4)
    ax.set_ylim(y_bottom, y_top)
    ax.set_yticks([])
    ax.tick_params(axis="y", which="both", left=False, right=False)
    ax.tick_params(axis="x", which="both", labelsize=11 * s)

    # --------------------------------------------------
    # Result text (placed first: its size sets the limits)
    # --------------------------------------------------
    texts = []
    for y, (kind, item) in enumerate(rows):
        if kind == "result":
            texts += _row_texts(ax, y, columns[y], layout, row_height)
            continue
        group = groups.get(item) or {}
        x, ha = (PAD, "left") if layout in ("right", "below") else (-PAD, "right")
        ax.text(
            x,
            y - 0.1,
            group.get("label") or item,
            transform=blended_transform_factory(ax.transAxes, ax.transData),
            ha=ha,
            va="center",
            fontsize=13 * s,
            fontweight="bold",
            fontstyle="italic",
            color=group.get("color") or "black",
        )

    # Fraction of the axes covered by text on each side
    left: float = GAP
    right: float = GAP

    def widest(side):
        widths = [t.get_window_extent().width for t, s in texts if s == side]
        return max(widths, default=0.0)

    pull_width = PULL_WIDTH * (width or FIG_WIDTH) / FIG_WIDTH  # inches
    if owns_figure and width:
        # Give the axes whatever the text and panels outside it leave over
        left_in = right_in = TIGHT_PAD
        if layout in ("outside", "outside_below"):
            left_in += widest("left") / fig.dpi + PAD * width
        if layout == "outside":
            right_in += widest("right") / fig.dpi + PAD * width
        if cfg.get("pull"):
            right_in += 0.2 + pull_width
        axes_in = width - left_in - right_in
        if axes_in < 0.3 * width:
            warnings.warn(NARROW, stacklevel=4)
            axes_in = 0.3 * width
        fig.subplots_adjust(left=left_in / width, right=(left_in + axes_in) / width)

    if layout in ("right", "below"):
        axes_px = ax.get_window_extent().width
        left_px, right_px = widest("left"), widest("right")
        # Keep at least 40% of the axes for the data
        needed_px = (left_px + right_px) / 0.6
        if needed_px > axes_px:
            if owns_figure and not width:
                fig.set_size_inches(FIG_WIDTH * needed_px / axes_px, height)
                axes_px = needed_px
            else:
                warnings.warn(NARROW, stacklevel=4)
                left_px, right_px = (
                    px * axes_px / needed_px for px in (left_px, right_px)
                )
        left += PAD + left_px / axes_px
        if right_px:
            right += PAD + right_px / axes_px

    # --------------------------------------------------
    # Axis limits
    # --------------------------------------------------
    # On a log axis, limits are worked out in decades
    def to_axis(x: float) -> float:
        return math.log10(x) if log_x else x

    def from_axis(u: float) -> float:
        return 10**u if log_x else u

    items = results + theory
    # A bar reaching zero or below just runs off a log axis
    lows = [
        (
            i["value"] - i["err_minus"]
            if not log_x or i["value"] > i["err_minus"]
            else i["value"] / 3
        )
        for i in items
    ]
    lo = to_axis(min(lows))
    hi = to_axis(max(i["value"] + i["err_plus"] for i in items))

    # Limit arrows have no natural length: scale them to the spread of the data
    fallback = 0.2 if log_x else 0.2 * abs(hi) or 1.0
    arrow = 0.1 * (hi - lo) or fallback
    for r in results:
        if r.get("limit") == "upper":
            lo = min(lo, to_axis(r["value"]) - arrow)
        elif r.get("limit") == "lower":
            hi = max(hi, to_axis(r["value"]) + arrow)

    user_min, user_max = cfg.get("x_min"), cfg.get("x_max")
    u_min, u_max = _auto_limits(
        lo,
        hi,
        left,
        right,
        None if user_min is None else to_axis(user_min),
        None if user_max is None else to_axis(user_max),
    )
    if user_min is not None and user_max is not None:
        arrow = 0.08 * (u_max - u_min)
    x_min = user_min if user_min is not None else from_axis(u_min)
    x_max = user_max if user_max is not None else from_axis(u_max)

    outside = [r["name"] for r in results if not x_min <= r["value"] <= x_max]
    if outside:
        warnings.warn(f"outside the x-axis range: {', '.join(outside)}", stacklevel=3)

    if log_x:
        ax.set_xscale("log")
        ax.set_xlim(x_min, x_max)
    else:
        ax.set_xlim(x_min, x_max)
        if user_min is not None and user_max is not None:
            ax.set_xticks(np.linspace(x_min, x_max, 3))
        else:
            ax.xaxis.set_major_locator(MaxNLocator(nbins=4))
        ax.xaxis.set_minor_locator(AutoMinorLocator())

    xlabel = meta.get("observable", "")
    if meta.get("units"):
        xlabel = f"{xlabel} [{meta['units']}]".strip()
    ax.set_xlabel(xlabel, fontsize=14 * s)
    ax.xaxis.get_offset_text().set_fontsize(11 * s)

    # --------------------------------------------------
    # Results
    # --------------------------------------------------
    highlight = cfg.get("highlight_color", "gold")

    for y, (kind, r) in enumerate(rows):
        if kind != "result":
            continue
        style = r.get("style", {})
        color = style.get("color", "black")
        marker = style.get("marker", "o")
        fillstyle = "full" if r.get("is_published", True) else "none"

        if r.get("is_this_work") and highlight:
            ax.axhspan(y - 0.5, y + 0.5, color=highlight, alpha=0.2, lw=0, zorder=0)

        if r.get("limit"):
            step = -arrow if r["limit"] == "upper" else arrow
            end = from_axis(to_axis(r["value"]) + step)
            _draw_limit(ax, y, r, end, color, s)
            continue

        ax.errorbar(
            r["value"],
            y,
            xerr=[[r["err_minus"]], [r["err_plus"]]],
            fmt=marker,
            color=color,
            markersize=7 * s,
            linewidth=3 * s,
            fillstyle=fillstyle,
            zorder=3,
        )

        # Ticks on the bar marking the statistical part
        stat = r.get("sources", {}).get("stat")
        if _wants_breakdown(r, cfg) and stat:
            ax.errorbar(
                r["value"],
                y,
                xerr=[[stat["minus"]], [stat["plus"]]],
                fmt="none",
                ecolor=color,
                elinewidth=0,
                capsize=6 * s,
                capthick=1.5 * s,
                zorder=3,
            )

    # --------------------------------------------------
    # Group / subgroup separators
    # --------------------------------------------------
    group_seps, subgroup_seps = compute_separators(rows)

    for sep in group_seps:
        ax.axhline(y=sep, color="gray", lw=1.2, ls="--", alpha=0.6)

    if cfg.get("subgroup_separators"):
        for sep in subgroup_seps:
            ax.axhline(y=sep, color="gray", lw=0.8, ls=":", alpha=0.6)

    # --------------------------------------------------
    # Experiment label
    # --------------------------------------------------
    obstacles = []
    experiment = cfg.get("experiment") or (
        COLLABORATIONS.get(collaboration) if collaboration else None
    )
    if experiment:
        artists = hep.label.exp_label(
            exp=experiment,
            text=cfg.get("label", ""),
            data=not cfg.get("simulation", False),
            rlabel=_energy_label(cfg.get("com"), cfg.get("lumi")),
            loc=0,
            ax=ax,
            fontsize=16 * s,
        )
        obstacles = [a for a in artists if a is not None and a.get_text()]

    # --------------------------------------------------
    # Theory bands
    # --------------------------------------------------
    trans = blended_transform_factory(ax.transData, ax.transData)
    colors = _theory_colors(theory)
    for t, color in zip(theory, colors):
        _draw_band(ax, t, color)
        if legend:
            continue
        inside = t.get("style", {}).get("label_position") == "inside"
        text = ax.text(
            t["value"],
            n - 0.35 if inside else y_top + 0.08,
            t["name"],
            transform=trans,
            ha="center",
            va="bottom",
            fontsize=13 * s,
            color=color,
        )
        _raise_clear_of(ax, text, obstacles)
        obstacles.append(text)

    # --------------------------------------------------
    # Legend: theory bands, if wanted, and the meaning of open markers
    # --------------------------------------------------
    handles: list = []
    labels: list = []
    if legend:
        handles, labels = _theory_entries(theory, colors, cfg)
    note = cfg.get("unpublished_label", "Not published")
    if note and not all(r.get("is_published", True) for r in results):
        handles.append(_unpublished_handle(results, s))
        labels.append(note)
    if handles:
        ncol = min(2, len(handles))
        artist = _draw_legend(ax, handles, labels, s, ncol)
        if width and artist.get_window_extent().width > width * fig.dpi:
            _draw_legend(ax, handles, labels, s, 1)

    # --------------------------------------------------
    # Pull panel
    # --------------------------------------------------
    if cfg.get("pull"):
        if pull_ax is None:
            # Beside the main axes, past any values written outside it
            box = ax.get_position()
            width_px = fig.get_size_inches()[0] * fig.dpi
            gap = 0.2 * fig.dpi / width_px
            if layout == "outside":
                gap += widest("right") / width_px + PAD * box.width
            pull_ax = fig.add_axes(
                (
                    box.x1 + gap,
                    box.y0,
                    pull_width * fig.dpi / width_px,
                    box.height,
                )
            )
        pull_ax.set_ylim(y_bottom, y_top)
        _draw_pulls(pull_ax, rows, data, cfg, s)
        for sep in group_seps:
            pull_ax.axhline(y=sep, color="gray", lw=1.2, ls="--", alpha=0.6)

    return fig
