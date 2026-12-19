"""Unit tests for Checkpoint Manager."""

from pathlib import Path

import pytest

from nxgen_qa.core.errors import CheckpointError, ConflictError
from nxgen_qa.services.checkpoint_manager import CheckpointManager
from nxgen_qa.services.integrity_manager import IntegrityManager
from nxgen_qa.storage.database import Database
from nxgen_qa.storage.repositories import CheckpointRepository, ManifestRepository


def test_checkpoint_lifecycle_and_diff(temp_workspace: Path, initialized_db: Database) -> None:
    chk_mgr = CheckpointManager(
        CheckpointRepository(initialized_db),
        IntegrityManager(ManifestRepository(initialized_db)),
        temp_workspace / ".nxgen-qa" / "checkpoints",
        db_path=initialized_db.db_path,
    )
    chk1 = chk_mgr.create_checkpoint(
        "cp-1", temp_workspace, description="Initial", include_db_copy=True
    )
    assert chk1.db_snapshot_path is not None
    assert Path(chk1.db_snapshot_path).is_file()

    with pytest.raises(CheckpointError):
        chk_mgr.create_checkpoint("   ", temp_workspace)
    with pytest.raises(ConflictError):
        chk_mgr.create_checkpoint("cp-1", temp_workspace)

    assert chk_mgr.verify_checkpoint("cp-1").integrity_result.status == "passed"
    assert len(chk_mgr.list_checkpoints()) == 1
    assert chk_mgr.get_checkpoint(chk1.id).label == "cp-1"

    (temp_workspace / "src_app" / "hello.py").write_text("print('v2')\n", encoding="utf-8")
    assert chk_mgr.verify_checkpoint("cp-1").integrity_result.status == "failed"

    chk_mgr.create_checkpoint("cp-2", temp_workspace, description="Modified")
    diff = chk_mgr.diff_checkpoints("cp-1", "cp-2")
    assert "src_app/hello.py" in diff.modified
