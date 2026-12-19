"""Unit tests for error hierarchy, logging, and timestamp utilities."""

from datetime import UTC, datetime
from pathlib import Path

from nxgen_qa.core.errors import (
    ConflictError,
    EntityNotFoundError,
    ExitCode,
    NxGenQAError,
    ValidationError,
)
from nxgen_qa.core.logging import configure_logging, get_logger, redact_sensitive
from nxgen_qa.core.time_utils import format_timestamp, parse_iso_datetime, utc_now_iso


def test_error_serialization() -> None:
    err = ConflictError("File exists", hint="Pass --overwrite")
    payload = err.to_dict()
    assert payload["error_code"] == "CONFLICT"
    assert payload["exit_code"] == int(ExitCode.CONFLICT)
    assert payload["hint"] == "Pass --overwrite"
    assert isinstance(EntityNotFoundError("missing"), NxGenQAError)
    assert ValidationError("bad").exit_code == ExitCode.USAGE_ERROR


def test_redact_sensitive_patterns() -> None:
    msg = "connecting with api_key=secret123 password:myPassword123 ok"
    redacted = redact_sensitive(msg)
    assert "secret123" not in redacted
    assert "myPassword123" not in redacted
    assert "[REDACTED]" in redacted


def test_configure_logging_file_and_json_mode(tmp_path: Path) -> None:
    log_file = tmp_path / "logs" / "qa.log"
    configure_logging("DEBUG", log_file=log_file, json_mode=True)
    log = get_logger("test_unit")
    log.info("token=abc123 started")
    log.warning("warning line")
    content = log_file.read_text(encoding="utf-8")
    assert "abc123" not in content
    assert "[REDACTED]" in content
    assert "warning line" in content

    # Quiet mode cleanly removes console handler
    configure_logging("INFO", quiet=True)
    assert get_logger().handlers == []


def test_time_utils_roundtrip() -> None:
    iso = utc_now_iso()
    assert iso.endswith("Z")
    parsed = parse_iso_datetime(iso)
    assert parsed.tzinfo == UTC
    assert format_timestamp(None) == "N/A"
    assert format_timestamp(datetime(2026, 1, 1, 12, 0, 0)).endswith("Z")
