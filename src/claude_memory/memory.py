"""High-level memory API for common operations."""

from __future__ import annotations

from typing import Optional

from .store import MemoryEntry, MemoryStore


class Memory:
    def __init__(self, store: Optional[MemoryStore] = None):
        self.store = store or MemoryStore()

    def remember(
        self,
        name: str,
        content: str,
        memory_type: str = "project",
        description: str = "",
        metadata: Optional[dict] = None,
    ) -> MemoryEntry:
        entry = MemoryEntry(
            name=name,
            description=description,
            memory_type=memory_type,
            content=content,
            metadata=metadata or {},
        )
        return self.store.save(entry)

    def recall(self, name: str) -> Optional[MemoryEntry]:
        return self.store.get(name)

    def forget(self, name: str) -> bool:
        return self.store.delete(name)

    def all(self, memory_type: Optional[str] = None) -> list[MemoryEntry]:
        return self.store.list(memory_type)

    def find(self, query: str) -> list[MemoryEntry]:
        return self.store.search(query)

    def context(self) -> str:
        """Generate a compact context string for injection into prompts."""
        entries = self.store.list()
        if not entries:
            return ""

        lines = ["[PERSISTENT MEMORY]"]
        for e in entries:
            emoji = {"user": "👤", "project": "📋", "feedback": "💬", "reference": "🔗"}.get(
                e.memory_type, "📌"
            )
            lines.append(f"{emoji} [{e.memory_type}] {e.name}")
            if e.description:
                lines.append(f"   {e.description}")
        return "\n".join(lines)

    def snapshot(self) -> list[dict]:
        return [e.to_dict() for e in self.store.list()]

    def restore(self, data: list[dict]):
        for item in data:
            entry = MemoryEntry(
                name=item["name"],
                description=item.get("description", ""),
                memory_type=item.get("memory_type", "project"),
                content=item.get("content", ""),
                metadata=item.get("metadata", {}),
            )
            self.store.save(entry)
