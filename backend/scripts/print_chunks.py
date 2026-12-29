import argparse

from app.ingestion.chunker import chunk_transcript
from app.ingestion.transcript import (
    TranscriptFetchError,
    extract_video_id,
    fetch_transcript,
)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Fetch a YouTube transcript and print its timestamped chunks."
    )
    parser.add_argument("url", help="YouTube video URL")
    args = parser.parse_args()

    try:
        video_id = extract_video_id(args.url)
        segments = fetch_transcript(video_id)
        chunks = chunk_transcript(video_id, segments)
    except (TranscriptFetchError, ValueError) as error:
        parser.error(str(error))

    for chunk in chunks:
        print(
            f"Chunk {chunk.chunk_index} "
            f"({chunk.start_time:.1f}s - {chunk.end_time:.1f}s)"
        )
        print(chunk.text)
        print()


if __name__ == "__main__":
    main()
