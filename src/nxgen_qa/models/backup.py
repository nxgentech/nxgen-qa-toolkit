"""Backup verification models."""

from typing import Literal

from pydantic import BaseModel, Field


class BackupVerificationRequest(BaseModel):
    """Inputs for validating a backup directory against a source directory."""

    source_path: str
    backup_path: str
    exclude_patterns: list[str] | None = None
    verify_hashes: bool = True
    allow_extra: bool = False
    follow_symlinks: bool = False


class BackupVerificationResult(BaseModel):
    """Persisted outcome of a backup verification run."""

    id: str
    source_path: str
    backup_path: str
    status: Literal["passed", "failed"]
    matched_count: int = Field(ge=0)
    missing_files: list[str] = Field(default_factory=list)
    mismatched_files: list[str] = Field(default_factory=list)
    extra_files: list[str] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    verified_at: str
    duration_seconds: float = Field(default=0.0, ge=0.0)
