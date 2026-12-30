# Video RAG Backend

## What it is
A YouTube-only Video RAG backend: fetch existing English captions with Supadata, chunk and embed transcript text, store chunks locally, then answer questions from retrieved excerpts with timestamp links. Supadata is called in native mode only; Clario does not request AI-generated transcripts. It does not process video frames or audio directly.

## Folder structure
```text
backend/
  app/
    main.py, config.py, schemas.py, db.py
    ingestion/transcript.py, ingestion/chunker.py
    rag/embeddings.py, rag/vectorstore.py, rag/llm.py, rag/pipeline.py
  scripts/hello_gemini.py, scripts/print_chunks.py, scripts/ingest_and_search.py
  tests/
  requirements.txt, .env.example, .env (local secret)
  videos.db (created locally), chroma_db/ (created locally)
docs/BACKEND.md
```

## API
Interactive docs: `http://127.0.0.1:8000/docs`

### `POST /videos`
Request:
```json
{"url": "https://www.youtube.com/watch?v=VIDEO_ID"}
```
Response (`200 OK`; ingestion is synchronous):
```json
{"video_id": "VIDEO_ID", "status": "ready"}
```
An existing SQLite `ready` record skips ingestion and returns this response.

### `GET /videos/{video_id}`
No request body. Response (`200 OK`):
```json
{
  "video_id": "VIDEO_ID",
  "url": "https://www.youtube.com/watch?v=VIDEO_ID",
  "status": "ready",
  "chunk_count": 12,
  "error": null,
  "created_at": "2026-12-30T00:00:00+00:00",
  "updated_at": "2026-12-30T00:00:00+00:00"
}
```
`status` is `processing`, `ready`, or `failed`; `error` is null unless ingestion failed.

### `POST /videos/{video_id}/ask`
Request:
```json
{"question": "What does the speaker explain?"}
```
Response (`200 OK`):
```json
{
  "answer": "The speaker explains ...",
  "sources": [
    {
      "start_time": 65.5,
      "text": "Transcript excerpt used for this answer.",
      "link": "https://youtu.be/VIDEO_ID?t=65"
    }
  ]
}
```
If no chunks are retrieved, the answer says the video is not covered in retrieved excerpts and `sources` is `[]`.
Generated answers use concise Markdown: short paragraphs and bullets, no LaTeX, and inline code formatting for complexity notation (for example, `O(n log n)`).

## Errors
App errors use `{"detail": "Human-readable error message"}`. FastAPI request-validation errors use `{"detail": [...]}`.
- `400`: invalid/unsupported YouTube URL; `detail` explains URL/video ID validation.
- `404`: unknown ID (`"Video was not found."`) or YouTube video private/unavailable.
- `409`: ask attempted before ready (`"Video is not ready yet. Ingest it successfully before asking."`).
- `422`: captions disabled/no English transcript; or invalid JSON/missing/invalid request fields (validation detail is an array).
- `429`: Supadata rate limit or Gemini rate limit (`"Gemini rate limit reached. Please try again later."`).
- `502`: other transcript retrieval failures or Gemini errors (`"Gemini request failed (HTTP <code>). Check the API key and try again."`).
- `503`: missing Gemini or Supadata key (`"GEMINI_API_KEY is not configured in backend/.env."` or `"SUPADATA_API_KEY is not configured."`).

## Run (Windows PowerShell)
From the repository root:
```powershell
cd C:\path\to\clario\backend
.\.venv\Scripts\Activate.ps1
python -m uvicorn app.main:app --reload
```
First-time setup, from `backend`:
```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```
Set `GEMINI_API_KEY=your_gemini_api_key` and `SUPADATA_API_KEY=your_supadata_api_key` in `backend\.env` (copy `.env.example`; never commit real keys). Set both environment variables in Render as well. Optional overrides: `VIDEO_DB_PATH` and `CHROMA_PATH`. Defaults are `backend\videos.db` and `backend\chroma_db`.
Run tests from `backend`: `python -m unittest discover -s tests -v`

## Key design decisions
- `pipeline.py` separates `ingest_video()` from `answer_question()`.
- `transcript.py` requests existing English captions from Supadata with `mode=native`; transcript timestamps are converted from milliseconds to seconds. It never uses Supadata's AI transcript generation mode.
- Chunks target about 50 seconds / 300 words and overlap one transcript segment.
- Gemini `gemini-embedding-001`: `RETRIEVAL_DOCUMENT` for chunks, `RETRIEVAL_QUERY` for questions; batches of 16; 429 retries use exponential delays.
- Gemini `gemini-3.5-flash-lite` generates transcript-grounded answers.
- Persistent Chroma stores chunk text, embeddings, and metadata (`video_id`, timestamps, `chunk_index`); IDs are `{video_id}_{chunk_index}`. Search filters on `video_id`.
- SQLite stores URL/status/chunk count/error/timestamps. A `ready` row skips re-ingestion; vectors live in Chroma, not SQLite.

## Known limitations / unfinished
- YouTube only; existing English captions requested; no transcript generation or translation.
- Ingestion blocks the HTTP request. `processing` is stored, but there is no background job system.
- Cache checks SQLite `ready` only. If Chroma data is deleted while SQLite remains, re-ingestion may be skipped.
- No chat history, authentication, user accounts, deletion/re-ingestion endpoint, frontend, or deployment setup.
- Unexpected internal/storage errors may return FastAPI's generic `500`.
