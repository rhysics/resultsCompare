from typing import List, Literal, Optional, Union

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


class Uncertainties(StrictModel):
    total: ErrorValue
    stat: Optional[ErrorValue] = None
    syst: Optional[ErrorValue] = None

    @field_validator("total", "stat", "syst")
    @classmethod
    def _non_negative(cls, err):
        if isinstance(err, float) and err < 0:
            raise ValueError("uncertainties must be non-negative")
        return err


# -----------------------------
# Style models
# -----------------------------


def _check_color(color: Optional[str]) -> Optional[str]:
    if color is not None and not is_color_like(color):
        raise ValueError(f"{color!r} is not a matplotlib color")
    return color


class ResultStyle(StrictModel):
    color: Optional[str] = None
    marker: Optional[str] = None

    _color = field_validator("color")(_check_color)

    @field_validator("marker")
    @classmethod
    def _valid_marker(cls, marker):
        if marker is not None:
            MarkerStyle(marker)  # raises ValueError if unknown
        return marker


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
    value: float
    uncertainties: Uncertainties

    group: Optional[str] = None
    subgroup: Optional[str] = None

    source: Optional[str] = None
    is_published: bool = True
    is_this_work: bool = False

    style: Optional[ResultStyle] = None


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


class PlotConfig(StrictModel):
    layout: Layout = "right"
    x_min: Optional[float] = None
    x_max: Optional[float] = None

    group_order: List[str] = []
    subgroup_order: List[str] = []
    subgroup_separators: bool = False

    precision: Optional[int] = Field(default=None, ge=0, le=12)
    show_breakdown: bool = False
    show_source: bool = False
    highlight_color: Optional[str] = "gold"

    # Experiment label, used with a collaboration style
    simulation: bool = False
    label: str = ""
    com: Optional[Union[float, str]] = None
    lumi: Optional[float] = None

    _color = field_validator("highlight_color")(_check_color)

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
