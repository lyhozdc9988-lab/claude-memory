"""Tests for Claude Memory."""

import tempfile
from pathlib import Path

from claude_memory import Memory, MemoryStore


def test_save_and_get(tmp_path: Path):
    db = str(tmp_path / "test.db")
    store = MemoryStore(db)
    mem = Memory(store)

    mem.remember("test-key", "hello world", memory_type="user", description="a test")
    entry = mem.recall("test-key")

    assert entry is not None
    assert entry.content == "hello world"
    assert entry.memory_type == "user"
    assert entry.description == "a test"


def test_update_existing(tmp_path: Path):
    db = str(tmp_path / "test.db")
    mem = Memory(MemoryStore(db))

    mem.remember("key", "v1")
    mem.remember("key", "v2")
    entry = mem.recall("key")

    assert entry.content == "v2"


def test_delete(tmp_path: Path):
    db = str(tmp_path / "test.db")
    mem = Memory(MemoryStore(db))

    mem.remember("key", "value")
    assert mem.forget("key") is True
    assert mem.recall("key") is None
    assert mem.forget("key") is False


def test_list_and_search(tmp_path: Path):
    db = str(tmp_path / "test.db")
    mem = Memory(MemoryStore(db))

    mem.remember("alpha", "first", memory_type="user")
    mem.remember("beta", "second", memory_type="project")
    mem.remember("gamma", "third", memory_type="user")

    assert len(mem.all()) == 3
    assert len(mem.all("user")) == 2
    assert len(mem.find("first")) == 1
    assert len(mem.find("nonexistent")) == 0


def test_context(tmp_path: Path):
    db = str(tmp_path / "test.db")
    mem = Memory(MemoryStore(db))

    mem.remember("user-name", "test", memory_type="user", description="User detail")
    ctx = mem.context()
    assert "user-name" in ctx
    assert "User detail" in ctx


def test_snapshot_roundtrip(tmp_path: Path):
    db = str(tmp_path / "test.db")
    mem = Memory(MemoryStore(db))

    mem.remember("k1", "v1", memory_type="user", description="d1")
    mem.remember("k2", "v2", memory_type="project", description="d2")

    data = mem.snapshot()
    assert len(data) == 2

    db2 = str(tmp_path / "test2.db")
    mem2 = Memory(MemoryStore(db2))
    mem2.restore(data)

    assert mem2.recall("k1").content == "v1"
    assert mem2.recall("k2").content == "v2"


def test_export_markdown(tmp_path: Path):
    db = str(tmp_path / "test.db")
    mem = Memory(MemoryStore(db))

    mem.remember("test-mem", "hello", memory_type="user", description="Test")
    out = str(tmp_path / "export")
    mem.store.export_markdown(out)

    md_file = Path(out) / "test-mem.md"
    assert md_file.exists()
    content = md_file.read_text()
    assert "hello" in content
    assert "name: test-mem" in content
