import unittest
from unittest.mock import Mock, patch

from app.ingestion.transcript import (
    TranscriptFetchError,
    extract_video_id,
    fetch_transcript,
)
from youtube_transcript_api import TranscriptsDisabled


VIDEO_ID = "abcDE_123-x"


class ExtractVideoIdTests(unittest.TestCase):
    def test_extracts_supported_youtube_url_formats(self) -> None:
        urls = [
            f"https://youtu.be/{VIDEO_ID}",
            f"https://www.youtube.com/watch?v={VIDEO_ID}&t=30",
            f"https://youtube.com/shorts/{VIDEO_ID}",
            f"https://www.youtube.com/embed/{VIDEO_ID}",
        ]

        for url in urls:
            with self.subTest(url=url):
                self.assertEqual(extract_video_id(url), VIDEO_ID)

    def test_rejects_non_youtube_hosts_and_invalid_ids(self) -> None:
        with self.assertRaisesRegex(ValueError, "valid YouTube"):
            extract_video_id(f"https://youtube.com.evil.test/watch?v={VIDEO_ID}")

        with self.assertRaisesRegex(ValueError, "valid YouTube video ID"):
            extract_video_id("https://youtu.be/too-short")


class FetchTranscriptTests(unittest.TestCase):
    @patch("app.ingestion.transcript.YouTubeTranscriptApi")
    def test_returns_snippets_with_timestamps(self, api_class: Mock) -> None:
        api_class.return_value.fetch.return_value = [
            Mock(text="Hello there", start=1.5, duration=2.0)
        ]

        segments = fetch_transcript(VIDEO_ID)

        self.assertEqual(segments[0].text, "Hello there")
        self.assertEqual(segments[0].start, 1.5)
        self.assertEqual(segments[0].duration, 2.0)
        api_class.return_value.fetch.assert_called_once_with(VIDEO_ID)

    @patch("app.ingestion.transcript.YouTubeTranscriptApi")
    def test_explains_disabled_captions(self, api_class: Mock) -> None:
        api_class.return_value.fetch.side_effect = TranscriptsDisabled(VIDEO_ID)

        with self.assertRaisesRegex(TranscriptFetchError, "Captions are disabled"):
            fetch_transcript(VIDEO_ID)


if __name__ == "__main__":
    unittest.main()
