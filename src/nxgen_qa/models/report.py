"""QA report generation models."""

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field

from nxgen_qa.models.backup import BackupVerificationResult
from nxgen_qa.models.checkpoint import Checkpoint
from nxgen_qa.models.release import ReleaseEvaluation
from nxgen_qa.models.test_case import TestCase, TestRunHistoryEntry, TestSummary


class ReportFormat(StrEnum):
    """Supported QA report output formats."""

    CSV = "csv"
    JSON = "json"
    HTML = "html"
    ALL = "all"


class ReportBundle(BaseModel):
    """Complete data payload passed to CSV, JSON, and HTML report writers."""

    project_name: str
    project_version: str
    toolkit_version: str
    generated_at: str
    test_summary: TestSummary
    test_cases: list[TestCase] = Field(default_factory=list)
    history: list[TestRunHistoryEntry] = Field(default_factory=list)
    latest_manifest: dict[str, Any] | None = None
    latest_backup: BackupVerificationResult | None = None
    latest_checkpoint: Checkpoint | None = None
    latest_release: ReleaseEvaluation | None = None


class GeneratedReport(BaseModel):
    """Metadata for a single generated report file."""

    format: str
    output_path: str
    size_bytes: int = Field(ge=0)
    sha256: str
