import re
from dataclasses import dataclass
from urllib.parse import parse_qs, urlsplit

from youtube_transcript_api import (
    CouldNotRetrieveTranscript,
    FetchedTranscript,
    NoTranscriptFound,
    RequestBlocked,
    TranscriptsDisabled,
    VideoUnavailable,
    VideoUnplayable,
    YouTubeTranscriptApi,
)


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


@dataclass(frozen=True)
class TranscriptSegment:
    text: str
    start: float
    duration: float


class TranscriptFetchError(Exception):
    """A user-readable error raised when YouTube captions cannot be fetched."""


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


def fetch_transcript(video_id: str) -> list[TranscriptSegment]:
    """Fetch English captions and keep each snippet's timestamp and duration."""
    if not VIDEO_ID_PATTERN.fullmatch(video_id):
        raise ValueError("A valid YouTube video ID is required.")

    try:
        fetched_transcript: FetchedTranscript = YouTubeTranscriptApi().fetch(video_id)
    except TranscriptsDisabled as error:
        raise CaptionsUnavailableError(
            "Captions are disabled for this video."
        ) from error
    except NoTranscriptFound as error:
        raise CaptionsUnavailableError(
            "No English transcript is available for this video."
        ) from error
    except (VideoUnavailable, VideoUnplayable) as error:
        raise VideoUnavailableError(
            "This video is private, unavailable, or cannot be played."
        ) from error
    except RequestBlocked as error:
        raise TranscriptRateLimitError(
            "YouTube blocked the transcript request. Try again later."
        ) from error
    except CouldNotRetrieveTranscript as error:
        raise TranscriptFetchError(
            f"Could not retrieve the video transcript: {error}"
        ) from error

    if not fetched_transcript:
        raise TranscriptFetchError("The video has no transcript segments.")

    return [
        TranscriptSegment(
            text=snippet.text,
            start=snippet.start,
            duration=snippet.duration,
        )
        for snippet in fetched_transcript
    ]
