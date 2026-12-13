from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from stdl.dt import date_fmt, datetime, parse_datetime_str
from stdl.net import download
from stdl.st import sf

MAX_FILENAME_BYTES = 255


@dataclass(order=True)
class TwitchClip:
    view_count: int
    clip_id: str
    duration: float
    streamer: str
    language: str
    title: str
    created_at: datetime
    url: str
    thumbnail_url: str
    game_id: int | None = None
    creator_name: str | None = None
    embed_url: str | None = None
    video_id: int | None = None

    @property
    def file_url(self) -> str:
        """Get the clip url from the thumbnail url."""
        p = r"-preview-[\d]+x[\d]+\.[\w]+"
        s = re.split(p, self.thumbnail_url)

        return s[0] + ".mp4"

    def download(
        self, directory: str, maxsize: int | str | None = None, progressbar: bool = False
    ) -> str:
        """Download the clip to `directory` and return the saved path."""
        target_dir = Path(directory)
        target_dir.mkdir(parents=True, exist_ok=True)
        path = str(target_dir / self._get_filename())
        r = download(
            url=self.file_url,
            path=path,
            overwrite=True,
            progressbar=progressbar,
            maxsize=maxsize,
        )

        return r[0]

    @staticmethod
    def from_json(data: dict[str, Any]) -> TwitchClip:
        """TwitchClip from a json object returned by the Twitch Helix API."""
        return TwitchClip(
            clip_id=data["id"],
            url=data["url"],
            embed_url=data["embed_url"],
            streamer=data["broadcaster_name"],
            creator_name=data["creator_name"],
            video_id=data["video_id"],
            game_id=data["game_id"],
            language=data["language"],
            title=data["title"],
            view_count=data["view_count"],
            created_at=parse_datetime_str(data["created_at"]),
            thumbnail_url=data["thumbnail_url"],
            duration=data["duration"],
        )

    def _get_filename(self) -> str:
        dt = date_fmt(self.created_at.date())
        streamer = _sanitize_filename_part(self.streamer)
        language = _sanitize_filename_part(self.language)
        title = _sanitize_filename_part(self.title.replace(".", "_").replace(" ", "_").strip())
        # game_id.streamer.view_count.duration.title.date.language.mp4
        prefix = f"{self.game_id}.{streamer}{self.view_count}.{int(self.duration)}."
        suffix = f".{dt}.{language}.mp4"
        max_title_bytes = (
            MAX_FILENAME_BYTES - len(prefix.encode("utf-8")) - len(suffix.encode("utf-8"))
        )
        if max_title_bytes >= 0:
            title = _truncate_utf8(title, max_title_bytes)
            return f"{prefix}{title}{suffix}"

        ext = ".mp4"
        stem = _truncate_utf8(
            f"{prefix}{suffix[: -len(ext)]}",
            MAX_FILENAME_BYTES - len(ext.encode("utf-8")),
        )
        return f"{stem}{ext}"


def _sanitize_filename_part(value: str) -> str:
    cleaned = "".join(
        "_" if ch in {"/", "\\"} else ch for ch in value if unicodedata.category(ch) != "Cc"
    )
    return sf.filename(cleaned)


def _truncate_utf8(text: str, max_bytes: int) -> str:
    if max_bytes <= 0:
        return ""

    encoded = text.encode("utf-8")
    if len(encoded) <= max_bytes:
        return text

    return encoded[:max_bytes].decode("utf-8", errors="ignore")
