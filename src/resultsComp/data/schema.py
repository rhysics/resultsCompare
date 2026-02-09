from typing import Optional, List, Union
from pydantic import BaseModel, field_validator

# -----------------------------
# Uncertainty models
# -----------------------------


class AsymmetricError(BaseModel):
    plus: float
    minus: float


ErrorValue = Union[float, AsymmetricError]


class Uncertainties(BaseModel):
    total: ErrorValue
    stat: Optional[ErrorValue] = None
    syst: Optional[ErrorValue] = None


# -----------------------------
# Style models
# -----------------------------


class Style(BaseModel):
    color: Optional[str] = None
    marker: Optional[str] = None
    band: Optional[str] = None
    alpha: Optional[float] = None
    label_position: Optional[str] = None


# -----------------------------
# Core data models
# -----------------------------


class ResultEntry(BaseModel):
    name: str
    order: int
    value: float
    uncertainties: Uncertainties

    group: Optional[str] = None
    subgroup: Optional[str] = None

    source: Optional[str] = None
    is_published: bool = True
    is_this_work: bool = False

    style: Optional[Style] = None


class TheoryEntry(BaseModel):
    name: str
    value: float
    uncertainties: Uncertainties
    source: Optional[str] = None
    style: Optional[Style] = None


class ResultsFile(BaseModel):
    metadata: Optional[dict] = None
    results: List[ResultEntry]
    theory: Optional[List[TheoryEntry]] = None
    plot: Optional[dict] = None
