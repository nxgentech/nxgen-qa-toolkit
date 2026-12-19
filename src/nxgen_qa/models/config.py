"""Configuration models for ``nxgen-qa.toml``."""

from typing import Literal

from pydantic import BaseModel, Field

from nxgen_qa.core.paths import DEFAULT_EXCLUDE_PATTERNS


class ProjectSettings(BaseModel):
    """Project-level metadata and workspace directory."""

    name: str = Field(default="My Project", min_length=1)
    version: str = Field(default="0.1.0", min_length=1)
    root: str = "."
    data_dir: str = ".nxgen-qa"


class DatabaseSettings(BaseModel):
    """SQLite database storage settings."""

    path: str = ".nxgen-qa/qa.db"


class IntegritySettings(BaseModel):
    """SHA-256 integrity manifest defaults."""

    algorithm: Literal["sha256"] = "sha256"
    chunk_size_bytes: int = Field(default=65_536, ge=1024, le=16_777_216)
    follow_symlinks: bool = False
    exclude: list[str] = Field(default_factory=lambda: list(DEFAULT_EXCLUDE_PATTERNS))


class BackupSettings(BaseModel):
    """Backup verification defaults."""

    verify_hashes: bool = True
    allow_extra: bool = False
    max_age_days: int = Field(default=7, ge=1)


class ReleaseSettings(BaseModel):
    """Configurable release readiness acceptance criteria."""

    min_test_cases: int = Field(default=1, ge=0)
    block_on_failed_critical: bool = True
    block_on_failed_tests: bool = False
    max_pending_ratio: float | None = Field(default=None, ge=0.0, le=1.0)
    min_pass_rate: float | None = Field(default=None, ge=0.0, le=100.0)
    require_backup_verified: bool = False
    require_checkpoint: bool = False
    require_integrity_manifest: bool = False
    required_files: list[str] = Field(
        default_factory=lambda: ["README.md", "LICENSE", "CHANGELOG.md"]
    )


class LoggingSettings(BaseModel):
    """Structured logging configuration."""

    level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    file_enabled: bool = True
    max_bytes: int = Field(default=5_242_880, ge=10_240)
    backup_count: int = Field(default=3, ge=1, le=20)


class ToolkitConfig(BaseModel):
    """Root configuration model matching ``nxgen-qa.toml``."""

    project: ProjectSettings = Field(default_factory=ProjectSettings)
    database: DatabaseSettings = Field(default_factory=DatabaseSettings)
    integrity: IntegritySettings = Field(default_factory=IntegritySettings)
    backup: BackupSettings = Field(default_factory=BackupSettings)
    release: ReleaseSettings = Field(default_factory=ReleaseSettings)
    logging: LoggingSettings = Field(default_factory=LoggingSettings)
