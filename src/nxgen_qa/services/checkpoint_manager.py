"""Checkpoint Manager: create, list, verify, and diff named development checkpoints."""

import shutil
import subprocess
import uuid
from pathlib import Path

from nxgen_qa.core.errors import CheckpointError, ConflictError
from nxgen_qa.core.hashing import DEFAULT_CHUNK_SIZE
from nxgen_qa.core.time_utils import utc_now_iso
from nxgen_qa.models.checkpoint import Checkpoint, CheckpointVerificationResult
from nxgen_qa.models.integrity import IntegrityDiff
from nxgen_qa.services.integrity_manager import IntegrityManager
from nxgen_qa.storage.repositories import CheckpointRepository


def _detect_git_commit(root_path: Path) -> str | None:
    """Return the current HEAD commit hash if Git is installed and repo exists."""
    git_bin = shutil.which("git")
    if git_bin is None:
        return None
    try:
        completed = subprocess.run(
            [git_bin, "rev-parse", "HEAD"],
            cwd=str(root_path),
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        if completed.returncode == 0:
            commit = completed.stdout.strip()
            return commit or None
    except (OSError, subprocess.SubprocessError):
        return None
    return None


class CheckpointManager:
    """Service managing immutable development checkpoint manifests and metadata."""

    def __init__(
        self,
        checkpoint_repo: CheckpointRepository,
        integrity_manager: IntegrityManager,
        checkpoints_dir: Path,
        db_path: Path | None = None,
    ) -> None:
        self.checkpoint_repo = checkpoint_repo
        self.integrity_manager = integrity_manager
        self.checkpoints_dir = checkpoints_dir.resolve()
        self.db_path = db_path.resolve() if db_path is not None else None

    def create_checkpoint(
        self,
        label: str,
        root_path: Path,
        *,
        description: str = "",
        exclude_patterns: list[str] | None = None,
        chunk_size: int = DEFAULT_CHUNK_SIZE,
        follow_symlinks: bool = False,
        include_db_copy: bool = False,
    ) -> Checkpoint:
        """Create a named checkpoint with a SHA-256 manifest and optional DB copy."""
        clean_label = label.strip()
        if not clean_label:
            raise CheckpointError("Checkpoint label cannot be empty.")

        safe_slug = "".join(c if c.isalnum() or c in "-_." else "_" for c in clean_label)
        checkpoint_id = f"chk-{uuid.uuid4().hex[:10]}"
        manifest_path = self.checkpoints_dir / f"{checkpoint_id}-{safe_slug}.manifest.json"
        if manifest_path.exists():
            raise ConflictError(f"Checkpoint manifest already exists: {manifest_path}")

        manifest = self.integrity_manager.create_manifest(
            root_path,
            manifest_path,
            name=clean_label,
            exclude_patterns=exclude_patterns,
            chunk_size=chunk_size,
            follow_symlinks=follow_symlinks,
            overwrite=False,
            persist_metadata=True,
        )

        db_snapshot_path: str | None = None
        if include_db_copy and self.db_path is not None and self.db_path.is_file():
            snapshot_target = self.checkpoints_dir / f"{checkpoint_id}-{safe_slug}.db"
            self.checkpoints_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy2(self.db_path, snapshot_target)
            db_snapshot_path = str(snapshot_target)

        checkpoint = Checkpoint(
            id=checkpoint_id,
            label=clean_label,
            description=description,
            root_path=str(root_path.resolve()),
            manifest_path=str(manifest_path),
            db_snapshot_path=db_snapshot_path,
            git_commit=_detect_git_commit(root_path),
            file_count=manifest.file_count,
            total_bytes=manifest.total_bytes,
            created_at=utc_now_iso(),
        )
        return self.checkpoint_repo.insert(checkpoint)

    def list_checkpoints(self) -> list[Checkpoint]:
        """List all saved checkpoints (newest first)."""
        return self.checkpoint_repo.list_all()

    def get_checkpoint(self, identifier: str) -> Checkpoint:
        """Fetch a checkpoint by ID or unique label."""
        return self.checkpoint_repo.get(identifier)

    def verify_checkpoint(
        self,
        identifier: str,
        *,
        root_path: Path | None = None,
        check_extra: bool = True,
        chunk_size: int = DEFAULT_CHUNK_SIZE,
    ) -> CheckpointVerificationResult:
        """Verify workspace files against a saved checkpoint manifest."""
        checkpoint = self.checkpoint_repo.get(identifier)
        target_root = root_path if root_path is not None else Path(checkpoint.root_path)
        integrity_result = self.integrity_manager.verify_manifest(
            Path(checkpoint.manifest_path),
            root_path=target_root,
            check_extra=check_extra,
            chunk_size=chunk_size,
        )
        return CheckpointVerificationResult(
            checkpoint_id=checkpoint.id,
            label=checkpoint.label,
            integrity_result=integrity_result,
            verified_at=utc_now_iso(),
        )

    def diff_checkpoints(self, from_identifier: str, to_identifier: str) -> IntegrityDiff:
        """Compute file-level SHA-256 differences between two checkpoints."""
        base = self.checkpoint_repo.get(from_identifier)
        target = self.checkpoint_repo.get(to_identifier)
        return self.integrity_manager.diff_manifests(
            Path(base.manifest_path),
            Path(target.manifest_path),
        )
