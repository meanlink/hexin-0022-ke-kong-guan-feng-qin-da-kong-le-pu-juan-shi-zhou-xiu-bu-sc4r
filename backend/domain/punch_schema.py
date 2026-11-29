from pydantic import Field, model_validator

from domain.survey_schema import SurveyInput


class Cue(SurveyInput):
    beat_ms: int = Field(ge=0)
    track: int = Field(ge=1, le=96)


class OrderInput(SurveyInput):
    calibration_id: int = Field(ge=1)
    reference: str = Field(pattern=r"^[A-Z0-9][A-Z0-9-]{2,29}$")
    cues: list[Cue] = Field(min_length=1, max_length=1000)

    @model_validator(mode="after")
    def unique_cues(self):
        if len({(cue.beat_ms, cue.track) for cue in self.cues}) != len(self.cues):
            raise ValueError("A cue may only occur once at a given beat and track")
        return self


class SignoffInput(SurveyInput):
    acknowledged_masks: int = Field(ge=0, le=1000)
