import tempfile
import unittest

from app.ingestion.chunker import TranscriptChunk
from app.rag.vectorstore import VectorStore


class VectorStoreTests(unittest.TestCase):
    def setUp(self) -> None:
        self.directory = tempfile.TemporaryDirectory()
        self.store = VectorStore(self.directory.name)

    def tearDown(self) -> None:
        self.store.client.close()
        self.directory.cleanup()

    def test_search_returns_matching_video_chunks_and_metadata(self) -> None:
        chunks = [
            TranscriptChunk("video_one_01", 0, 0.0, 20.0, "first video"),
            TranscriptChunk("video_two_02", 0, 5.0, 25.0, "second video"),
        ]
        self.store.add_chunks(chunks, [[1.0, 0.0], [0.0, 1.0]])

        results = self.store.search([0.0, 1.0], "video_one_01")

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].text, "first video")
        self.assertEqual(results[0].video_id, "video_one_01")
        self.assertEqual(results[0].start_time, 0.0)
        self.assertEqual(results[0].end_time, 20.0)

    def test_rejects_mismatched_chunk_and_embedding_counts(self) -> None:
        chunk = TranscriptChunk("video_one_01", 0, 0.0, 20.0, "first video")

        with self.assertRaisesRegex(ValueError, "one embedding"):
            self.store.add_chunks([chunk], [])

    def test_search_returns_empty_for_video_without_chunks(self) -> None:
        self.store.add_chunks(
            [TranscriptChunk("some_video_01", 0, 0.0, 20.0, "some transcript")],
            [[1.0, 0.0]],
        )

        self.assertEqual(self.store.search([1.0, 0.0], "no_such_video"), [])


if __name__ == "__main__":
    unittest.main()
