"""File integrity manifest and diff models."""

from typing import Literal

from pydantic import BaseModel, Field


class ManifestEntry(BaseModel):
    """Single file record inside a SHA-256 manifest."""

    relative_path: str
    sha256: str
    size_bytes: int = Field(ge=0)
    mtime_utc: str


class IntegrityManifest(BaseModel):
    """Deterministic SHA-256 directory manifest."""

    schema_version: int = 1
    id: str
    name: str
    root_path: str
    algorithm: Literal["sha256"] = "sha256"
    exclude_patterns: list[str] = Field(default_factory=list)
    created_at: str
    file_count: int = Field(ge=0)
    total_bytes: int = Field(ge=0)
    entries: list[ManifestEntry] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class IntegrityDiff(BaseModel):
    """Comparison result between a manifest and filesystem (or two manifests)."""

    matched: list[str] = Field(default_factory=list)
    missing: list[str] = Field(default_factory=list)
    modified: list[str] = Field(default_factory=list)
    extra: list[str] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)

    @property
    def is_clean(self) -> bool:
        """Return True if no files are missing, modified, extra, or errored."""
        return not (self.missing or self.modified or self.extra or self.errors)


class IntegrityVerificationResult(BaseModel):
    """Outcome of verifying a directory against a SHA-256 manifest."""

    manifest_id: str
    manifest_name: str
    root_path: str
    status: Literal["passed", "failed"]
    diff: IntegrityDiff
    verified_at: str
