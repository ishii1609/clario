import argparse
import os
from pathlib import Path

from dotenv import load_dotenv
from google import genai

from app.ingestion.transcript import TranscriptFetchError
from app.rag.pipeline import answer_question, ingest_video
from app.rag.vectorstore import VectorStore


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Ingest one YouTube video and ask questions about its transcript."
    )
    parser.add_argument("url", help="YouTube video URL")
    args = parser.parse_args()

    env_file = Path(__file__).resolve().parents[1] / ".env"
    load_dotenv(env_file)
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        parser.error(
            f"GEMINI_API_KEY is missing. Copy {env_file.parent / '.env.example'} "
            f"to {env_file} and add your API key."
        )

    try:
        store = VectorStore()
        with genai.Client(api_key=api_key) as client:
            video_id, chunk_count = ingest_video(client, store, args.url)
            print(f"Stored {chunk_count} transcript chunks for video {video_id}.")
            print("Ask about the transcript, or type 'exit' to quit.")

            while True:
                try:
                    question = input("\nQuestion: ").strip()
                except EOFError:
                    break

                if question.lower() in {"exit", "quit"}:
                    break
                if not question:
                    continue

                result = answer_question(client, store, video_id, question)
                print(f"\nAnswer: {result.answer}")
                if not result.sources:
                    print("Sources: none")
                    continue

                print("Sources:")
                for source in result.sources:
                    timestamp = int(source.start_time)
                    print(
                        f"- [{timestamp // 60:02d}:{timestamp % 60:02d}] "
                        f"{source.link}"
                    )
                    print(f"  {source.text}")
    except (TranscriptFetchError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
