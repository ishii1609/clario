import time

from google import genai
from google.genai import errors


MODEL_NAME = "gemini-3.5-flash-lite"
MAX_ATTEMPTS = 4
RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}


def generate(client: genai.Client, prompt: str) -> str:
    """Generate an answer with Gemini, retrying temporary service errors."""
    for attempt in range(MAX_ATTEMPTS):
        try:
            response = client.models.generate_content(
                model=MODEL_NAME,
                contents=prompt,
            )
            if not response.text:
                raise RuntimeError("Gemini returned an empty answer.")
            return response.text
        except errors.APIError as error:
            if (
                error.code not in RETRYABLE_STATUS_CODES
                or attempt == MAX_ATTEMPTS - 1
            ):
                raise

            delay = 2**attempt
            print(f"Temporary Gemini error ({error.code}); retrying in {delay}s.")
            time.sleep(delay)

    raise RuntimeError("Gemini answer request did not complete.")
