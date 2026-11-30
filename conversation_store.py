import base64
import sqlite3
import uuid
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path


DATA_DIRECTORY = Path(__file__).parent / "data"
DEFAULT_TITLE = "Nouvelle conversation"
TITLE_MAX_LENGTH = 40
CONTEXT_MESSAGE_LIMIT = 20
NO_LIMIT = -1

DATABASE_SCHEMA = """
CREATE TABLE IF NOT EXISTS conversations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id INTEGER NOT NULL
        REFERENCES conversations(id) ON DELETE CASCADE,
    role TEXT NOT NULL,
    text TEXT NOT NULL,
    image_file_name TEXT,
    created_at TEXT NOT NULL
);
"""


@dataclass
class ConversationSummary:
    conversation_id: int
    title: str
    updated_at: datetime


@dataclass
class StoredMessage:
    role: str
    text: str
    image_bytes: bytes | None
    created_at: datetime


class ConversationStore:
    def __init__(self, data_directory=DATA_DIRECTORY):
        self.database_path = data_directory / "odin.db"
        self.images_directory = data_directory / "images"
        self.images_directory.mkdir(parents=True, exist_ok=True)

        with self.connect() as connection:
            connection.executescript(DATABASE_SCHEMA)

    @contextmanager
    def connect(self):
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    @staticmethod
    def get_current_time():
        return datetime.now().isoformat(timespec="seconds")

    @staticmethod
    def build_title(first_text):
        normalized_text = " ".join(first_text.split())
        if not normalized_text:
            return DEFAULT_TITLE
        if len(normalized_text) <= TITLE_MAX_LENGTH:
            return normalized_text

        shortened_text = normalized_text[:TITLE_MAX_LENGTH].rsplit(" ", 1)[0]
        return f"{shortened_text}…"

    @staticmethod
    def encode_image(image_bytes):
        return base64.b64encode(image_bytes).decode("utf-8")

    @staticmethod
    def build_content(text, image_bytes=None):
        content = []
        if text:
            content.append({"type": "text", "text": text})
        if image_bytes:
            encoded_image = ConversationStore.encode_image(image_bytes)
            content.append(
                {
                    "type": "image_url",
                    "image_url": {"url": f"data:image/jpeg;base64,{encoded_image}"},
                }
            )

        return content

    def save_image(self, image_bytes):
        image_file_name = f"{uuid.uuid4().hex}.img"
        (self.images_directory / image_file_name).write_bytes(image_bytes)

        return image_file_name

    def load_image(self, image_file_name):
        if not image_file_name:
            return None

        image_path = self.images_directory / image_file_name
        return image_path.read_bytes() if image_path.exists() else None

    def create_conversation(self, first_text):
        current_time = self.get_current_time()

        with self.connect() as connection:
            cursor = connection.execute(
                "INSERT INTO conversations (title, created_at, updated_at) "
                "VALUES (?, ?, ?)",
                (self.build_title(first_text), current_time, current_time),
            )

        return cursor.lastrowid

    def add_message(self, conversation_id, role, text, image_bytes=None):
        image_file_name = self.save_image(image_bytes) if image_bytes else None
        current_time = self.get_current_time()

        with self.connect() as connection:
            connection.execute(
                "INSERT INTO messages "
                "(conversation_id, role, text, image_file_name, created_at) "
                "VALUES (?, ?, ?, ?, ?)",
                (conversation_id, role, text or "", image_file_name, current_time),
            )
            connection.execute(
                "UPDATE conversations SET updated_at = ? WHERE id = ?",
                (current_time, conversation_id),
            )

    def fetch_message_rows(self, conversation_id, limit=NO_LIMIT):
        with self.connect() as connection:
            rows = connection.execute(
                "SELECT role, text, image_file_name, created_at FROM messages "
                "WHERE conversation_id = ? ORDER BY id DESC LIMIT ?",
                (conversation_id, limit),
            ).fetchall()

        return list(reversed(rows))

    def get_messages(self, conversation_id):
        return [
            StoredMessage(
                role=row["role"],
                text=row["text"],
                image_bytes=self.load_image(row["image_file_name"]),
                created_at=datetime.fromisoformat(row["created_at"]),
            )
            for row in self.fetch_message_rows(conversation_id)
        ]

    def get_context_messages(self, conversation_id, limit=CONTEXT_MESSAGE_LIMIT):
        return [
            {
                "role": row["role"],
                "content": self.build_content(
                    row["text"], self.load_image(row["image_file_name"])
                ),
            }
            for row in self.fetch_message_rows(conversation_id, limit)
        ]

    def list_conversations(self):
        with self.connect() as connection:
            rows = connection.execute(
                "SELECT id, title, updated_at FROM conversations "
                "ORDER BY updated_at DESC, id DESC"
            ).fetchall()

        return [
            ConversationSummary(
                conversation_id=row["id"],
                title=row["title"],
                updated_at=datetime.fromisoformat(row["updated_at"]),
            )
            for row in rows
        ]

    def rename_conversation(self, conversation_id, new_title):
        with self.connect() as connection:
            connection.execute(
                "UPDATE conversations SET title = ? WHERE id = ?",
                (new_title, conversation_id),
            )

    def delete_conversation(self, conversation_id):
        with self.connect() as connection:
            image_rows = connection.execute(
                "SELECT image_file_name FROM messages "
                "WHERE conversation_id = ? AND image_file_name IS NOT NULL",
                (conversation_id,),
            ).fetchall()
            connection.execute(
                "DELETE FROM conversations WHERE id = ?", (conversation_id,)
            )

        for row in image_rows:
            (self.images_directory / row["image_file_name"]).unlink(missing_ok=True)
