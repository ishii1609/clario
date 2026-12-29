import unittest
from unittest.mock import Mock, call, patch

from google.genai import errors

from app.rag.llm import MODEL_NAME, generate


class GenerateTests(unittest.TestCase):
    def test_uses_documented_model_and_returns_generated_text(self) -> None:
        client = Mock()
        client.models.generate_content.return_value = Mock(text="Transcript answer")

        self.assertEqual(generate(client, "prompt"), "Transcript answer")
        client.models.generate_content.assert_called_once_with(
            model=MODEL_NAME,
            contents="prompt",
        )

    def test_retries_temporary_error_then_succeeds(self) -> None:
        client = Mock()
        client.models.generate_content.side_effect = [
            errors.ServerError(503, {"status": "UNAVAILABLE"}),
            Mock(text="Transcript answer"),
        ]

        with patch("app.rag.llm.time.sleep") as sleep:
            self.assertEqual(generate(client, "prompt"), "Transcript answer")

        sleep.assert_called_once_with(1)

    def test_does_not_retry_authentication_errors(self) -> None:
        client = Mock()
        client.models.generate_content.side_effect = errors.ClientError(
            401, {"status": "UNAUTHENTICATED"}
        )

        with patch("app.rag.llm.time.sleep") as sleep:
            with self.assertRaises(errors.ClientError):
                generate(client, "prompt")

        sleep.assert_not_called()


if __name__ == "__main__":
    unittest.main()
