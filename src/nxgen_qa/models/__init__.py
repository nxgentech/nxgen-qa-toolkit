"""Pydantic domain models and schemas for NxGen QA Toolkit."""

from nxgen_qa.models.backup import BackupVerificationRequest, BackupVerificationResult
from nxgen_qa.models.checkpoint import Checkpoint, CheckpointVerificationResult
from nxgen_qa.models.config import ToolkitConfig
from nxgen_qa.models.integrity import (
    IntegrityDiff,
    IntegrityManifest,
    IntegrityVerificationResult,
    ManifestEntry,
)
from nxgen_qa.models.release import CriterionResult, CriterionStatus, ReleaseEvaluation
from nxgen_qa.models.report import GeneratedReport, ReportBundle, ReportFormat
from nxgen_qa.models.test_case import (
    ImportResult,
    TestCase,
    TestCaseCreate,
    TestCaseUpdate,
    TestPriority,
    TestRunHistoryEntry,
    TestStatus,
    TestSummary,
)

__all__ = [
    "BackupVerificationRequest",
    "BackupVerificationResult",
    "Checkpoint",
    "CheckpointVerificationResult",
    "CriterionResult",
    "CriterionStatus",
    "GeneratedReport",
    "ImportResult",
    "IntegrityDiff",
    "IntegrityManifest",
    "IntegrityVerificationResult",
    "ManifestEntry",
    "ReleaseEvaluation",
    "ReportBundle",
    "ReportFormat",
    "TestCase",
    "TestCaseCreate",
    "TestCaseUpdate",
    "TestPriority",
    "TestRunHistoryEntry",
    "TestStatus",
    "TestSummary",
    "ToolkitConfig",
]
