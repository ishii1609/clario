import json
import math
import re
import time
from dataclasses import dataclass
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, quote, urlencode, urlsplit
from urllib.request import Request, urlopen

from app import config


VIDEO_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{11}$")
SHORT_LINK_HOSTS = {"youtu.be", "www.youtu.be"}
YOUTUBE_HOSTS = {
    "youtube.com",
    "www.youtube.com",
    "m.youtube.com",
    "music.youtube.com",
    "youtube-nocookie.com",
    "www.youtube-nocookie.com",
}
SUPADATA_API_BASE_URL = "https://api.supadata.ai/v1"
SUPADATA_REQUEST_TIMEOUT_SECONDS = 30
SUPADATA_JOB_TIMEOUT_SECONDS = 120


@dataclass(frozen=True)
class TranscriptSegment:
    text: str
    start: float
    duration: float


class TranscriptFetchError(Exception):
    """A user-readable error raised when a transcript cannot be fetched."""


class SupadataApiKeyMissingError(TranscriptFetchError):
    pass


class CaptionsUnavailableError(TranscriptFetchError):
    pass


class VideoUnavailableError(TranscriptFetchError):
    pass


class TranscriptRateLimitError(TranscriptFetchError):
    pass


def extract_video_id(url: str) -> str:
    """Extract a YouTube video ID from a watch, short, Shorts, or embed URL."""
    try:
        parsed_url = urlsplit(url.strip())
        hostname = parsed_url.hostname
    except ValueError as error:
        raise ValueError("Enter a valid YouTube URL.") from error

    if parsed_url.scheme not in {"http", "https"} or not hostname:
        raise ValueError("Enter a valid YouTube URL.")

    video_id = ""
    path_parts = [part for part in parsed_url.path.split("/") if part]
    if hostname in SHORT_LINK_HOSTS and path_parts:
        video_id = path_parts[0]
    elif hostname in YOUTUBE_HOSTS:
        if parsed_url.path.rstrip("/") == "/watch":
            video_ids = parse_qs(parsed_url.query).get("v", [])
            if video_ids:
                video_id = video_ids[0]
        elif len(path_parts) >= 2 and path_parts[0] in {"shorts", "embed"}:
            video_id = path_parts[1]

    if not VIDEO_ID_PATTERN.fullmatch(video_id):
        raise ValueError("The URL does not contain a valid YouTube video ID.")

    return video_id


def _request_supadata(
    path: str,
    params: dict[str, str] | None = None,
    timeout_seconds: float = SUPADATA_REQUEST_TIMEOUT_SECONDS,
) -> dict[str, Any]:
    api_key = config.SUPADATA_API_KEY
    if not api_key:
        raise SupadataApiKeyMissingError(
            "SUPADATA_API_KEY is not configured."
        )

    url = f"{SUPADATA_API_BASE_URL}{path}"
    if params:
        url = f"{url}?{urlencode(params)}"
    request = Request(url, headers={"x-api-key": api_key})

    try:
        with urlopen(request, timeout=timeout_seconds) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        if error.code in {403, 404}:
            raise VideoUnavailableError(
                "This video is private, restricted, unavailable, or could not be found."
            ) from error
        if error.code == 429:
            raise TranscriptRateLimitError(
                "Supadata rate limit reached. Please try again later."
            ) from error
        if error.code == 401:
            raise TranscriptFetchError(
                "Supadata rejected the API key or cannot access this video."
            ) from error
        raise TranscriptFetchError(
            f"Supadata transcript request failed (HTTP {error.code})."
        ) from error
    except URLError as error:
        raise TranscriptFetchError(
            "Could not connect to Supadata to retrieve the transcript."
        ) from error
    except (TimeoutError, OSError) as error:
        raise TranscriptFetchError(
            "The Supadata transcript request timed out or failed."
        ) from error
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise TranscriptFetchError(
            "Supadata returned an invalid transcript response."
        ) from error

    if not isinstance(payload, dict):
        raise TranscriptFetchError("Supadata returned an invalid transcript response.")
    if payload.get("error") == "transcript-unavailable":
        raise CaptionsUnavailableError(
            "No existing transcript is available for this video."
        )
    if payload.get("error"):
        raise TranscriptFetchError(
            f"Supadata could not retrieve the transcript ({payload['error']})."
        )
    return payload


def _get_transcript_response(video_id: str) -> dict[str, Any]:
    response = _request_supadata(
        "/transcript",
        {
            "url": f"https://www.youtube.com/watch?v={video_id}",
            "lang": "en",
            "mode": "native",
        },
    )
    job_id = response.get("jobId")
    if job_id is None:
        return response
    if not isinstance(job_id, str) or not job_id:
        raise TranscriptFetchError("Supadata returned an invalid transcript job ID.")

    deadline = time.monotonic() + SUPADATA_JOB_TIMEOUT_SECONDS
    while True:
        remaining_seconds = deadline - time.monotonic()
        if remaining_seconds <= 0:
            raise TranscriptFetchError("The Supadata transcript request timed out.")
        time.sleep(min(1, remaining_seconds))
        remaining_seconds = deadline - time.monotonic()
        if remaining_seconds <= 0:
            raise TranscriptFetchError("The Supadata transcript request timed out.")
        job = _request_supadata(
            f"/transcript/{quote(job_id, safe='')}",
            timeout_seconds=min(SUPADATA_REQUEST_TIMEOUT_SECONDS, remaining_seconds),
        )
        job_status = job.get("status")
        if job_status == "completed":
            return job
        if job_status == "failed":
            raise TranscriptFetchError(
                "Supadata could not complete the transcript request."
            )
        if job_status not in {"queued", "active"}:
            raise TranscriptFetchError(
                "Supadata returned an invalid transcript job status."
            )


def _parse_segments(response: dict[str, Any]) -> list[TranscriptSegment]:
    if response.get("lang") != "en":
        raise CaptionsUnavailableError(
            "No English transcript is available for this video."
        )

    content = response.get("content")
    if not isinstance(content, list):
        raise TranscriptFetchError(
            "Supadata returned transcript text without timestamped segments."
        )
    if not content:
        raise TranscriptFetchError("The video has no transcript segments.")

    segments: list[TranscriptSegment] = []
    for item in content:
        if not isinstance(item, dict):
            raise TranscriptFetchError("Supadata returned an invalid transcript segment.")
        text = item.get("text")
        offset = item.get("offset")
        duration = item.get("duration")
        if (
            not isinstance(text, str)
            or isinstance(offset, bool)
            or not isinstance(offset, (int, float))
            or isinstance(duration, bool)
            or not isinstance(duration, (int, float))
            or not math.isfinite(offset)
            or not math.isfinite(duration)
            or offset < 0
            or duration < 0
        ):
            raise TranscriptFetchError("Supadata returned an invalid transcript segment.")

        segments.append(
            TranscriptSegment(
                text=text,
                start=offset / 1000,
                duration=duration / 1000,
            )
        )
    return segments


def fetch_transcript(video_id: str) -> list[TranscriptSegment]:
    """Fetch existing English captions and convert their timestamps to seconds."""
    if not VIDEO_ID_PATTERN.fullmatch(video_id):
        raise ValueError("A valid YouTube video ID is required.")

    return _parse_segments(_get_transcript_response(video_id))
