import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient
from google.genai import errors

from app import config, db
from app.main import app
from app.rag.pipeline import AnswerSource, QuestionAnswer
from app.ingestion.transcript import (
    CaptionsUnavailableError,
    SupadataApiKeyMissingError,
)


VIDEO_ID = "video123456"
VIDEO_URL = f"https://youtu.be/{VIDEO_ID}"


class VideoApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.directory = tempfile.TemporaryDirectory()
        root = Path(self.directory.name)
        self.db_path = patch.object(db, "DATABASE_PATH", root / "videos.db")
        self.chroma_path = patch.object(config, "CHROMA_PATH", root / "chroma")
        self.api_key = patch.object(config, "GEMINI_API_KEY", "test-key")
        self.client_factory = patch(
            "app.main.genai.Client",
            return_value=MagicMock(),
        )
        self.db_path.start()
        self.chroma_path.start()
        self.api_key.start()
        self.client_factory.start()
        self.http = TestClient(app)
        self.http.__enter__()

    def tearDown(self) -> None:
        self.http.__exit__(None, None, None)
        self.client_factory.stop()
        self.api_key.stop()
        self.chroma_path.stop()
        self.db_path.stop()
        self.directory.cleanup()

    def test_invalid_video_url_returns_400(self) -> None:
        response = self.http.post("/videos", json={"url": "https://example.com"})

        self.assertEqual(response.status_code, 400)
        self.assertIn("YouTube video ID", response.json()["detail"])

    def test_vite_origin_can_preflight_video_post(self) -> None:
        response = self.http.options(
            "/videos",
            headers={
                "Origin": "http://localhost:5173",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.headers["access-control-allow-origin"],
            "http://localhost:5173",
        )

    def test_ingests_once_and_skips_a_ready_video(self) -> None:
        with patch("app.main.ingest_video", return_value=(VIDEO_ID, 3)) as ingest:
            first = self.http.post("/videos", json={"url": VIDEO_URL})
            second = self.http.post("/videos", json={"url": VIDEO_URL})

        self.assertEqual(first.status_code, 200)
        self.assertEqual(first.json(), {"video_id": VIDEO_ID, "status": "ready"})
        self.assertEqual(second.json(), {"video_id": VIDEO_ID, "status": "ready"})
        ingest.assert_called_once()

    def test_get_video_returns_saved_status_and_missing_video_is_404(self) -> None:
        missing = self.http.get("/videos/missing_video")
        db.set_video_status(VIDEO_ID, VIDEO_URL, "ready", chunk_count=2)

        found = self.http.get(f"/videos/{VIDEO_ID}")

        self.assertEqual(missing.status_code, 404)
        self.assertEqual(found.status_code, 200)
        self.assertEqual(found.json()["status"], "ready")
        self.assertEqual(found.json()["chunk_count"], 2)

    def test_disabled_captions_marks_failed_and_returns_422(self) -> None:
        with patch(
            "app.main.ingest_video",
            side_effect=CaptionsUnavailableError("Captions are disabled."),
        ):
            response = self.http.post("/videos", json={"url": VIDEO_URL})

        self.assertEqual(response.status_code, 422)
        saved = db.get_video(VIDEO_ID)
        self.assertEqual(saved["status"], "failed")
        self.assertEqual(saved["error"], "Captions are disabled.")

    def test_missing_supadata_key_returns_503_and_marks_failed(self) -> None:
        with patch(
            "app.main.ingest_video",
            side_effect=SupadataApiKeyMissingError("SUPADATA_API_KEY is not configured."),
        ):
            response = self.http.post("/videos", json={"url": VIDEO_URL})

        self.assertEqual(response.status_code, 503)
        self.assertIn("SUPADATA_API_KEY", response.json()["detail"])
        self.assertEqual(db.get_video(VIDEO_ID)["status"], "failed")

    def test_gemini_rate_limit_returns_429_and_marks_failed(self) -> None:
        rate_limit = errors.ClientError(429, {"status": "RESOURCE_EXHAUSTED"})
        with patch("app.main.ingest_video", side_effect=rate_limit):
            response = self.http.post("/videos", json={"url": VIDEO_URL})

        self.assertEqual(response.status_code, 429)
        self.assertIn("rate limit", response.json()["detail"])
        self.assertEqual(db.get_video(VIDEO_ID)["status"], "failed")

    def test_ask_requires_ready_video_then_returns_answer_sources(self) -> None:
        db.set_video_status(VIDEO_ID, VIDEO_URL, "processing")
        not_ready = self.http.post(
            f"/videos/{VIDEO_ID}/ask",
            json={"question": "What happened?"},
        )
        db.set_video_status(VIDEO_ID, VIDEO_URL, "ready", chunk_count=1)
        expected_answer = QuestionAnswer(
            answer="The speaker says hello.",
            sources=[
                AnswerSource(
                    start_time=12.5,
                    text="The speaker says hello.",
                    link=f"https://youtu.be/{VIDEO_ID}?t=12",
                )
            ],
        )
        with patch("app.main.answer_question", return_value=expected_answer):
            answered = self.http.post(
                f"/videos/{VIDEO_ID}/ask",
                json={"question": "What does the speaker say?"},
            )

        self.assertEqual(not_ready.status_code, 409)
        self.assertEqual(answered.status_code, 200)
        self.assertEqual(answered.json()["answer"], "The speaker says hello.")
        self.assertEqual(
            answered.json()["sources"][0]["link"],
            f"https://youtu.be/{VIDEO_ID}?t=12",
        )

    def test_blank_question_is_rejected(self) -> None:
        response = self.http.post(
            f"/videos/{VIDEO_ID}/ask",
            json={"question": "   "},
        )

        self.assertEqual(response.status_code, 422)


if __name__ == "__main__":
    unittest.main()
