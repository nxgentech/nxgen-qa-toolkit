"""Development checkpoint models."""

from pydantic import BaseModel, Field

from nxgen_qa.models.integrity import IntegrityVerificationResult


class Checkpoint(BaseModel):
    """Named immutable development checkpoint record."""

    id: str
    label: str
    description: str = ""
    root_path: str
    manifest_path: str
    db_snapshot_path: str | None = None
    git_commit: str | None = None
    file_count: int = Field(ge=0)
    total_bytes: int = Field(ge=0)
    created_at: str


class CheckpointVerificationResult(BaseModel):
    """Result of verifying a workspace against a saved checkpoint."""

    checkpoint_id: str
    label: str
    integrity_result: IntegrityVerificationResult
    verified_at: str
