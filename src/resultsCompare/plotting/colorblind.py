"""Swap colors for ones that stay distinct with color vision deficiency."""

from typing import Any, Dict, Optional, Tuple

# The Okabe-Ito palette
BLUE, ORANGE, GREEN = "#0072B2", "#E69F00", "#009E73"
VERMILLION, PURPLE, SKY = "#D55E00", "#CC79A7", "#56B4E9"

# Common color names and what replaces them. Other colors, such as hex codes,
# are taken to be deliberate and left as they are.
REPLACEMENTS = {
    name: color
    for color, names in (
        (BLUE, ("blue", "b", "tab:blue")),
        (ORANGE, ("orange", "tab:orange")),
        (GREEN, ("green", "g", "lime", "tab:green")),
        (VERMILLION, ("red", "r", "tab:red")),
        (PURPLE, ("purple", "magenta", "m", "pink", "tab:purple", "tab:pink")),
        (SKY, ("cyan", "c", "tab:cyan")),
    )
    for name in names
}

THEORY_DEFAULTS = (BLUE, ORANGE, GREEN, PURPLE, SKY)
# With several bands, their pattern tells them apart as well as their color
BANDS = ("filled", "hatched", "dotted")


def _replace(color: Optional[str]) -> Optional[str]:
    return REPLACEMENTS.get(color.lower(), color) if color else color


def _restyle(item: dict, key: str = "style") -> dict:
    style = dict(item.get(key) or {})
    if style.get("color"):
        style["color"] = _replace(style["color"])
    return {**item, key: style}


def colorblind_safe(
    data: Dict[str, Any], cfg: Dict[str, Any]
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Copies of the data and settings with colorblind-friendly styles."""
    theory = []
    for i, entry in enumerate(data.get("theory", [])):
        entry = _restyle(entry)
        if len(data["theory"]) > 1:
            style = entry["style"]
            if not style.get("color"):
                style["color"] = THEORY_DEFAULTS[i % len(THEORY_DEFAULTS)]
            if not style.get("band"):
                style["band"] = BANDS[i % len(BANDS)]
        theory.append(entry)

    data = {
        **data,
        "results": [_restyle(r) for r in data["results"]],
        "theory": theory,
    }
    groups = {
        name: {**group, "color": _replace(group.get("color"))}
        for name, group in (cfg.get("groups") or {}).items()
    }
    highlight = _replace(cfg.get("highlight_color", "gold"))
    return data, {**cfg, "groups": groups, "highlight_color": highlight}
