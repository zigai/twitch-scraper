from __future__ import annotations

from datetime import UTC, datetime
from typing import TypeAlias

JsonValue: TypeAlias = bool | int | float | str | list["JsonValue"] | dict[str, "JsonValue"] | None


def date_to_rfc3339(date: datetime) -> str:
    """Convert a datetime to an RFC 3339 UTC timestamp string."""
    if date.tzinfo is not None and date.utcoffset() is not None:
        date = date.astimezone(UTC).replace(tzinfo=None)

    return date.isoformat() + "Z"
