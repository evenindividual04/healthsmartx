"""Time utilities for consistent UTC timestamps."""

from datetime import datetime, timezone


def utc_now() -> datetime:
    """Get current UTC time as timezone-aware datetime."""
    return datetime.now(timezone.utc)


def to_iso_string(dt: datetime) -> str:
    """Convert datetime to ISO 8601 string format."""
    return dt.isoformat()


def is_expired(expires_at: datetime) -> bool:
    """Check if a timestamp is in the past."""
    return expires_at <= utc_now()
