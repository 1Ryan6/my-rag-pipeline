"""
SQLite-backed persistent store for chat sessions and messages.
The database file lives alongside the LanceDB data directory.
"""

import sqlite3
import uuid
from datetime import UTC, datetime
from pathlib import Path

from core.config import settings

DB_PATH = Path(settings.LANCEDB_DIR).parent / "chats.db"


def _get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Create tables if they don't exist."""
    with _get_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS chats (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                chat_id TEXT NOT NULL REFERENCES chats(id) ON DELETE CASCADE,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute("PRAGMA foreign_keys = ON")


def create_chat(title: str = "New Chat") -> dict:
    chat_id = str(uuid.uuid4())
    now = datetime.now(UTC).isoformat()
    with _get_conn() as conn:
        conn.execute(
            "INSERT INTO chats (id, title, created_at) VALUES (?, ?, ?)",
            (chat_id, title, now),
        )
    return {"id": chat_id, "title": title, "created_at": now}


def list_chats() -> list[dict]:
    with _get_conn() as conn:
        rows = conn.execute(
            "SELECT id, title, created_at FROM chats ORDER BY created_at DESC"
        ).fetchall()
    return [dict(r) for r in rows]


def delete_chat(chat_id: str) -> bool:
    with _get_conn() as conn:
        conn.execute("PRAGMA foreign_keys = ON")
        cursor = conn.execute("DELETE FROM chats WHERE id = ?", (chat_id,))
    return cursor.rowcount > 0


def add_message(chat_id: str, role: str, content: str) -> dict:
    now = datetime.now(UTC).isoformat()
    with _get_conn() as conn:
        cursor = conn.execute(
            "INSERT INTO messages (chat_id, role, content, created_at) VALUES (?, ?, ?, ?)",
            (chat_id, role, content, now),
        )
    return {
        "id": cursor.lastrowid,
        "chat_id": chat_id,
        "role": role,
        "content": content,
        "created_at": now,
    }


def get_messages(chat_id: str) -> list[dict]:
    with _get_conn() as conn:
        rows = conn.execute(
            "SELECT id, chat_id, role, content, created_at FROM messages WHERE chat_id = ? ORDER BY id ASC",
            (chat_id,),
        ).fetchall()
    return [dict(r) for r in rows]


def rename_chat(chat_id: str, title: str) -> bool:
    with _get_conn() as conn:
        cursor = conn.execute(
            "UPDATE chats SET title = ? WHERE id = ?", (title, chat_id)
        )
    return cursor.rowcount > 0


init_db()
