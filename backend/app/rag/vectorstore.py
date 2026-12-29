from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

import chromadb

from app.ingestion.chunker import TranscriptChunk


@dataclass(frozen=True)
class SearchResult:
    video_id: str
    chunk_index: int
    start_time: float
    end_time: float
    text: str
    distance: float


class VectorStore:
    def __init__(self, persist_directory: str | Path | None = None) -> None:
        if persist_directory is None:
            persist_directory = Path(__file__).resolve().parents[2] / "chroma_db"

        self.client = chromadb.PersistentClient(path=str(persist_directory))
        self.collection = self.client.get_or_create_collection(
            name="video_chunks",
            metadata={"hnsw:space": "cosine"},
        )

    def add_chunks(
        self,
        chunks: Sequence[TranscriptChunk],
        embeddings: Sequence[Sequence[float]],
    ) -> None:
        if len(chunks) != len(embeddings):
            raise ValueError("Each transcript chunk must have one embedding.")
        if not chunks:
            return

        self.collection.upsert(
            ids=[f"{chunk.video_id}_{chunk.chunk_index}" for chunk in chunks],
            documents=[chunk.text for chunk in chunks],
            metadatas=[
                {
                    "video_id": chunk.video_id,
                    "start_time": chunk.start_time,
                    "end_time": chunk.end_time,
                    "chunk_index": chunk.chunk_index,
                }
                for chunk in chunks
            ],
            embeddings=[list(embedding) for embedding in embeddings],
        )

    def search(
        self,
        query_embedding: Sequence[float],
        video_id: str,
        n_results: int = 5,
    ) -> list[SearchResult]:
        if n_results <= 0:
            raise ValueError("n_results must be greater than zero.")
        if self.collection.count() == 0:
            return []

        result = self.collection.query(
            query_embeddings=[list(query_embedding)],
            n_results=n_results,
            where={"video_id": video_id},
            include=["documents", "metadatas", "distances"],
        )

        documents = result["documents"][0]
        metadatas = result["metadatas"][0]
        distances = result["distances"][0]
        if documents is None or metadatas is None or distances is None:
            raise RuntimeError("ChromaDB returned incomplete search results.")

        return [
            SearchResult(
                video_id=str(metadata["video_id"]),
                chunk_index=int(metadata["chunk_index"]),
                start_time=float(metadata["start_time"]),
                end_time=float(metadata["end_time"]),
                text=document,
                distance=float(distance),
            )
            for document, metadata, distance in zip(
                documents, metadatas, distances
            )
        ]
