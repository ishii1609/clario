import time
from collections.abc import Sequence

from google import genai
from google.genai import errors, types


MODEL_NAME = "gemini-embedding-001"
BATCH_SIZE = 16
MAX_ATTEMPTS = 4
RETRYABLE_STATUS_CODES = {429}


def _embed_batch(
    client: genai.Client,
    texts: Sequence[str],
    task_type: str,
) -> list[list[float]]:
    for attempt in range(MAX_ATTEMPTS):
        try:
            response = client.models.embed_content(
                model=MODEL_NAME,
                contents=list(texts),
                config=types.EmbedContentConfig(task_type=task_type),
            )
            if response.embeddings is None or len(response.embeddings) != len(texts):
                raise RuntimeError("Gemini returned an incomplete embedding response.")

            embeddings: list[list[float]] = []
            for embedding in response.embeddings:
                if embedding.values is None:
                    raise RuntimeError(
                        "Gemini returned an embedding without vector values."
                    )
                embeddings.append(list(embedding.values))
            return embeddings
        except errors.APIError as error:
            if (
                error.code not in RETRYABLE_STATUS_CODES
                or attempt == MAX_ATTEMPTS - 1
            ):
                raise

            delay = 2**attempt
            print(f"Gemini rate limit ({error.code}); retrying in {delay}s.")
            time.sleep(delay)

    raise RuntimeError("Gemini embedding request did not complete.")


def embed_documents(
    client: genai.Client,
    texts: Sequence[str], 
) -> list[list[float]]: #output type
    """Embed transcript chunks in small batches for document retrieval."""
    if not texts:
        return []

    embeddings: list[list[float]] = []  #: this  is for input type
    for batch_start in range(0, len(texts), BATCH_SIZE):
        batch = texts[batch_start : batch_start + BATCH_SIZE]
        embeddings.extend(_embed_batch(client, batch, "RETRIEVAL_DOCUMENT"))
    return embeddings


def embed_query(client: genai.Client, question: str) -> list[float]:
    """Embed one search question using the matching query retrieval task."""
    if not question.strip():
        raise ValueError("The search question cannot be empty.")

    return _embed_batch(client, [question], "RETRIEVAL_QUERY")[0]
