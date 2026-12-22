from typing import Dict, List, Literal, Optional, Union

from matplotlib.colors import is_color_like
from matplotlib.markers import MarkerStyle
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

Layout = Literal["right", "below", "outside", "outside_below"]


class StrictModel(BaseModel):
    """Reject unknown keys and NaN/inf, so typos are reported rather than ignored."""

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


# -----------------------------
# Uncertainty models
# -----------------------------


class AsymmetricError(StrictModel):
    # Both sides are magnitudes: "minus": 0.2 means value - 0.2
    plus: float = Field(ge=0)
    minus: float = Field(ge=0)


ErrorValue = Union[float, AsymmetricError]


def _check_sign(err):
    if isinstance(err, float) and err < 0:
        raise ValueError("uncertainties must be non-negative")
    return err


class Uncertainties(BaseModel):
    """
    `total`, plus any number of named sources such as "stat", "syst" or "lumi".
    Sources keep the order in which they are written; null ones are ignored.
    """

    model_config = ConfigDict(extra="allow", allow_inf_nan=False)
    __pydantic_extra__: Dict[str, Optional[ErrorValue]]

    total: ErrorValue

    _total = field_validator("total")(_check_sign)

    @model_validator(mode="after")
    def _valid_sources(self):
        for name, err in self.sources.items():
            if "$" in name:
                raise ValueError(f"source name {name!r} must not contain '$'")
            _check_sign(err)
        return self

    @property
    def sources(self) -> Dict[str, ErrorValue]:
        extra = self.__pydantic_extra__ or {}
        return {name: err for name, err in extra.items() if err is not None}


# -----------------------------
# Style models
# -----------------------------


def _check_color(color: Optional[str]) -> Optional[str]:
    if color is not None and not is_color_like(color):
        raise ValueError(f"{color!r} is not a matplotlib color")
    return color


def _check_marker(marker: Optional[str]) -> Optional[str]:
    if marker is not None:
        MarkerStyle(marker)  # raises ValueError if unknown
    return marker


class ResultStyle(StrictModel):
    color: Optional[str] = None
    marker: Optional[str] = None

    _color = field_validator("color")(_check_color)

    _marker = field_validator("marker")(_check_marker)


class TheoryStyle(StrictModel):
    color: Optional[str] = None
    band: Optional[Literal["filled", "hatched", "dotted"]] = None
    alpha: Optional[float] = Field(default=None, ge=0, le=1)
    label_position: Optional[Literal["top", "inside"]] = None

    _color = field_validator("color")(_check_color)


# -----------------------------
# Core data models
# -----------------------------


class ResultEntry(StrictModel):
    name: str
    order: int
    # For a limit, `value` is the limit itself
    value: float
    uncertainties: Optional[Uncertainties] = None

    limit: Optional[Literal["upper", "lower"]] = None
    cl: Optional[float] = Field(default=None, gt=0, lt=100)

    group: Optional[str] = None
    subgroup: Optional[str] = None

    source: Optional[str] = None
    is_published: bool = True
    is_this_work: bool = False
    # None: follow the plot setting
    show_breakdown: Optional[bool] = None

    style: Optional[ResultStyle] = None

    @model_validator(mode="after")
    def _limit_or_measurement(self):
        if self.limit is None:
            if self.uncertainties is None:
                raise ValueError("uncertainties are required unless this is a limit")
            if self.cl is not None:
                raise ValueError("cl is only used with a limit")
        else:
            if self.uncertainties is not None:
                raise ValueError("a limit takes no uncertainties")
            if self.cl is None:
                raise ValueError("a limit needs its confidence level, cl")
        return self


class TheoryEntry(StrictModel):
    name: str
    value: float
    uncertainties: Uncertainties
    source: Optional[str] = None
    style: Optional[TheoryStyle] = None


class Metadata(BaseModel):
    # Free-form: extra keys are allowed here
    model_config = ConfigDict(extra="allow")

    observable: str = ""
    units: str = ""
    description: str = ""


class GroupConfig(StrictModel):
    """Heading text and default style for one group."""

    label: Optional[str] = None
    color: Optional[str] = None
    marker: Optional[str] = None

    _color = field_validator("color")(_check_color)
    _marker = field_validator("marker")(_check_marker)


class PlotConfig(StrictModel):
    layout: Layout = "right"
    x_min: Optional[float] = None
    x_max: Optional[float] = None

    group_order: List[str] = []
    subgroup_order: List[str] = []
    subgroup_separators: bool = False
    group_headings: bool = False
    groups: Dict[str, GroupConfig] = {}

    precision: Optional[int] = Field(default=None, ge=0, le=12)
    show_breakdown: bool = False
    show_source: bool = False
    highlight_color: Optional[str] = "gold"

    # Size. `width` is that of the saved figure: inches, "single" or "double" column
    width: Optional[Union[Literal["single", "double"], float]] = None
    font_size: Optional[float] = Field(default=None, gt=0)
    row_height: Optional[float] = Field(default=None, gt=0)
    log_x: bool = False

    # Identify theory bands in a legend under the plot instead of labelling them
    theory_legend: bool = False
    # Swap common color names for ones distinct with color vision deficiency
    colorblind: bool = False
    # Text of the key explaining open markers; "" leaves the key out
    unpublished_label: str = "Not published"

    # Panel showing each result's distance from a reference, in standard deviations
    pull: bool = False
    # A theory or result name, or a number; default: the only theory entry
    pull_reference: Optional[Union[float, str]] = None
    pull_reference_error: bool = False

    # Experiment label. `experiment` is free text and defaults to the collaboration
    experiment: str = ""
    simulation: bool = False
    label: str = ""
    com: Optional[Union[float, str]] = None
    lumi: Optional[float] = None

    _color = field_validator("highlight_color")(_check_color)

    @field_validator("width")
    @classmethod
    def _positive_width(cls, width):
        if isinstance(width, float) and width <= 0:
            raise ValueError("width must be positive")
        return width

    @model_validator(mode="after")
    def _limits_ordered(self):
        if self.x_min is not None and self.x_max is not None:
            if self.x_min >= self.x_max:
                raise ValueError("x_min must be smaller than x_max")
        return self


class ResultsFile(StrictModel):
    metadata: Optional[Metadata] = None
    results: List[ResultEntry] = Field(min_length=1)
    theory: Optional[List[TheoryEntry]] = None
    plot: Optional[PlotConfig] = None
