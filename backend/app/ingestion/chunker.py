import math
from dataclasses import dataclass
from typing import Sequence

from app.ingestion.transcript import TranscriptSegment


@dataclass(frozen=True)
class TranscriptChunk:
    video_id: str
    chunk_index: int
    start_time: float
    end_time: float
    text: str


def chunk_transcript(
    video_id: str,
    segments: Sequence[TranscriptSegment],
    window_seconds: float = 50.0,
    max_words: int = 300,
    overlap_segments: int = 1,
) -> list[TranscriptChunk]:
    """Group nearby captions into roughly 50-second chunks with a small overlap."""
    if window_seconds <= 0:
        raise ValueError("window_seconds must be greater than zero.")
    if max_words <= 0:
        raise ValueError("max_words must be greater than zero.")
    if overlap_segments < 0:
        raise ValueError("overlap_segments cannot be negative.")

    cleaned_segments = [segment for segment in segments if segment.text.strip()]
    previous_start = -1.0
    for segment in cleaned_segments:
        if (
            not math.isfinite(segment.start)
            or not math.isfinite(segment.duration)
            or segment.start < 0
            or segment.duration < 0
        ):
            raise ValueError("Transcript timestamps must be finite and non-negative.")
        if segment.start < previous_start:
            raise ValueError("Transcript segments must be in chronological order.")
        previous_start = segment.start

    chunks: list[TranscriptChunk] = []
    start_index = 0

    while start_index < len(cleaned_segments):
        first_segment = cleaned_segments[start_index]
        group: list[TranscriptSegment] = []
        word_count = 0
        end_index = start_index

        while end_index < len(cleaned_segments):
            segment = cleaned_segments[end_index]
            segment_words = len(segment.text.split())
            elapsed = segment.start + segment.duration - first_segment.start

            if group and (
                elapsed > window_seconds or word_count + segment_words > max_words
            ):
                break

            group.append(segment)
            word_count += segment_words
            end_index += 1

            if elapsed >= window_seconds or word_count >= max_words:
                break

        last_segment = group[-1]
        chunks.append(
            TranscriptChunk(
                video_id=video_id,
                chunk_index=len(chunks),
                start_time=first_segment.start,
                end_time=last_segment.start + last_segment.duration,
                text=" ".join(segment.text.strip() for segment in group),
            )
        )

        if end_index == len(cleaned_segments):
            break

        start_index = max(start_index + 1, end_index - overlap_segments)

    return chunks 
