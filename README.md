# Clario

**Ask questions about a YouTube video and jump to the transcript moments that support the answer.**

Clario is a hand-built video RAG app. It fetches existing English captions through Supadata, indexes timestamped transcript chunks, and uses Gemini to answer questions from retrieved excerpts only. Answers include clickable YouTube timestamp sources.

> Supadata is called in native mode only. Clario does not ask Supadata to generate transcripts with AI.

## Features

- Ingest YouTube videos and cache ready videos in SQLite.
- Retrieve existing English captions with timestamps.
- Chunk transcript segments with overlap, then create Gemini embeddings.
- Store chunks and metadata in persistent local ChromaDB.
- Search only within the selected video's chunks.
- Answer from retrieved transcript excerpts and return timestamp links.
- React and Vite frontend with responsive layouts.

## Tech stack

- **Frontend:** React, Vite, JavaScript, CSS
- **Backend:** Python, FastAPI, Uvicorn
- **Transcript provider:** Supadata
- **Embeddings and answers:** Google Gemini via `google-genai`
- **Vector store:** ChromaDB
- **Video metadata and status:** SQLite

## How it works

1. The user submits a YouTube URL.
2. The backend extracts the video ID and requests existing English captions from Supadata using `mode=native`.
3. Transcript timestamps are converted from milliseconds to seconds and grouped into overlapping chunks.
4. Gemini embeds the chunks, which are stored with their video ID and timestamps in ChromaDB.
5. For a question, Clario searches only that video's chunks and asks Gemini to answer using those excerpts.
6. The response includes timestamped YouTube links to the retrieved sources.

Chunking, retrieval, and answer generation are implemented directly in the project; Clario does not use LangChain, LlamaIndex, or another RAG framework.

## Project structure

```text
backend/
  app/
    ingestion/       # Supadata transcript retrieval and transcript chunking
    rag/             # Gemini embeddings, ChromaDB, and RAG pipeline
    main.py          # FastAPI endpoints
    config.py        # Environment variables
    db.py            # SQLite video metadata and status
  scripts/           # Local transcript and Gemini demos
  tests/             # Backend unit tests
  requirements.txt
  .env.example
frontend/
  src/               # React app, components, and styles
  .env.example
docs/
  BACKEND.md         # Backend API and implementation details
```

## Requirements

- Python 3.13
- Node.js and npm
- A Gemini API key
- A Supadata API key

## Run locally (Windows PowerShell)

### 1. Configure and start the backend

From the repository root:

```powershell
cd backend
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Add your keys to `backend\.env`:

```dotenv
GEMINI_API_KEY=your_gemini_api_key
SUPADATA_API_KEY=your_supadata_api_key
```

Start the API:

```powershell
python -m uvicorn app.main:app --reload
```

The API runs at `http://localhost:8000`; interactive API documentation is at `http://localhost:8000/docs`.

### 2. Configure and start the frontend

Open another PowerShell terminal from the repository root:

```powershell
cd frontend
npm install
Copy-Item .env.example .env
npm run dev
```

The frontend uses `VITE_API_URL` from `frontend\.env`. The example value, `http://localhost:8000`, connects it to the local backend.

## API overview

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `POST` | `/videos` | Ingest a YouTube video or return its cached ready status |
| `GET` | `/videos/{video_id}` | Get saved video metadata and processing status |
| `POST` | `/videos/{video_id}/ask` | Ask a question about an ingested video's transcript |

Example ingestion request:

```json
{
  "url": "https://www.youtube.com/watch?v=VIDEO_ID"
}
```

Example answer response:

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

See [docs/BACKEND.md](docs/BACKEND.md) for full request/response details, errors, and design notes.

## Run backend tests

From the repository root:

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python -m unittest discover -s tests -v
```

## Configuration and deployment notes

- Never commit `.env` files or share API keys. Configure `GEMINI_API_KEY` and `SUPADATA_API_KEY` as environment variables in your hosting provider.
- For a Render deployment, attach persistent storage for `videos.db` and `chroma_db`; otherwise local database and vector data may not survive service restarts or redeployments. Set `VIDEO_DB_PATH` and `CHROMA_PATH` to locations on that persistent storage.
- The backend currently allows local Vite origins only. Add the deployed frontend's origin to the CORS configuration in `backend/app/main.py` before connecting a hosted frontend.

## Current limitations

- YouTube videos only; existing English captions are required.
- No AI transcript generation, translation, video-frame analysis, chat history, or user accounts.
- Video ingestion runs synchronously in the API request.
- A video marked `ready` is not re-ingested automatically.
