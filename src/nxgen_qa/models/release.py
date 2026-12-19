"""Release readiness evaluation models."""

from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, Field


class CriterionStatus(StrEnum):
    """Evaluation status of a single release criterion."""

    PASSED = "passed"
    FAILED = "failed"
    WARNING = "warning"
    SKIPPED = "skipped"


class CriterionResult(BaseModel):
    """Single release acceptance criterion evaluation."""

    criterion_id: str
    name: str
    status: CriterionStatus
    blocking: bool = True
    message: str
    actual_value: str | int | float | bool | None = None
    threshold: str | int | float | bool | None = None


class ReleaseEvaluation(BaseModel):
    """Overall release readiness verdict persisted in SQLite."""

    id: str
    version: str
    status: Literal["ready", "ready_with_warnings", "blocked"]
    blockers_count: int = Field(ge=0)
    warnings_count: int = Field(ge=0)
    criteria: list[CriterionResult] = Field(default_factory=list)
    evaluated_at: str
