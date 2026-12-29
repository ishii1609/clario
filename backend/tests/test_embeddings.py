import unittest
from unittest.mock import Mock, patch

from google.genai import errors

from app.rag.embeddings import BATCH_SIZE, embed_documents, embed_query


def embedding_response(*vectors: list[float]) -> Mock:
    return Mock(
        embeddings=[Mock(values=vector) for vector in vectors]
    )


class EmbedDocumentsTests(unittest.TestCase):
    def test_sends_batches_with_document_retrieval_task(self) -> None:
        client = Mock()
        client.models.embed_content.side_effect = [
            embedding_response(*[[float(index)] for index in range(BATCH_SIZE)]),
            embedding_response([99.0]),
        ]
        texts = [f"chunk {index}" for index in range(BATCH_SIZE + 1)]

        embeddings = embed_documents(client, texts)

        self.assertEqual(len(embeddings), BATCH_SIZE + 1)
        self.assertEqual(client.models.embed_content.call_count, 2)
        self.assertEqual(
            client.models.embed_content.call_args_list[0].kwargs["contents"],
            texts[:BATCH_SIZE],
        )
        self.assertEqual(
            client.models.embed_content.call_args_list[0].kwargs["config"].task_type,
            "RETRIEVAL_DOCUMENT",
        )

    def test_retries_rate_limit_then_succeeds(self) -> None:
        client = Mock()
        client.models.embed_content.side_effect = [
            errors.ClientError(429, {"status": "RESOURCE_EXHAUSTED"}),
            embedding_response([1.0, 2.0]),
        ]

        with patch("app.rag.embeddings.time.sleep") as sleep:
            self.assertEqual(embed_documents(client, ["a chunk"]), [[1.0, 2.0]])

        sleep.assert_called_once_with(1)

    def test_empty_documents_make_no_api_call(self) -> None:
        client = Mock()

        self.assertEqual(embed_documents(client, []), [])
        client.models.embed_content.assert_not_called()

    def test_query_uses_query_retrieval_task_and_rejects_empty_text(self) -> None:
        client = Mock()
        client.models.embed_content.return_value = embedding_response([3.0, 4.0])

        self.assertEqual(embed_query(client, "What happened?"), [3.0, 4.0])
        self.assertEqual(
            client.models.embed_content.call_args.kwargs["config"].task_type,
            "RETRIEVAL_QUERY",
        )
        with self.assertRaisesRegex(ValueError, "cannot be empty"):
            embed_query(client, "  ")


if __name__ == "__main__":
    unittest.main()
