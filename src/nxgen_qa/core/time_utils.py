"""UTC timestamp helpers."""

from datetime import UTC, datetime


def utc_now() -> datetime:
    """Return the current timezone-aware UTC datetime."""
    return datetime.now(tz=UTC)


def utc_now_iso() -> str:
    """Return the current UTC timestamp as an ISO-8601 string."""
    return utc_now().isoformat(timespec="seconds").replace("+00:00", "Z")


def format_timestamp(value: datetime | None) -> str:
    """Format a datetime as ISO-8601 UTC string, or ``'N/A'`` if missing."""
    if value is None:
        return "N/A"
    dt = value if value.tzinfo is not None else value.replace(tzinfo=UTC)
    return dt.astimezone(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")


def parse_iso_datetime(raw: str) -> datetime:
    """Parse an ISO-8601 timestamp string (supporting trailing ``Z``)."""
    normalized = raw[:-1] + "+00:00" if raw.endswith("Z") else raw
    parsed = datetime.fromisoformat(normalized)
    return parsed if parsed.tzinfo is not None else parsed.replace(tzinfo=UTC)
