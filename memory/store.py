import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from config.settings import settings


@dataclass(frozen=True)
class Fact:
    id: int
    content: str
    created_at: str


class MemoryStore:
    def __init__(self, path: Path) -> None:
        self._path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        with self._connection() as conn:
            conn.execute(
                "CREATE TABLE IF NOT EXISTS facts ("
                "id INTEGER PRIMARY KEY AUTOINCREMENT, "
                "content TEXT NOT NULL, "
                "created_at TEXT NOT NULL)"
            )

    @contextmanager
    def _connection(self):
        conn = sqlite3.connect(self._path)
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def add(self, content: str) -> int:
        text = content.strip()
        with self._connection() as conn:
            existing = conn.execute(
                "SELECT id FROM facts WHERE lower(content) = lower(?)", (text,)
            ).fetchone()
            if existing:
                return existing[0]
            cursor = conn.execute(
                "INSERT INTO facts (content, created_at) VALUES (?, ?)",
                (text, datetime.now().isoformat(timespec="seconds")),
            )
            return cursor.lastrowid

    def all_facts(self, limit: int = 30) -> list[Fact]:
        with self._connection() as conn:
            rows = conn.execute(
                "SELECT id, content, created_at FROM facts ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
        return [Fact(*row) for row in rows]

    def search(self, query: str, limit: int = 10) -> list[Fact]:
        terms = [t for t in query.lower().split() if len(t) >= 3] or [query.strip().lower()]
        if not terms[0]:
            return self.all_facts(limit)
        clause = " OR ".join("lower(content) LIKE ?" for _ in terms)
        params = [f"%{t}%" for t in terms] + [limit]
        with self._connection() as conn:
            rows = conn.execute(
                f"SELECT id, content, created_at FROM facts WHERE {clause} ORDER BY id DESC LIMIT ?",
                params,
            ).fetchall()
        return [Fact(*row) for row in rows]

    def delete_matching(self, query: str) -> int:
        terms = [t for t in query.lower().split() if len(t) >= 3] or [query.strip().lower()]
        if not terms[0]:
            return 0
        clause = " OR ".join("lower(content) LIKE ?" for _ in terms)
        with self._connection() as conn:
            cursor = conn.execute(f"DELETE FROM facts WHERE {clause}", [f"%{t}%" for t in terms])
            return cursor.rowcount

    def as_prompt(self, limit: int | None = None) -> str:
        facts = self.all_facts(limit or settings.memory_prompt_limit)
        if not facts:
            return ""
        lines = "\n".join(f"- {fact.content}" for fact in reversed(facts))
        return f"\n\nFacts the user asked you to remember:\n{lines}"


memory_store = MemoryStore(Path(settings.data_dir) / "jarvis.db")