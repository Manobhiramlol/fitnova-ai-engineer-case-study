"""Pydantic request/response and validation schemas."""

from datetime import datetime

from pydantic import BaseModel, Field, field_validator, model_validator


class FlagItem(BaseModel):
    """A single quality issue flagged during call analysis."""

    issue: str
    severity: str = Field(default="Medium")
    timestamp: str = Field(default="")
    quote: str = Field(default="")
    reason: str

    @field_validator("severity")
    @classmethod
    def validate_severity(cls, value: str) -> str:
        """Restrict severity values to the supported taxonomy."""
        allowed = {"Low", "Medium", "High"}
        if value not in allowed:
            raise ValueError(f"severity must be one of: {', '.join(sorted(allowed))}")
        return value


class ProcessCallRequest(BaseModel):
    """Request body for processing a sales call audio file."""

    audio_path: str = Field(..., description="Path to the audio file relative to project root or absolute")


class FeedbackSubmissionRequest(BaseModel):
    """Request body for submitting advisor feedback about a processed call."""

    call_id: int = Field(..., ge=1)
    advisor_id: str = Field(..., min_length=1)
    feedback_text: str = Field(..., min_length=1)


class FeedbackResponse(BaseModel):
    """Response returned after saving advisor feedback."""

    id: int
    call_id: int
    advisor_id: str
    feedback_text: str
    status: str
    created_at: datetime | None = None

    model_config = {"from_attributes": True}


class AnalysisResult(BaseModel):
    """Validated LLM analysis output with a richer rubric."""

    overall_score: int = Field(default=0, ge=1, le=10)
    needs_discovery: int = Field(default=0, ge=1, le=10)
    rapport: int = Field(default=0, ge=1, le=10)
    objection_handling: int = Field(default=0, ge=1, le=10)
    compliance: int = Field(default=0, ge=1, le=10)
    trial_booking: int = Field(default=0, ge=1, le=10)
    summary: str = Field(default="")
    issue_tags: list[str] = Field(default_factory=list)
    flags: list[FlagItem] = Field(default_factory=list)
    score: int = Field(default=0, ge=1, le=10)
    failure_reason: str | None = Field(default=None)
    status: str | None = Field(default=None)

    @field_validator("issue_tags", mode="before")
    @classmethod
    def coerce_none_issue_tags(cls, value: list[str] | None) -> list[str]:
        """Treat null issue tags from the LLM as an empty list."""
        return value or []

    @field_validator("flags", mode="before")
    @classmethod
    def coerce_none_flags(cls, value: list[FlagItem] | None) -> list[FlagItem]:
        """Treat null flags from the LLM as an empty list."""
        return value or []

    @model_validator(mode="before")
    @classmethod
    def derive_scores(cls, data):
        """Populate rubric-based scores before validation when omitted."""
        if not isinstance(data, dict):
            return data

        overall_score = data.get("overall_score")
        if overall_score is None:
            rubric_values = [
                data.get("needs_discovery"),
                data.get("rapport"),
                data.get("objection_handling"),
                data.get("compliance"),
                data.get("trial_booking"),
            ]
            if all(item is not None for item in rubric_values):
                data["overall_score"] = round(sum(rubric_values) / len(rubric_values))
            else:
                data["overall_score"] = 0

        if data.get("score") is None:
            data["score"] = data.get("overall_score") or 0

        return data


class CallResponse(BaseModel):
    """API response representing a stored call analysis."""

    id: int
    audio_path: str
    transcript: str
    score: int
    flags: list[FlagItem]
    raw_analysis: str
    created_at: datetime
    overall_score: int | None = None
    needs_discovery: int | None = None
    rapport: int | None = None
    objection_handling: int | None = None
    compliance: int | None = None
    trial_booking: int | None = None
    summary: str | None = None
    issue_tags: list[str] | None = None
    failure_reason: str | None = None
    status: str | None = None

    model_config = {"from_attributes": True}
