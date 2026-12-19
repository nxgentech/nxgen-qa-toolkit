"""Release Readiness Manager: evaluate configurable criteria against live QA evidence."""

import uuid
from pathlib import Path

from nxgen_qa.core.time_utils import parse_iso_datetime, utc_now, utc_now_iso
from nxgen_qa.models.config import ToolkitConfig
from nxgen_qa.models.release import CriterionResult, CriterionStatus, ReleaseEvaluation
from nxgen_qa.models.test_case import TestPriority, TestStatus
from nxgen_qa.services.test_case_manager import TestCaseManager
from nxgen_qa.storage.repositories import (
    BackupRepository,
    CheckpointRepository,
    ManifestRepository,
    ReleaseRepository,
)


class ReleaseManager:
    """Evaluates release readiness criteria and persists evaluation history."""

    def __init__(
        self,
        *,
        project_dir: Path,
        config: ToolkitConfig,
        test_case_manager: TestCaseManager,
        backup_repo: BackupRepository,
        checkpoint_repo: CheckpointRepository,
        manifest_repo: ManifestRepository,
        release_repo: ReleaseRepository,
    ) -> None:
        self.project_dir = project_dir.resolve()
        self.config = config
        self.test_case_manager = test_case_manager
        self.backup_repo = backup_repo
        self.checkpoint_repo = checkpoint_repo
        self.manifest_repo = manifest_repo
        self.release_repo = release_repo

    def evaluate(
        self,
        *,
        version: str | None = None,
        persist: bool = True,
    ) -> ReleaseEvaluation:
        """Evaluate all configured release criteria against actual workspace data."""
        cfg = self.config.release
        summary = self.test_case_manager.get_summary()
        all_cases = self.test_case_manager.list_cases()
        criteria: list[CriterionResult] = []

        # 1. Minimum test cases
        criteria.append(
            CriterionResult(
                criterion_id="min_test_cases",
                name="Minimum registered test cases",
                status=(
                    CriterionStatus.PASSED
                    if summary.total >= cfg.min_test_cases
                    else CriterionStatus.FAILED
                ),
                blocking=True,
                message=(
                    f"{summary.total} test case(s) registered (minimum: {cfg.min_test_cases})."
                ),
                actual_value=summary.total,
                threshold=cfg.min_test_cases,
            )
        )

        # 2. Failed critical tests
        failed_critical = sum(
            1
            for case in all_cases
            if case.status == TestStatus.FAILED and case.priority == TestPriority.CRITICAL
        )
        criteria.append(
            CriterionResult(
                criterion_id="no_failed_critical",
                name="No failed critical test cases",
                status=(
                    CriterionStatus.PASSED
                    if failed_critical == 0
                    else (
                        CriterionStatus.FAILED
                        if cfg.block_on_failed_critical
                        else CriterionStatus.WARNING
                    )
                ),
                blocking=cfg.block_on_failed_critical,
                message=(
                    "No failed critical test cases."
                    if failed_critical == 0
                    else f"{failed_critical} critical test case(s) are failing."
                ),
                actual_value=failed_critical,
                threshold=0,
            )
        )

        # 3. Failed tests (any priority)
        failed_total = summary.by_status.get(TestStatus.FAILED.value, 0)
        criteria.append(
            CriterionResult(
                criterion_id="no_failed_tests",
                name="No failed test cases",
                status=(
                    CriterionStatus.PASSED
                    if failed_total == 0
                    else (
                        CriterionStatus.FAILED
                        if cfg.block_on_failed_tests
                        else CriterionStatus.WARNING
                    )
                ),
                blocking=cfg.block_on_failed_tests,
                message=(
                    "No failed test cases."
                    if failed_total == 0
                    else f"{failed_total} test case(s) are currently failing."
                ),
                actual_value=failed_total,
                threshold=0,
            )
        )

        # 4. Pending ratio threshold (optional)
        if cfg.max_pending_ratio is not None:
            pending = summary.by_status.get(TestStatus.PENDING.value, 0)
            ratio = round(pending / summary.total, 4) if summary.total > 0 else 1.0
            criteria.append(
                CriterionResult(
                    criterion_id="max_pending_ratio",
                    name="Maximum pending test ratio",
                    status=(
                        CriterionStatus.PASSED
                        if ratio <= cfg.max_pending_ratio
                        else CriterionStatus.FAILED
                    ),
                    blocking=True,
                    message=f"Pending ratio is {ratio:.2%} (max: {cfg.max_pending_ratio:.2%}).",
                    actual_value=ratio,
                    threshold=cfg.max_pending_ratio,
                )
            )

        # 5. Pass rate threshold (optional)
        if cfg.min_pass_rate is not None:
            actual_rate = summary.pass_rate_percent
            passed = actual_rate is not None and actual_rate >= cfg.min_pass_rate
            criteria.append(
                CriterionResult(
                    criterion_id="min_pass_rate",
                    name="Minimum executed test pass rate",
                    status=CriterionStatus.PASSED if passed else CriterionStatus.FAILED,
                    blocking=True,
                    message=(
                        f"Pass rate is {actual_rate:.2f}% (min: {cfg.min_pass_rate:.2f}%)."
                        if actual_rate is not None
                        else f"No executed tests yet (min pass rate: {cfg.min_pass_rate:.2f}%)."
                    ),
                    actual_value=actual_rate,
                    threshold=cfg.min_pass_rate,
                )
            )

        # 6. Backup verification freshness
        latest_backup = self.backup_repo.get_latest()
        if latest_backup is None:
            bck_status = (
                CriterionStatus.FAILED if cfg.require_backup_verified else CriterionStatus.SKIPPED
            )
            bck_msg = "No backup verification recorded yet."
            bck_actual: str | None = None
        else:
            age_days = (
                utc_now() - parse_iso_datetime(latest_backup.verified_at)
            ).total_seconds() / 86400.0
            fresh = age_days <= self.config.backup.max_age_days
            if latest_backup.status == "passed" and fresh:
                bck_status = CriterionStatus.PASSED
                bck_msg = f"Latest backup verification passed ({age_days:.1f} days old)."
            elif cfg.require_backup_verified:
                bck_status = CriterionStatus.FAILED
                bck_msg = (
                    f"Latest backup status='{latest_backup.status}' ({age_days:.1f} days old; "
                    f"max {self.config.backup.max_age_days} days)."
                )
            else:
                bck_status = CriterionStatus.WARNING
                bck_msg = (
                    f"Latest backup status='{latest_backup.status}' ({age_days:.1f} days old)."
                )
            bck_actual = latest_backup.status

        criteria.append(
            CriterionResult(
                criterion_id="backup_verified",
                name="Recent passing backup verification",
                status=bck_status,
                blocking=cfg.require_backup_verified,
                message=bck_msg,
                actual_value=bck_actual,
                threshold=f"passed within {self.config.backup.max_age_days}d",
            )
        )

        # 7. Checkpoint recorded
        latest_checkpoint = self.checkpoint_repo.get_latest()
        if latest_checkpoint is not None:
            chk_status = CriterionStatus.PASSED
            chk_msg = f"Latest checkpoint: '{latest_checkpoint.label}'."
            chk_actual: str | None = latest_checkpoint.label
        elif cfg.require_checkpoint:
            chk_status = CriterionStatus.FAILED
            chk_msg = "No checkpoint has been created."
            chk_actual = None
        else:
            chk_status = CriterionStatus.SKIPPED
            chk_msg = "No checkpoint recorded (optional)."
            chk_actual = None

        criteria.append(
            CriterionResult(
                criterion_id="checkpoint_exists",
                name="Development checkpoint recorded",
                status=chk_status,
                blocking=cfg.require_checkpoint,
                message=chk_msg,
                actual_value=chk_actual,
                threshold="present",
            )
        )

        # 8. Integrity manifest recorded
        latest_manifest = self.manifest_repo.get_latest()
        if latest_manifest is not None:
            man_status = CriterionStatus.PASSED
            man_msg = f"Latest manifest: '{latest_manifest['name']}'."
            man_actual: str | None = str(latest_manifest["id"])
        elif cfg.require_integrity_manifest:
            man_status = CriterionStatus.FAILED
            man_msg = "No integrity manifest has been generated."
            man_actual = None
        else:
            man_status = CriterionStatus.SKIPPED
            man_msg = "No integrity manifest recorded (optional)."
            man_actual = None

        criteria.append(
            CriterionResult(
                criterion_id="integrity_manifest_present",
                name="Integrity manifest recorded",
                status=man_status,
                blocking=cfg.require_integrity_manifest,
                message=man_msg,
                actual_value=man_actual,
                threshold="present",
            )
        )

        # 9. Required files
        if cfg.required_files:
            missing_docs = [
                rel for rel in cfg.required_files if not (self.project_dir / rel).is_file()
            ]
            criteria.append(
                CriterionResult(
                    criterion_id="required_files",
                    name="Required project files present",
                    status=(CriterionStatus.PASSED if not missing_docs else CriterionStatus.FAILED),
                    blocking=True,
                    message=(
                        "All required files are present."
                        if not missing_docs
                        else f"Missing required file(s): {', '.join(missing_docs)}."
                    ),
                    actual_value=len(cfg.required_files) - len(missing_docs),
                    threshold=len(cfg.required_files),
                )
            )

        blockers_count = sum(
            1 for c in criteria if c.blocking and c.status == CriterionStatus.FAILED
        )
        warnings_count = sum(1 for c in criteria if c.status == CriterionStatus.WARNING)

        if blockers_count > 0:
            overall = "blocked"
        elif warnings_count > 0:
            overall = "ready_with_warnings"
        else:
            overall = "ready"

        evaluation = ReleaseEvaluation(
            id=f"rel-{uuid.uuid4().hex[:12]}",
            version=version or self.config.project.version,
            status=overall,
            blockers_count=blockers_count,
            warnings_count=warnings_count,
            criteria=criteria,
            evaluated_at=utc_now_iso(),
        )
        if persist:
            self.release_repo.save(evaluation)
        return evaluation

    def list_history(self, limit: int = 20) -> list[ReleaseEvaluation]:
        """Return recent release readiness evaluations."""
        return self.release_repo.list_history(limit=limit)
