from datetime import UTC, datetime
from pathlib import Path

import pytest

import twitch_scraper.clip as clip_module
from twitch_scraper.clip import TwitchClip


def _make_clip(**overrides: object) -> TwitchClip:
    defaults: dict[str, object] = {
        "view_count": 10,
        "clip_id": "clip-1",
        "duration": 12.7,
        "streamer": "streamer",
        "language": "en",
        "title": "Normal title",
        "created_at": datetime(2024, 1, 2, tzinfo=UTC),
        "url": "https://clips.twitch.tv/clip-1",
        "thumbnail_url": "https://clips-media-assets2.twitch.tv/clip-preview-640x360.jpg",
        "game_id": 123,
    }
    defaults.update(overrides)
    return TwitchClip(**defaults)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("title", "streamer", "language"),
    [
        ("1v1 /ranked push", "streamer", "en"),
        ("win\\loss", "streamer", "en"),
        ("bad\x00title\nwith\tcontrols", "stream/er", "e\\n\x00"),
    ],
)
def test_get_filename_removes_separators_and_control_characters(
    title: str, streamer: str, language: str
) -> None:
    clip = _make_clip(title=title, streamer=streamer, language=language)

    filename = clip._get_filename()

    assert "/" not in filename
    assert "\\" not in filename
    assert all(ord(ch) >= 32 and ord(ch) != 127 for ch in filename)
    assert filename.endswith(".mp4")
    assert len(filename.encode("utf-8")) <= 255


@pytest.mark.parametrize(
    ("title", "streamer", "language"),
    [
        ("é" * 200, "streamer", "en"),
        ("😀" * 100, "streamer", "en"),
        ("title", "é" * 150, "😀" * 50),
    ],
)
def test_get_filename_caps_utf8_byte_length_and_preserves_extension(
    title: str, streamer: str, language: str
) -> None:
    clip = _make_clip(title=title, streamer=streamer, language=language)

    filename = clip._get_filename()
    encoded = filename.encode("utf-8")

    assert len(encoded) <= 255
    assert encoded.decode("utf-8") == filename
    assert filename.endswith(".mp4")


def test_download_creates_missing_parent_directories_and_writes_single_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    target_dir = tmp_path / "nested" / "clips"
    clip = _make_clip(title="1v1 /ranked push")

    def fake_download(
        url: str,
        path: str,
        *,
        overwrite: bool = False,
        progressbar: bool = False,
        maxsize: int | str | None = None,
    ) -> tuple[str, object]:
        dest = Path(path)
        dest.write_bytes(b"mp4-bytes")
        return (str(dest), object())

    monkeypatch.setattr(clip_module, "download", fake_download)

    saved = Path(clip.download(str(target_dir)))

    assert target_dir.is_dir()
    assert saved.parent == target_dir
    assert saved.read_bytes() == b"mp4-bytes"
