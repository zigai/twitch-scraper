import json
import re
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path

import pytest

from twitch_scraper.client import TwitchApiClient

RFC3339_UTC_OR_OFFSET = re.compile(
    r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?(Z|[+-]\d{2}:\d{2})$"
)


@pytest.mark.parametrize(
    "payload",
    [
        b"",
        b'{"game_id": {',
        b"\xff\xfe{}",
        b"[]",
    ],
)
def test_client_startup_handles_unreadable_or_corrupt_cache(tmp_path: Path, payload: bytes) -> None:
    cache_path = tmp_path / "cache.json"
    cache_path.write_bytes(payload)

    client = TwitchApiClient("cid", "tok", cache_path=str(cache_path))

    assert client.cache == {"game_id": {}, "users": {}, "clips": {}}


def test_get_game_id_persists_cache_with_missing_parent_dirs_and_reuses_it(
    tmp_path: Path,
) -> None:
    cache_path = tmp_path / "nested" / "dir" / "cache.json"
    calls = 0

    def fake_get(url: str, params: dict[str, object]) -> dict[str, object]:
        nonlocal calls
        calls += 1

        return {"data": [{"id": "42", "name": params["name"]}]}

    first = TwitchApiClient("cid", "tok", cache_path=str(cache_path))
    first.get = fake_get  # type: ignore[method-assign]

    assert first.get_game_id("Chess") == "42"
    assert calls == 1
    assert cache_path.is_file()
    assert json.loads(cache_path.read_text(encoding="utf-8"))["game_id"] == {"Chess": "42"}

    second = TwitchApiClient("cid", "tok", cache_path=str(cache_path))
    second.get = fake_get  # type: ignore[method-assign]

    assert second.get_game_id("Chess") == "42"
    assert calls == 1


def test_get_clips_formats_aware_datetimes_as_valid_rfc3339(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = TwitchApiClient("cid", "tok")
    seen_params: dict[str, object] = {}

    def fake_get(url: str, params: dict[str, object]) -> dict[str, object]:
        seen_params.update(params)
        return {"data": []}

    monkeypatch.setattr(client, "get", fake_get)

    started = datetime(2024, 1, 2, 3, 4, 5, tzinfo=UTC)
    ended = datetime(2024, 1, 2, 6, 4, 5, tzinfo=timezone(timedelta(hours=2)))
    client.get_clips(started_at=started, ended_at=ended)

    assert seen_params["started_at"] == "2024-01-02T03:04:05Z"
    assert seen_params["ended_at"] == "2024-01-02T04:04:05Z"
    assert RFC3339_UTC_OR_OFFSET.match(str(seen_params["started_at"]))
    assert RFC3339_UTC_OR_OFFSET.match(str(seen_params["ended_at"]))
