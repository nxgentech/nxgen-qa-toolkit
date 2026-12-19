"""Backup Verification service: strictly read-only completeness & integrity checks."""

import time
import uuid
from pathlib import Path

from nxgen_qa.core.errors import EntityNotFoundError
from nxgen_qa.core.hashing import DEFAULT_CHUNK_SIZE, sha256_file
from nxgen_qa.core.paths import DEFAULT_EXCLUDE_PATTERNS, iter_project_files
from nxgen_qa.core.time_utils import utc_now_iso
from nxgen_qa.models.backup import BackupVerificationRequest, BackupVerificationResult
from nxgen_qa.services.integrity_manager import IntegrityManager
from nxgen_qa.storage.repositories import BackupRepository


class BackupVerifier:
    """Service validating backups against live source directories or saved manifests."""

    def __init__(
        self,
        backup_repo: BackupRepository | None = None,
        integrity_manager: IntegrityManager | None = None,
    ) -> None:
        self.backup_repo = backup_repo
        self.integrity_manager = integrity_manager or IntegrityManager()

    def verify_backup(
        self,
        request: BackupVerificationRequest,
        *,
        chunk_size: int = DEFAULT_CHUNK_SIZE,
        persist: bool = True,
    ) -> BackupVerificationResult:
        """Compare ``backup_path`` against ``source_path`` without modifying either."""
        start = time.monotonic()
        source_root = Path(request.source_path).resolve()
        backup_root = Path(request.backup_path).resolve()

        if not source_root.is_dir():
            raise EntityNotFoundError(f"Source directory not found: {source_root}")
        if not backup_root.is_dir():
            raise EntityNotFoundError(f"Backup directory not found: {backup_root}")

        patterns = (
            list(request.exclude_patterns)
            if request.exclude_patterns is not None
            else list(DEFAULT_EXCLUDE_PATTERNS)
        )
        source_files, src_warnings = iter_project_files(
            source_root,
            exclude_patterns=patterns,
            follow_symlinks=request.follow_symlinks,
        )
        backup_files, bck_warnings = iter_project_files(
            backup_root,
            exclude_patterns=patterns,
            follow_symlinks=request.follow_symlinks,
        )

        source_map = dict(source_files)
        backup_map = dict(backup_files)

        matched_count = 0
        missing_files: list[str] = []
        mismatched_files: list[str] = []
        extra_files: list[str] = []
        errors: list[str] = []

        for rel_posix, src_path in sorted(source_map.items()):
            bck_path = backup_map.get(rel_posix)
            if bck_path is None:
                missing_files.append(rel_posix)
                continue
            try:
                src_stat = src_path.stat()
                bck_stat = bck_path.stat()
                if src_stat.st_size != bck_stat.st_size:
                    mismatched_files.append(rel_posix)
                    continue
                if request.verify_hashes and sha256_file(src_path, chunk_size) != sha256_file(
                    bck_path, chunk_size
                ):
                    mismatched_files.append(rel_posix)
                    continue
                matched_count += 1
            except OSError as exc:
                errors.append(f"Error comparing {rel_posix}: {exc}")

        for rel_posix in sorted(backup_map.keys() - source_map.keys()):
            extra_files.append(rel_posix)

        has_failures = bool(
            missing_files or mismatched_files or errors or (extra_files and not request.allow_extra)
        )
        result = BackupVerificationResult(
            id=f"bck-{uuid.uuid4().hex[:12]}",
            source_path=str(source_root),
            backup_path=str(backup_root),
            status="failed" if has_failures else "passed",
            matched_count=matched_count,
            missing_files=missing_files,
            mismatched_files=mismatched_files,
            extra_files=extra_files,
            errors=errors,
            warnings=src_warnings + bck_warnings,
            verified_at=utc_now_iso(),
            duration_seconds=round(time.monotonic() - start, 4),
        )
        if persist and self.backup_repo is not None:
            self.backup_repo.save(result)
        return result

    def verify_backup_against_manifest(
        self,
        manifest_path: Path,
        backup_path: Path,
        *,
        allow_extra: bool = False,
        chunk_size: int = DEFAULT_CHUNK_SIZE,
        persist: bool = True,
    ) -> BackupVerificationResult:
        """Validate a backup directory against a previously generated manifest."""
        start = time.monotonic()
        verification = self.integrity_manager.verify_manifest(
            manifest_path,
            root_path=backup_path,
            check_extra=not allow_extra,
            chunk_size=chunk_size,
        )
        diff = verification.diff
        has_failures = bool(
            diff.missing or diff.modified or diff.errors or (diff.extra and not allow_extra)
        )
        result = BackupVerificationResult(
            id=f"bck-{uuid.uuid4().hex[:12]}",
            source_path=f"manifest:{manifest_path.resolve()}",
            backup_path=str(backup_path.resolve()),
            status="failed" if has_failures else "passed",
            matched_count=len(diff.matched),
            missing_files=diff.missing,
            mismatched_files=diff.modified,
            extra_files=diff.extra,
            errors=diff.errors,
            warnings=diff.warnings,
            verified_at=utc_now_iso(),
            duration_seconds=round(time.monotonic() - start, 4),
        )
        if persist and self.backup_repo is not None:
            self.backup_repo.save(result)
        return result

    def list_history(self, limit: int = 20) -> list[BackupVerificationResult]:
        """Return recent backup verification records."""
        if self.backup_repo is None:
            return []
        return self.backup_repo.list_history(limit=limit)
