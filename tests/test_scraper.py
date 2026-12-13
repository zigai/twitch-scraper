import json
from datetime import UTC, datetime
from pathlib import Path

import pytest

import twitch_scraper.clip as clip_module
from twitch_scraper.scraper import TwitchScraper
from twitch_scraper.user import TwitchUser


def test_profiles_creates_missing_save_dir_and_writes_json(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    save_dir = tmp_path / "nested" / "profiles"
    scraper = TwitchScraper(
        save_dir=str(save_dir),
        client_id="cid",
        bearer="tok",
        verbose=False,
        delay=0,
    )

    def fake_get_user(user_id: str | None = None, username: str | None = None) -> TwitchUser:
        return TwitchUser(
            user_id="1",
            username=username or "alice",
            display_name="Alice",
            broadcaster_type="partner",
            view_count=100,
            description="bio",
            created_at=datetime(2020, 1, 1, tzinfo=UTC),
        )

    monkeypatch.setattr(scraper, "get_user", fake_get_user)

    scraper.profiles(["alice"])

    files = list(save_dir.iterdir())
    assert len(files) == 1
    payload = json.loads(files[0].read_text(encoding="utf-8"))
    assert len(payload) == 1
    assert payload[0]["username"] == "alice"


def test_clips_creates_missing_save_dir_downloads_clip_and_persists_cache(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    save_dir = tmp_path / "nested" / "clips"
    cache_path = tmp_path / "cache_dir" / "cache.json"
    scraper = TwitchScraper(
        save_dir=str(save_dir),
        client_id="cid",
        bearer="tok",
        cache=str(cache_path),
        verbose=False,
        delay=0,
    )
    api_calls: list[tuple[str, dict[str, object]]] = []

    def fake_get(url: str, params: dict[str, object]) -> dict[str, object]:
        api_calls.append((url, params))

        if url == "games":
            return {"data": [{"id": "42", "name": params["name"]}]}

        return {
            "data": [
                {
                    "id": "clip-1",
                    "url": "https://clips.twitch.tv/clip-1",
                    "embed_url": "https://clips.twitch.tv/embed?clip=clip-1",
                    "broadcaster_name": "streamer",
                    "creator_name": "creator",
                    "video_id": "99",
                    "game_id": 42,
                    "language": "en",
                    "title": "1v1 /ranked push",
                    "view_count": 10,
                    "created_at": "2024-01-02T03:04:05Z",
                    "thumbnail_url": "https://clips-media-assets2.twitch.tv/clip-preview-640x360.jpg",
                    "duration": 15.0,
                }
            ]
        }

    def fake_download(
        url: str,
        path: str,
        *,
        overwrite: bool = False,
        progressbar: bool = False,
        maxsize: int | str | None = None,
    ) -> tuple[str, object]:
        dest = Path(path)
        dest.write_bytes(b"video")
        return (str(dest), object())

    monkeypatch.setattr(scraper, "get", fake_get)
    monkeypatch.setattr(clip_module, "download", fake_download)

    scraper.clips(game="Chess")

    saved_files = list(save_dir.iterdir())
    assert len(saved_files) == 1
    assert "/" not in saved_files[0].name
    assert saved_files[0].read_bytes() == b"video"
    assert cache_path.is_file()
    assert json.loads(cache_path.read_text(encoding="utf-8"))["game_id"] == {"Chess": "42"}

    # A second scraper instance reuses the persisted game_id without querying Helix games.
    second = TwitchScraper(
        save_dir=str(save_dir),
        client_id="cid",
        bearer="tok",
        cache=str(cache_path),
        verbose=False,
        delay=0,
    )
    second_calls: list[str] = []

    def fake_get_second(url: str, params: dict[str, object]) -> dict[str, object]:
        second_calls.append(url)
        return {"data": []}

    monkeypatch.setattr(second, "get", fake_get_second)
    second.clips(game="Chess")

    assert second_calls == ["clips"]
