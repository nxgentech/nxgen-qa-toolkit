"""Unit tests for terminal Project Dashboard renderer."""

from io import StringIO

from rich.console import Console

from nxgen_qa.dashboard.renderer import DashboardData, render_dashboard
from nxgen_qa.models.backup import BackupVerificationResult
from nxgen_qa.models.checkpoint import Checkpoint
from nxgen_qa.models.release import ReleaseEvaluation
from nxgen_qa.models.test_case import TestCase, TestPriority, TestStatus, TestSummary


def test_render_dashboard_empty_and_populated() -> None:
    buf = StringIO()
    console = Console(file=buf, force_terminal=False, no_color=True, width=100)
    empty_data = DashboardData(
        project_name="Empty",
        project_version="0.1.0",
        project_dir="/tmp/empty",
        generated_at="2026-12-20T00:00:00Z",
        test_summary=TestSummary(),
    )
    render_dashboard(empty_data, console)
    out = buf.getvalue()
    assert "Empty" in out
    assert "NOT RUN" in out

    buf2 = StringIO()
    console2 = Console(file=buf2, force_terminal=False, no_color=True, width=100)
    full_data = DashboardData(
        project_name="Full",
        project_version="1.0.0",
        project_dir="/tmp/full",
        generated_at="2026-12-20T00:00:00Z",
        test_summary=TestSummary(
            total=1,
            executed_count=1,
            pass_rate_percent=0.0,
            by_status={"failed": 1, "passed": 0, "blocked": 0, "pending": 0},
        ),
        attention_items=[
            TestCase(
                id="TC-0001",
                title="Boom",
                priority=TestPriority.CRITICAL,
                status=TestStatus.FAILED,
                created_at="2026-12-20T00:00:00Z",
                updated_at="2026-12-20T00:00:00Z",
            )
        ],
        latest_manifest={"name": "m1", "file_count": 3},
        latest_backup=BackupVerificationResult(
            id="b1",
            source_path="s",
            backup_path="b",
            status="passed",
            matched_count=3,
            verified_at="2026-12-20T00:00:00Z",
        ),
        latest_checkpoint=Checkpoint(
            id="c1",
            label="cp1",
            root_path=".",
            manifest_path="m.json",
            file_count=3,
            total_bytes=100,
            created_at="2026-12-20T00:00:00Z",
        ),
        latest_release=ReleaseEvaluation(
            id="r1",
            version="1.0.0",
            status="blocked",
            blockers_count=1,
            warnings_count=0,
            evaluated_at="2026-12-20T00:00:00Z",
        ),
    )
    render_dashboard(full_data, console2)
    out2 = buf2.getvalue()
    assert "TC-0001" in out2
    assert "BLOCKED" in out2
