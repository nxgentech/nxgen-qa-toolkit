"""Unit tests for QA Report Generator (including XSS escaping)."""

import json
from pathlib import Path

import pytest

from nxgen_qa.core.errors import ConflictError
from nxgen_qa.models.config import ToolkitConfig
from nxgen_qa.models.report import ReportFormat
from nxgen_qa.models.test_case import TestCaseCreate, TestStatus
from nxgen_qa.services.report_generator import ReportGenerator
from nxgen_qa.services.test_case_manager import TestCaseManager
from nxgen_qa.storage.database import Database
from nxgen_qa.storage.repositories import (
    BackupRepository,
    CheckpointRepository,
    ManifestRepository,
    ReleaseRepository,
    TestCaseRepository,
)


def test_report_generator_all_formats_and_xss_escape(
    tmp_path: Path, initialized_db: Database, sample_config: ToolkitConfig
) -> None:
    tc_mgr = TestCaseManager(TestCaseRepository(initialized_db))
    tc_mgr.create_case(
        TestCaseCreate(
            title="<script>alert('xss')</script>",
            module="security",
            status=TestStatus.PASSED,
        )
    )
    gen = ReportGenerator(
        config=sample_config,
        test_case_manager=tc_mgr,
        manifest_repo=ManifestRepository(initialized_db),
        backup_repo=BackupRepository(initialized_db),
        checkpoint_repo=CheckpointRepository(initialized_db),
        release_repo=ReleaseRepository(initialized_db),
    )

    out_dir = tmp_path / "reports"
    reports = gen.generate([ReportFormat.ALL], out_dir, include_history=True)
    assert len(reports) == 3

    with pytest.raises(ConflictError):
        gen.generate([ReportFormat.HTML], out_dir)

    html = (out_dir / "qa-report.html").read_text(encoding="utf-8")
    assert "<script>alert" not in html
    assert "&lt;script&gt;" in html
    assert "Not yet executed" in html

    data = json.loads((out_dir / "qa-report.json").read_text(encoding="utf-8"))
    assert data["test_summary"]["total"] == 1
    assert data["latest_backup"] is None
    assert (out_dir / "qa-report.csv").is_file()
