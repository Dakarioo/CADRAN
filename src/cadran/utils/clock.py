"""Time helpers. Every timestamp in CADRAN is timezone-aware and expressed in UTC."""

from collections.abc import Callable
from datetime import UTC, datetime

Clock = Callable[[], datetime]


def utc_now() -> datetime:
    return datetime.now(UTC)


def ensure_utc(value: datetime) -> datetime:
    """Convert to UTC and refuse naive datetimes instead of guessing their timezone."""
    if value.tzinfo is None:
        raise ValueError("naive datetime: an explicit timezone is required")
    return value.astimezone(UTC)
