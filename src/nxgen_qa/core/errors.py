"""Standardized exception hierarchy and CLI exit codes."""

from enum import IntEnum


class ExitCode(IntEnum):
    """Standardized process exit codes for NxGen QA Toolkit."""

    OK = 0
    ERROR = 1
    USAGE_ERROR = 2
    VERIFICATION_FAILED = 3
    RELEASE_BLOCKED = 4
    NOT_FOUND = 5
    CONFLICT = 6


class NxGenQAError(Exception):
    """Base exception for all expected toolkit errors."""

    default_code = "NXGEN_ERROR"
    default_exit_code = ExitCode.ERROR

    def __init__(
        self,
        message: str,
        *,
        error_code: str | None = None,
        exit_code: ExitCode | None = None,
        hint: str | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.error_code = error_code or self.default_code
        self.exit_code = exit_code if exit_code is not None else self.default_exit_code
        self.hint = hint

    def to_dict(self) -> dict[str, str | int | None]:
        """Serialize error details for structured JSON output."""
        return {
            "error_code": self.error_code,
            "message": self.message,
            "exit_code": int(self.exit_code),
            "hint": self.hint,
        }


class ConfigurationError(NxGenQAError):
    """Raised when configuration loading, parsing, or validation fails."""

    default_code = "CONFIG_ERROR"
    default_exit_code = ExitCode.USAGE_ERROR


class ValidationError(NxGenQAError):
    """Raised when user input or imported data fails validation."""

    default_code = "VALIDATION_ERROR"
    default_exit_code = ExitCode.USAGE_ERROR


class WorkspaceNotInitializedError(NxGenQAError):
    """Raised when a command requires an initialized ``.nxgen-qa`` workspace."""

    default_code = "WORKSPACE_NOT_INITIALIZED"
    default_exit_code = ExitCode.NOT_FOUND


class EntityNotFoundError(NxGenQAError):
    """Raised when a requested record, file, checkpoint, or manifest does not exist."""

    default_code = "NOT_FOUND"
    default_exit_code = ExitCode.NOT_FOUND


class ConflictError(NxGenQAError):
    """Raised when a non-destructive operation would overwrite existing data."""

    default_code = "CONFLICT"
    default_exit_code = ExitCode.CONFLICT


class IntegrityError(NxGenQAError):
    """Raised when manifest creation or SHA-256 verification fails."""

    default_code = "INTEGRITY_ERROR"
    default_exit_code = ExitCode.VERIFICATION_FAILED


class BackupVerificationError(NxGenQAError):
    """Raised when backup verification cannot proceed or detects invalid paths."""

    default_code = "BACKUP_VERIFICATION_ERROR"
    default_exit_code = ExitCode.VERIFICATION_FAILED


class CheckpointError(NxGenQAError):
    """Raised when checkpoint creation, loading, or verification fails."""

    default_code = "CHECKPOINT_ERROR"
    default_exit_code = ExitCode.VERIFICATION_FAILED


class ReleaseBlockedError(NxGenQAError):
    """Raised when release readiness evaluation reports blocking failures."""

    default_code = "RELEASE_BLOCKED"
    default_exit_code = ExitCode.RELEASE_BLOCKED


class StorageError(NxGenQAError):
    """Raised when SQLite persistence operations fail unexpectedly."""

    default_code = "STORAGE_ERROR"
    default_exit_code = ExitCode.ERROR
