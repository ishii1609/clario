import tempfile
import unittest
from pathlib import Path

from app import db


class VideoDatabaseTests(unittest.TestCase):
    def setUp(self) -> None:
        self.directory = tempfile.TemporaryDirectory()
        self.database_path = Path(self.directory.name) / "videos.db"
        db.init_db(self.database_path)

    def tearDown(self) -> None:
        self.directory.cleanup()

    def test_saves_and_updates_video_status_without_changing_creation_time(self) -> None:
        db.set_video_status(
            "video123456",
            "https://youtu.be/video123456",
            "processing",
            database_path=self.database_path,
        )
        original = db.get_video("video123456", database_path=self.database_path)

        db.set_video_status(
            "video123456",
            "https://youtu.be/video123456",
            "ready",
            chunk_count=4,
            database_path=self.database_path,
        )
        updated = db.get_video("video123456", database_path=self.database_path)

        self.assertEqual(original["status"], "processing")
        self.assertEqual(updated["status"], "ready")
        self.assertEqual(updated["chunk_count"], 4)
        self.assertEqual(updated["created_at"], original["created_at"])
        self.assertIsNone(updated["error"])

    def test_unknown_video_returns_none(self) -> None:
        self.assertIsNone(
            db.get_video("missing_video", database_path=self.database_path)
        )


if __name__ == "__main__":
    unittest.main()
