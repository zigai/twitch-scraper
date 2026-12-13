import re
from datetime import UTC, datetime, timedelta, timezone

import pytest

from twitch_scraper.util import date_to_rfc3339

RFC3339_UTC_OR_OFFSET = re.compile(
    r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?(Z|[+-]\d{2}:\d{2})$"
)


@pytest.mark.parametrize(
    ("dt", "expected"),
    [
        (datetime(2024, 1, 2, 3, 4, 5), "2024-01-02T03:04:05Z"),  # noqa: DTZ001
        (datetime(2024, 1, 2, 3, 4, 5, tzinfo=UTC), "2024-01-02T03:04:05Z"),
        (
            datetime(2024, 1, 2, 5, 4, 5, tzinfo=timezone(timedelta(hours=2))),
            "2024-01-02T03:04:05Z",
        ),
        (
            datetime(2024, 1, 1, 22, 4, 5, tzinfo=timezone(timedelta(hours=-5))),
            "2024-01-02T03:04:05Z",
        ),
        (
            datetime(2024, 1, 2, 3, 4, 5, 123456, tzinfo=UTC),
            "2024-01-02T03:04:05.123456Z",
        ),
    ],
)
def test_date_to_rfc3339_emits_valid_utc_timestamp(dt: datetime, expected: str) -> None:
    result = date_to_rfc3339(dt)

    assert result == expected
    assert RFC3339_UTC_OR_OFFSET.match(result)
