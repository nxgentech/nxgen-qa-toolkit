"""Unit tests for File Integrity Manager."""

from pathlib import Path

import pytest

from nxgen_qa.core.errors import ConflictError, EntityNotFoundError, IntegrityError
from nxgen_qa.services.integrity_manager import IntegrityManager
from nxgen_qa.storage.database import Database
from nxgen_qa.storage.repositories import ManifestRepository


def test_create_verify_and_detect_drift(temp_workspace: Path, initialized_db: Database) -> None:
    mgr = IntegrityManager(ManifestRepository(initialized_db))
    manifest_path = temp_workspace / "manifest.json"
    manifest = mgr.create_manifest(temp_workspace, manifest_path, name="baseline")
    assert manifest.file_count >= 5

    # Non-destructive conflict check
    with pytest.raises(ConflictError):
        mgr.create_manifest(temp_workspace, manifest_path)

    # Clean verification (manifest file inside root is self-excluded)
    clean = mgr.verify_manifest(manifest_path)
    assert clean.status == "passed"
    assert clean.diff.is_clean

    # Introduce drift: modify, delete, add
    (temp_workspace / "src_app" / "hello.py").write_text("print('changed')\n", encoding="utf-8")
    (temp_workspace / "src_app" / "empty.txt").unlink()
    (temp_workspace / "extra.txt").write_text("unexpected", encoding="utf-8")

    drifted = mgr.verify_manifest(manifest_path)
    assert drifted.status == "failed"
    assert "src_app/hello.py" in drifted.diff.modified
    assert "src_app/empty.txt" in drifted.diff.missing
    assert "extra.txt" in drifted.diff.extra

    # Diff two manifests
    second_manifest = temp_workspace / "manifest2.json"
    mgr.create_manifest(temp_workspace, second_manifest, name="after")
    diff = mgr.diff_manifests(manifest_path, second_manifest)
    assert "src_app/hello.py" in diff.modified
    assert "src_app/empty.txt" in diff.missing
    assert "extra.txt" in diff.extra


def test_invalid_or_missing_manifest(tmp_path: Path) -> None:
    mgr = IntegrityManager()
    with pytest.raises(EntityNotFoundError):
        mgr.load_manifest(tmp_path / "missing.json")
    bad = tmp_path / "bad.json"
    bad.write_text("{not valid", encoding="utf-8")
    with pytest.raises(IntegrityError):
        mgr.load_manifest(bad)
