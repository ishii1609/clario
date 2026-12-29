import os
from pathlib import Path
import time

from dotenv import load_dotenv
from google import genai
from google.genai import errors


MAX_ATTEMPTS = 4
RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}


def generate_hello(client: genai.Client) -> str:
    for attempt in range(MAX_ATTEMPTS):
        try:
            response = client.models.generate_content(
                model="gemini-3.5-flash-lite",
                contents="hello",
            )
            if not response.text:
                raise RuntimeError("Gemini returned an empty response.")
            return response.text
        except errors.APIError as error:
            if error.code not in RETRYABLE_STATUS_CODES or attempt == MAX_ATTEMPTS - 1:
                raise

            delay = 2**attempt
            print(f"Temporary Gemini error ({error.code}); retrying in {delay}s.")
            time.sleep(delay)

    raise RuntimeError("Gemini request did not complete.")


def main() -> None:
    env_file = Path(__file__).resolve().parents[1] / ".env"
    load_dotenv(env_file)

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError(
            f"GEMINI_API_KEY is missing. Copy {env_file.parent / '.env.example'} "
            f"to {env_file} and add your API key."
        )

    with genai.Client(api_key=api_key) as client:
        print(generate_hello(client))


if __name__ == "__main__":
    main()
