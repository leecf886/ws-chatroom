import sqlite3
import sys
from contextlib import closing
from datetime import UTC, datetime
from os import getenv
from pathlib import Path

from app.schemas import MessageRecord


if getattr(sys, "frozen", False):
    user_data = Path(getenv("LOCALAPPDATA") or Path.home() / "AppData" / "Local")
    DEFAULT_DB_PATH = user_data / "WSChatroom" / "chat.db"
else:
    DEFAULT_DB_PATH = Path(__file__).resolve().parents[2] / "data" / "chat.db"


class MessageRepository:
    def __init__(self, path: Path) -> None:
        self.path = path

    def initialize(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.path)) as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    nickname TEXT NOT NULL,
                    text TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            connection.commit()

    def save(self, nickname: str, text: str) -> MessageRecord:
        created_at = datetime.now(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")
        with closing(sqlite3.connect(self.path)) as connection:
            cursor = connection.execute(
                "INSERT INTO messages (nickname, text, created_at) VALUES (?, ?, ?)",
                (nickname, text, created_at),
            )
            message = MessageRecord(
                id=cursor.lastrowid, nickname=nickname, text=text, created_at=created_at
            )
            connection.commit()
        return message

    def recent(self) -> list[MessageRecord]:
        with closing(sqlite3.connect(self.path)) as connection:
            connection.row_factory = sqlite3.Row
            rows = connection.execute(
                "SELECT id, nickname, text, created_at FROM messages ORDER BY id DESC LIMIT 100"
            ).fetchall()
        return [MessageRecord.model_validate(dict(row)) for row in reversed(rows)]
