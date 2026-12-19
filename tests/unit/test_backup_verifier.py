"""Unit tests for Backup Verification service."""

import shutil
from pathlib import Path

import pytest

from nxgen_qa.core.errors import EntityNotFoundError
from nxgen_qa.models.backup import BackupVerificationRequest
from nxgen_qa.services.backup_verifier import BackupVerifier
from nxgen_qa.services.integrity_manager import IntegrityManager
from nxgen_qa.storage.database import Database
from nxgen_qa.storage.repositories import BackupRepository


def test_backup_verify_clean_and_corrupted(
    temp_workspace: Path, tmp_path: Path, initialized_db: Database
) -> None:
    src = temp_workspace / "src_app"
    backup = tmp_path / "backup_copy"
    shutil.copytree(src, backup)

    verifier = BackupVerifier(BackupRepository(initialized_db))
    ok = verifier.verify_backup(
        BackupVerificationRequest(source_path=str(src), backup_path=str(backup))
    )
    assert ok.status == "passed"
    assert ok.matched_count == 3

    # Corrupt 1 byte, delete 1 file, add 1 extra file
    (backup / "data.bin").write_bytes(b"\x00\x01\x02\x99")
    (backup / "empty.txt").unlink()
    (backup / "extra.log").write_text("extra", encoding="utf-8")

    bad = verifier.verify_backup(
        BackupVerificationRequest(source_path=str(src), backup_path=str(backup))
    )
    assert bad.status == "failed"
    assert "data.bin" in bad.mismatched_files
    assert "empty.txt" in bad.missing_files
    assert "extra.log" in bad.extra_files
    assert len(verifier.list_history()) == 2


def test_backup_verify_against_manifest_and_missing_dir(
    temp_workspace: Path, tmp_path: Path
) -> None:
    src = temp_workspace / "src_app"
    backup = tmp_path / "backup_manifest"
    shutil.copytree(src, backup)
    (backup / "allowed.tmp").write_text("ok", encoding="utf-8")

    int_mgr = IntegrityManager()
    manifest_path = tmp_path / "src.manifest.json"
    int_mgr.create_manifest(src, manifest_path)

    verifier = BackupVerifier(integrity_manager=int_mgr)
    res = verifier.verify_backup_against_manifest(manifest_path, backup, allow_extra=True)
    assert res.status == "passed"

    with pytest.raises(EntityNotFoundError):
        verifier.verify_backup(
            BackupVerificationRequest(source_path=str(tmp_path / "nope"), backup_path=str(backup))
        )
