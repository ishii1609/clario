import argparse
import os
from pathlib import Path

from dotenv import load_dotenv
from google import genai

from app.ingestion.chunker import chunk_transcript
from app.ingestion.transcript import (
    TranscriptFetchError,
    extract_video_id,
    fetch_transcript,
)
from app.rag.embeddings import embed_documents
from app.rag.pipeline import answer_question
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
        video_id = extract_video_id(args.url)
        segments = fetch_transcript(video_id)
        chunks = chunk_transcript(video_id, segments)
    except (TranscriptFetchError, ValueError) as error:
        parser.error(str(error))

    if not chunks:
        parser.error("The video transcript did not contain any text to index.")

    store = VectorStore()
    with genai.Client(api_key=api_key) as client:
        embeddings = embed_documents(client, [chunk.text for chunk in chunks])
        store.add_chunks(chunks, embeddings)
        print(f"Stored {len(chunks)} transcript chunks for video {video_id}.")
        print("Ask about the transcript, or type 'exit' to quit.")

        while True:
            try:
                question = input("\nSearch question: ").strip()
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


if __name__ == "__main__":
    main()
