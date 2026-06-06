"""SQLite-backed persistent memory store."""

from __future__ import annotations

import json
import os
import sqlite3
import time
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Generator, Optional


@dataclass
class MemoryEntry:
    id: Optional[int] = None
    name: str = ""
    description: str = ""
    memory_type: str = "project"  # user, project, feedback, reference
    content: str = ""
    metadata: dict = field(default_factory=dict)
    created_at: float = 0.0
    updated_at: float = 0.0

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "memory_type": self.memory_type,
            "content": self.content,
            "metadata": self.metadata,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }


SCHEMA = """
CREATE TABLE IF NOT EXISTS memories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    memory_type TEXT NOT NULL DEFAULT 'project',
    content TEXT NOT NULL DEFAULT '',
    metadata_json TEXT NOT NULL DEFAULT '{}',
    created_at REAL NOT NULL,
    updated_at REAL NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_memory_type ON memories(memory_type);
CREATE INDEX IF NOT EXISTS idx_name ON memories(name);
CREATE UNIQUE INDEX IF NOT EXISTS idx_name_unique ON memories(name);
"""


class MemoryStore:
    def __init__(self, db_path: Optional[str] = None):
        if db_path is None:
            db_path = os.environ.get(
                "CLAUDE_MEMORY_DB",
                str(Path.home() / ".claude" / "memory" / "memories.db"),
            )
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self):
        with self._conn() as conn:
            conn.executescript(SCHEMA)
            conn.commit()

    @contextmanager
    def _conn(self) -> Generator[sqlite3.Connection, None, None]:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()

    def save(self, entry: MemoryEntry) -> MemoryEntry:
        now = time.time()
        with self._conn() as conn:
            existing = conn.execute(
                "SELECT id FROM memories WHERE name = ?", (entry.name,)
            ).fetchone()

            if existing:
                conn.execute(
                    """UPDATE memories SET
                       description=?, memory_type=?, content=?, metadata_json=?, updated_at=?
                       WHERE name=?""",
                    (
                        entry.description,
                        entry.memory_type,
                        entry.content,
                        json.dumps(entry.metadata, ensure_ascii=False),
                        now,
                        entry.name,
                    ),
                )
                entry.id = existing["id"]
                entry.updated_at = now
            else:
                cur = conn.execute(
                    """INSERT INTO memories
                       (name, description, memory_type, content, metadata_json, created_at, updated_at)
                       VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (
                        entry.name,
                        entry.description,
                        entry.memory_type,
                        entry.content,
                        json.dumps(entry.metadata, ensure_ascii=False),
                        now,
                        now,
                    ),
                )
                entry.id = cur.lastrowid
                entry.created_at = now
                entry.updated_at = now
            conn.commit()
        return entry

    def get(self, name: str) -> Optional[MemoryEntry]:
        with self._conn() as conn:
            row = conn.execute(
                "SELECT * FROM memories WHERE name = ?", (name,)
            ).fetchone()
            if row:
                return self._row_to_entry(row)
        return None

    def list(self, memory_type: Optional[str] = None) -> list[MemoryEntry]:
        with self._conn() as conn:
            if memory_type:
                rows = conn.execute(
                    "SELECT * FROM memories WHERE memory_type = ? ORDER BY updated_at DESC",
                    (memory_type,),
                )
            else:
                rows = conn.execute("SELECT * FROM memories ORDER BY updated_at DESC")
            return [self._row_to_entry(r) for r in rows]

    def search(self, query: str) -> list[MemoryEntry]:
        with self._conn() as conn:
            rows = conn.execute(
                """SELECT * FROM memories WHERE
                   name LIKE ? OR description LIKE ? OR content LIKE ?
                   ORDER BY updated_at DESC LIMIT 50""",
                (f"%{query}%", f"%{query}%", f"%{query}%"),
            )
            return [self._row_to_entry(r) for r in rows]

    def delete(self, name: str) -> bool:
        with self._conn() as conn:
            cur = conn.execute("DELETE FROM memories WHERE name = ?", (name,))
            conn.commit()
            return cur.rowcount > 0

    def export_markdown(self, output_dir: Optional[str] = None) -> Path:
        if output_dir is None:
            output_dir = str(Path.home() / ".claude" / "memory")
        out = Path(output_dir)
        out.mkdir(parents=True, exist_ok=True)

        entries = self.list()
        index_lines = []

        for entry in entries:
            filename = f"{entry.name}.md"
            filepath = out / filename
            with open(filepath, "w") as f:
                f.write("---\n")
                f.write(f"name: {entry.name}\n")
                f.write(f"description: {entry.description}\n")
                f.write(f"metadata:\n")
                f.write(f"  type: {entry.memory_type}\n")
                f.write("---\n\n")
                f.write(entry.content)
            index_lines.append(
                f"- [{entry.description or entry.name}]({filename})"
            )

        index_path = out / "MEMORY.md"
        with open(index_path, "w") as f:
            f.write("\n".join(index_lines) + "\n")

        return out

    def clear(self):
        with self._conn() as conn:
            conn.execute("DELETE FROM memories")
            conn.commit()

    def count(self) -> int:
        with self._conn() as conn:
            return conn.execute("SELECT COUNT(*) FROM memories").fetchone()[0]

    def _row_to_entry(self, row: sqlite3.Row) -> MemoryEntry:
        return MemoryEntry(
            id=row["id"],
            name=row["name"],
            description=row["description"],
            memory_type=row["memory_type"],
            content=row["content"],
            metadata=json.loads(row["metadata_json"] or "{}"),
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )
