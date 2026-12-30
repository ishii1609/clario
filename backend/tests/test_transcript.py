import io
import json
import unittest
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlsplit
from unittest.mock import MagicMock, Mock, patch

from app import config
from app.ingestion.transcript import (
    CaptionsUnavailableError,
    SupadataApiKeyMissingError,
    TranscriptFetchError,
    TranscriptRateLimitError,
    extract_video_id,
    fetch_transcript,
)


VIDEO_ID = "abcDE_123-x"


def _mock_response(payload: dict[str, object]) -> MagicMock:
    response = MagicMock()
    response.read.return_value = json.dumps(payload).encode("utf-8")
    return response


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
    @patch("app.ingestion.transcript.urlopen")
    @patch.object(config, "SUPADATA_API_KEY", "test-supadata-key")
    def test_returns_native_segments_with_timestamps(self, urlopen: Mock) -> None:
        urlopen.return_value.__enter__.return_value = _mock_response({
            "lang": "en",
            "content": [
                {"text": "Hello there", "offset": 1500, "duration": 2000, "lang": "en"}
            ],
        })

        segments = fetch_transcript(VIDEO_ID)

        self.assertEqual(segments[0].text, "Hello there")
        self.assertEqual(segments[0].start, 1.5)
        self.assertEqual(segments[0].duration, 2.0)
        request = urlopen.call_args.args[0]
        self.assertEqual(request.get_header("X-api-key"), "test-supadata-key")
        query = parse_qs(urlsplit(request.full_url).query)
        self.assertEqual(query["url"], [f"https://www.youtube.com/watch?v={VIDEO_ID}"])
        self.assertEqual(query["lang"], ["en"])
        self.assertEqual(query["mode"], ["native"])

    @patch.object(config, "SUPADATA_API_KEY", None)
    @patch("app.ingestion.transcript.urlopen")
    def test_requires_supadata_api_key(self, urlopen: Mock) -> None:
        with self.assertRaises(SupadataApiKeyMissingError):
            fetch_transcript(VIDEO_ID)
        urlopen.assert_not_called()

    @patch("app.ingestion.transcript.urlopen")
    @patch.object(config, "SUPADATA_API_KEY", "test-supadata-key")
    def test_explains_unavailable_native_transcript(self, urlopen: Mock) -> None:
        urlopen.return_value.__enter__.return_value = _mock_response({
            "error": "transcript-unavailable",
            "message": "No transcript available.",
        })

        with self.assertRaisesRegex(CaptionsUnavailableError, "No existing transcript"):
            fetch_transcript(VIDEO_ID)

    @patch("app.ingestion.transcript.urlopen")
    @patch.object(config, "SUPADATA_API_KEY", "test-supadata-key")
    def test_rejects_non_english_fallback(self, urlopen: Mock) -> None:
        urlopen.return_value.__enter__.return_value = _mock_response({
            "lang": "es",
            "content": [{"text": "Hola", "offset": 0, "duration": 1000}],
        })

        with self.assertRaisesRegex(CaptionsUnavailableError, "No English transcript"):
            fetch_transcript(VIDEO_ID)

    @patch("app.ingestion.transcript.urlopen")
    @patch.object(config, "SUPADATA_API_KEY", "test-supadata-key")
    def test_maps_supadata_rate_limit(self, urlopen: Mock) -> None:
        urlopen.side_effect = HTTPError(
            "https://api.supadata.ai/v1/transcript",
            429,
            "Rate limited",
            {},
            io.BytesIO(b""),
        )

        with self.assertRaisesRegex(TranscriptRateLimitError, "Supadata rate limit"):
            fetch_transcript(VIDEO_ID)

    @patch("app.ingestion.transcript.time.sleep")
    @patch("app.ingestion.transcript.urlopen")
    @patch.object(config, "SUPADATA_API_KEY", "test-supadata-key")
    def test_polls_async_job_result(
        self,
        urlopen: Mock,
        sleep: Mock,
    ) -> None:
        first_response = MagicMock()
        first_response.read.return_value = json.dumps({"jobId": "job-123"}).encode()
        completed_response = _mock_response({
            "status": "completed",
            "lang": "en",
            "content": [{"text": "Done", "offset": 0, "duration": 1000}],
        })
        urlopen.return_value.__enter__.side_effect = [first_response, completed_response]

        segments = fetch_transcript(VIDEO_ID)

        self.assertEqual(segments[0].text, "Done")
        self.assertEqual(segments[0].duration, 1.0)
        self.assertEqual(
            urlsplit(urlopen.call_args_list[1].args[0].full_url).path,
            "/v1/transcript/job-123",
        )
        sleep.assert_called_once_with(1)


if __name__ == "__main__":
    unittest.main()
