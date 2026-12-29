import unittest
from unittest.mock import Mock, patch

from app.rag.pipeline import (
    ANSWER_INSTRUCTIONS,
    NOT_COVERED_ANSWER,
    answer_question,
    ingest_video,
)
from app.rag.vectorstore import SearchResult
from app.ingestion.chunker import TranscriptChunk
from app.ingestion.transcript import TranscriptFetchError


class AnswerQuestionTests(unittest.TestCase):
    @patch("app.rag.pipeline.generate", return_value="The speaker says hello.")
    @patch("app.rag.pipeline.embed_query", return_value=[0.1, 0.2])
    def test_answers_from_video_results_and_returns_timestamp_sources(
        self,
        embed_query: Mock,
        generate: Mock,
    ) -> None:
        vector_store = Mock()
        vector_store.search.return_value = [
            SearchResult(
                video_id="video123456",
                chunk_index=0,
                start_time=65.5,
                end_time=90.0,
                text="The speaker says hello.",
                distance=0.1,
            )
        ]
        client = Mock()

        result = answer_question(
            client,
            vector_store,
            "video123456",
            "What does the speaker say?",
        )

        self.assertEqual(result.answer, "The speaker says hello.")
        self.assertEqual(len(result.sources), 1)
        self.assertEqual(result.sources[0].start_time, 65.5)
        self.assertEqual(
            result.sources[0].link,
            "https://youtu.be/video123456?t=65",
        )
        embed_query.assert_called_once_with(client, "What does the speaker say?")
        vector_store.search.assert_called_once_with(
            [0.1, 0.2], "video123456", n_results=5
        )
        prompt = generate.call_args.args[1]
        self.assertIn(ANSWER_INSTRUCTIONS, prompt)
        self.assertIn("The speaker says hello.", prompt)

    @patch("app.rag.pipeline.generate")
    @patch("app.rag.pipeline.embed_query", return_value=[0.1, 0.2])
    def test_does_not_call_llm_when_video_has_no_search_results(
        self,
        embed_query: Mock,
        generate: Mock,
    ) -> None:
        vector_store = Mock()
        vector_store.search.return_value = []

        result = answer_question(
            Mock(),
            vector_store,
            "video123456",
            "What happens?",
        )

        self.assertEqual(result.answer, NOT_COVERED_ANSWER)
        self.assertEqual(result.sources, [])
        generate.assert_not_called()

    def test_rejects_empty_question(self) -> None:
        with self.assertRaisesRegex(ValueError, "cannot be empty"):
            answer_question(Mock(), Mock(), "video123456", "  ")


class IngestVideoTests(unittest.TestCase):
    @patch("app.rag.pipeline.embed_documents", return_value=[[0.1, 0.2]])
    @patch(
        "app.rag.pipeline.chunk_transcript",
        return_value=[
            TranscriptChunk("video123456", 0, 0.0, 10.0, "Transcript text.")
        ],
    )
    @patch("app.rag.pipeline.fetch_transcript", return_value=[Mock()])
    @patch("app.rag.pipeline.extract_video_id", return_value="video123456")
    def test_ingests_and_stores_chunks(
        self,
        extract_video_id: Mock,
        fetch_transcript: Mock,
        chunk_transcript: Mock,
        embed_documents: Mock,
    ) -> None:
        client = Mock()
        vector_store = Mock()

        result = ingest_video(client, vector_store, "https://youtu.be/video123456")

        self.assertEqual(result, ("video123456", 1))
        extract_video_id.assert_called_once_with("https://youtu.be/video123456")
        fetch_transcript.assert_called_once_with("video123456")
        chunk_transcript.assert_called_once()
        embed_documents.assert_called_once_with(client, ["Transcript text."])
        vector_store.add_chunks.assert_called_once()

    @patch("app.rag.pipeline.chunk_transcript", return_value=[])
    @patch("app.rag.pipeline.fetch_transcript", return_value=[])
    @patch("app.rag.pipeline.extract_video_id", return_value="video123456")
    def test_rejects_transcript_without_text(
        self,
        extract_video_id: Mock,
        fetch_transcript: Mock,
        chunk_transcript: Mock,
    ) -> None:
        with self.assertRaisesRegex(TranscriptFetchError, "did not contain any text"):
            ingest_video(Mock(), Mock(), "https://youtu.be/video123456")


if __name__ == "__main__":
    unittest.main()
