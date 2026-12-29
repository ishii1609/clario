import unittest

from app.ingestion.chunker import chunk_transcript
from app.ingestion.transcript import TranscriptSegment


class ChunkTranscriptTests(unittest.TestCase):
    def test_chunks_use_target_window_and_overlap_one_segment(self) -> None:
        segments = [
            TranscriptSegment(text=f"segment {index}", start=index * 10, duration=10)
            for index in range(6)
        ]

        chunks = chunk_transcript("abcdefghijk", segments, window_seconds=30)

        self.assertEqual(len(chunks), 3)
        self.assertEqual(chunks[0].text, "segment 0 segment 1 segment 2")
        self.assertEqual(chunks[1].text, "segment 2 segment 3 segment 4")
        self.assertEqual(chunks[2].text, "segment 4 segment 5")
        self.assertEqual(
            [(chunk.start_time, chunk.end_time) for chunk in chunks],
            [(0, 30), (20, 50), (40, 60)],
        )
        self.assertEqual([chunk.chunk_index for chunk in chunks], [0, 1, 2])

    def test_word_limit_is_respected_and_final_short_chunk_is_kept(self) -> None:
        long_text = " ".join(["word"] * 150)
        segments = [
            TranscriptSegment(text=long_text, start=index * 10, duration=10)
            for index in range(3)
        ]

        chunks = chunk_transcript("abcdefghijk", segments, max_words=250)

        self.assertEqual(len(chunks), 3)
        self.assertTrue(all(len(chunk.text.split()) <= 250 for chunk in chunks))
        self.assertEqual(len(chunks[-1].text.split()), 150)

    def test_empty_transcript_returns_no_chunks(self) -> None:
        self.assertEqual(chunk_transcript("abcdefghijk", []), [])

    def test_rejects_out_of_order_segments(self) -> None:
        segments = [
            TranscriptSegment(text="later", start=10, duration=1),
            TranscriptSegment(text="earlier", start=5, duration=1),
        ]

        with self.assertRaisesRegex(ValueError, "chronological"):
            chunk_transcript("abcdefghijk", segments)


if __name__ == "__main__":
    unittest.main()
