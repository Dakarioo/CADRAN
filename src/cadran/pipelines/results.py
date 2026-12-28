"""What a run did. Shared by the pipeline, the reports and the monitoring."""

from datetime import datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict

from cadran.models import DataOrigin
from cadran.quality.freshness import Freshness


class StepStatus(StrEnum):
    SUCCESS = "success"
    SKIPPED = "skipped"
    FAILED = "failed"


class RunStatus(StrEnum):
    SUCCESS = "success"
    PARTIAL = "partial"
    FAILED = "failed"
    ABORTED = "aborted"
    """The process was killed before the end of the run."""


class StepResult(BaseModel):
    model_config = ConfigDict(frozen=True)

    name: str
    status: StepStatus
    duration_s: float
    error_code: str | None = None
    detail: str | None = None
    metrics: dict[str, Any] = {}


class RunReport(BaseModel):
    """Aggregated metrics only: a report never contains a listing, a price or a title."""

    model_config = ConfigDict(frozen=True)

    run_uid: str
    data_origin: DataOrigin
    mode: str
    trigger: str = "unknown"
    status: RunStatus
    started_at: datetime
    finished_at: datetime
    duration_s: float
    catalog_size: int
    steps: tuple[StepResult, ...]
    listings: dict[str, int]
    price_types: dict[str, int] = {}
    issues: dict[str, int]
    coverage: dict[str, int] = {}
    freshness: tuple[Freshness, ...]

    @property
    def unavailable_sources(self) -> tuple[StepResult, ...]:
        return tuple(step for step in self.steps if step.status is not StepStatus.SUCCESS)
