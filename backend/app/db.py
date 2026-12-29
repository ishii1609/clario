from contextlib import contextmanager
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

from app.config import DATABASE_PATH


@contextmanager
def _connect(
    database_path: str | Path | None = None,
) -> Iterator[sqlite3.Connection]:
    path = Path(database_path) if database_path is not None else DATABASE_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    try:
        with connection:
            yield connection
    finally:
        connection.close()


def init_db(database_path: str | Path | None = None) -> None:
    with _connect(database_path) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS videos (
                video_id TEXT PRIMARY KEY,
                url TEXT NOT NULL,
                status TEXT NOT NULL,
                chunk_count INTEGER NOT NULL DEFAULT 0,
                error TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )


def get_video(
    video_id: str,
    database_path: str | Path | None = None,
) -> dict[str, Any] | None:
    with _connect(database_path) as connection:
        row = connection.execute(
            "SELECT * FROM videos WHERE video_id = ?",
            (video_id,),
        ).fetchone()
    return dict(row) if row is not None else None


def set_video_status(
    video_id: str,
    url: str,
    status: str,
    chunk_count: int = 0,
    error: str | None = None,
    database_path: str | Path | None = None,
) -> None:
    now = datetime.now(timezone.utc).isoformat()
    with _connect(database_path) as connection:
        connection.execute(
            """
            INSERT INTO videos (
                video_id, url, status, chunk_count, error, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(video_id) DO UPDATE SET
                url = excluded.url,
                status = excluded.status,
                chunk_count = excluded.chunk_count,
                error = excluded.error,
                updated_at = excluded.updated_at
            """,
            (video_id, url, status, chunk_count, error, now, now),
        )
