from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

AnchorSource = Literal["pin", "scan"]


class SurveyInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, allow_inf_nan=False)


class RollInput(SurveyInput):
    accession: str = Field(pattern=r"^[A-Z0-9][A-Z0-9-]{2,29}$")
    score_name: str = Field(min_length=1, max_length=150)
    stock_length_mm: float = Field(ge=80, le=200000)
    tracks: int = Field(ge=2, le=96)
    duration_ms: int = Field(ge=1000, le=3600000)
    hole_mm: float = Field(ge=0.5, le=5)


class AnchorInput(SurveyInput):
    beat_ms: int = Field(ge=0)
    scan_mm: float = Field(ge=0)
    source: AnchorSource


class TearInput(SurveyInput):
    from_mm: float = Field(ge=0)
    to_mm: float = Field(gt=0)
    first_track: int = Field(ge=1)
    last_track: int = Field(ge=1)
    note: str = Field(min_length=1, max_length=200)
