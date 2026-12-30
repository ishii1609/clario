from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from google import genai
from google.genai import errors

from app import config
from app import db
from app.ingestion.transcript import (
    CaptionsUnavailableError,
    SupadataApiKeyMissingError,
    TranscriptFetchError,
    TranscriptRateLimitError,
    VideoUnavailableError,
    extract_video_id,
)
from app.rag.pipeline import answer_question, ingest_video
from app.rag.vectorstore import VectorStore
from app.schemas import (
    AnswerSourceSchema,
    AskRequest,
    AskResponse,
    VideoCreate,
    VideoCreateResponse,
    VideoInfo,
)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    db.init_db()
    app.state.vector_store = VectorStore(config.CHROMA_PATH)
    yield
    app.state.vector_store.client.close()


app = FastAPI(title="Video RAG API", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "https://clario-ishaa.vercel.app"
    ],
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


def _create_gemini_client() -> genai.Client:
    if not config.GEMINI_API_KEY:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="GEMINI_API_KEY is not configured in backend/.env.",
        )
    return genai.Client(api_key=config.GEMINI_API_KEY)


def _raise_gemini_http_error(error: errors.APIError) -> None:
    if error.code == 429:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Gemini rate limit reached. Please try again later.",
        ) from error
    raise HTTPException(
        status_code=status.HTTP_502_BAD_GATEWAY,
        detail=f"Gemini request failed (HTTP {error.code}). Check the API key and try again.",
    ) from error


def _raise_transcript_http_error(error: TranscriptFetchError) -> None:
    if isinstance(error, SupadataApiKeyMissingError):
        error_status = status.HTTP_503_SERVICE_UNAVAILABLE
    elif isinstance(error, TranscriptRateLimitError):
        error_status = status.HTTP_429_TOO_MANY_REQUESTS
    elif isinstance(error, VideoUnavailableError):
        error_status = status.HTTP_404_NOT_FOUND
    elif isinstance(error, CaptionsUnavailableError):
        error_status = status.HTTP_422_UNPROCESSABLE_CONTENT
    else:
        error_status = status.HTTP_502_BAD_GATEWAY
    raise HTTPException(status_code=error_status, detail=str(error)) from error


@app.post(
    "/videos",
    response_model=VideoCreateResponse,
    status_code=status.HTTP_200_OK,
)
def create_video(video: VideoCreate, request: Request) -> VideoCreateResponse:
    try:
        video_id = extract_video_id(video.url)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error

    existing = db.get_video(video_id)
    if existing is not None and existing["status"] == "ready":
        return VideoCreateResponse(video_id=video_id, status="ready")

    client = _create_gemini_client()
    db.set_video_status(video_id, video.url, "processing")
    try:
        with client:
            ingested_video_id, chunk_count = ingest_video(
                client,
                request.app.state.vector_store,
                video.url,
            )
    except TranscriptFetchError as error:
        db.set_video_status(video_id, video.url, "failed", error=str(error))
        _raise_transcript_http_error(error)
    except errors.APIError as error:
        message = (
            "Gemini rate limit reached."
            if error.code == 429
            else f"Gemini request failed (HTTP {error.code})."
        )
        db.set_video_status(video_id, video.url, "failed", error=message)
        _raise_gemini_http_error(error)

    db.set_video_status(video_id, video.url, "ready", chunk_count=chunk_count)
    return VideoCreateResponse(video_id=ingested_video_id, status="ready")


@app.get("/videos/{video_id}", response_model=VideoInfo)
def read_video(video_id: str) -> VideoInfo:
    video = db.get_video(video_id)
    if video is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Video was not found.",
        )
    return VideoInfo(**video)


@app.post("/videos/{video_id}/ask", response_model=AskResponse)
def ask_video(
    video_id: str,
    body: AskRequest,
    request: Request,
) -> AskResponse:
    video = db.get_video(video_id)
    if video is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Video was not found.",
        )
    if video["status"] != "ready":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Video is not ready yet. Ingest it successfully before asking.",
        )

    client = _create_gemini_client()
    try:
        with client:
            result = answer_question(
                client,
                request.app.state.vector_store,
                video_id,
                body.question,
            )
    except errors.APIError as error:
        _raise_gemini_http_error(error)

    return AskResponse(
        answer=result.answer,
        sources=[
            AnswerSourceSchema(
                start_time=source.start_time,
                text=source.text,
                link=source.link,
            )
            for source in result.sources
        ],
    )
