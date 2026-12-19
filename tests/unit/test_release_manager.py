"""Unit tests for Release Readiness Manager."""

from pathlib import Path

from nxgen_qa.models.config import ToolkitConfig
from nxgen_qa.models.test_case import TestCaseCreate, TestPriority, TestStatus
from nxgen_qa.services.release_manager import ReleaseManager
from nxgen_qa.services.test_case_manager import TestCaseManager
from nxgen_qa.storage.database import Database
from nxgen_qa.storage.repositories import (
    BackupRepository,
    CheckpointRepository,
    ManifestRepository,
    ReleaseRepository,
    TestCaseRepository,
)


def _make_release_manager(
    project_dir: Path, db: Database, config: ToolkitConfig
) -> tuple[ReleaseManager, TestCaseManager]:
    tc_mgr = TestCaseManager(TestCaseRepository(db))
    rel_mgr = ReleaseManager(
        project_dir=project_dir,
        config=config,
        test_case_manager=tc_mgr,
        backup_repo=BackupRepository(db),
        checkpoint_repo=CheckpointRepository(db),
        manifest_repo=ManifestRepository(db),
        release_repo=ReleaseRepository(db),
    )
    return rel_mgr, tc_mgr


def test_release_blocked_then_ready(
    temp_workspace: Path, initialized_db: Database, sample_config: ToolkitConfig
) -> None:
    sample_config.release.min_pass_rate = 80.0
    sample_config.release.max_pending_ratio = 0.25
    sample_config.release.require_backup_verified = True
    sample_config.release.require_checkpoint = True
    sample_config.release.require_integrity_manifest = True

    rel_mgr, tc_mgr = _make_release_manager(temp_workspace, initialized_db, sample_config)
    blocked = rel_mgr.evaluate()
    assert blocked.status == "blocked"
    assert blocked.blockers_count >= 4

    tc_mgr.create_case(
        TestCaseCreate(
            title="Critical smoke",
            priority=TestPriority.CRITICAL,
            status=TestStatus.FAILED,
        )
    )
    failed_eval = rel_mgr.evaluate()
    assert failed_eval.status == "blocked"

    # Relax optional gates and pass critical test
    sample_config.release.require_backup_verified = False
    sample_config.release.require_checkpoint = False
    sample_config.release.require_integrity_manifest = False
    tc_mgr.set_status("TC-0001", TestStatus.PASSED)
    ready = rel_mgr.evaluate()
    assert ready.status == "ready"
    assert ready.blockers_count == 0
    assert len(rel_mgr.list_history()) == 3
