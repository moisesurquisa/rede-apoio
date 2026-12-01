import sqlite3
from pathlib import Path
from datetime import datetime, timedelta, timezone

DB_PATH = Path(__file__).with_name("conecta_ifpi.db")


def get_connection():
    connection = sqlite3.connect(DB_PATH, timeout=10)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def now_text():
    return datetime.now(timezone.utc).isoformat()


def init_db():
    with get_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                id TEXT PRIMARY KEY,
                student_id TEXT NOT NULL,
                listener_id TEXT,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        connection.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id TEXT NOT NULL,
                sender_id TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (conversation_id)
                    REFERENCES conversations(id) ON DELETE CASCADE
            )
        """)
        connection.commit()


def create_conversation(student_id):
    import uuid
    conversation_id = str(uuid.uuid4())
    with get_connection() as connection:
        connection.execute(
            """INSERT INTO conversations
               (id, student_id, listener_id, status, created_at)
               VALUES (?, ?, NULL, 'waiting', ?)""",
            (conversation_id, student_id, now_text())
        )
        connection.commit()
    return conversation_id


def find_waiting_conversation(listener_id):
    with get_connection() as connection:
        row = connection.execute(
            """SELECT id, student_id FROM conversations
               WHERE status = 'waiting' AND listener_id IS NULL
                 AND student_id != ?
               ORDER BY created_at ASC LIMIT 1""",
            (listener_id,)
        ).fetchone()

        if not row:
            return None

        updated = connection.execute(
            """UPDATE conversations
               SET listener_id = ?, status = 'active'
               WHERE id = ? AND status = 'waiting' AND listener_id IS NULL""",
            (listener_id, row["id"])
        )
        connection.commit()

        if updated.rowcount == 1:
            return {"id": row["id"], "student_id": row["student_id"]}
    return None


def get_conversation(conversation_id):
    with get_connection() as connection:
        row = connection.execute(
            "SELECT * FROM conversations WHERE id = ?",
            (conversation_id,)
        ).fetchone()
        return dict(row) if row else None


def save_message(conversation_id, sender_id, content):
    with get_connection() as connection:
        connection.execute(
            """INSERT INTO messages
               (conversation_id, sender_id, content, created_at)
               VALUES (?, ?, ?, ?)""",
            (conversation_id, sender_id, content, now_text())
        )
        connection.commit()


def get_messages(conversation_id, after_id=0):
    with get_connection() as connection:
        rows = connection.execute(
            """SELECT id, sender_id, content, created_at
               FROM messages
               WHERE conversation_id = ? AND id > ?
               ORDER BY id ASC""",
            (conversation_id, after_id)
        ).fetchall()
        return [dict(row) for row in rows]


def delete_conversation(conversation_id):
    with get_connection() as connection:
        connection.execute(
            "DELETE FROM conversations WHERE id = ?",
            (conversation_id,)
        )
        connection.commit()


def cleanup_old_conversations():
    """Remove conversas antigas que ficaram abertas por abandono."""
    cutoff = (datetime.now(timezone.utc) - timedelta(hours=2)).isoformat()
    with get_connection() as connection:
        connection.execute(
            "DELETE FROM conversations WHERE created_at < ?",
            (cutoff,)
        )
        connection.commit()
