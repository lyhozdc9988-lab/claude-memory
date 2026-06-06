"""Command-line interface for Claude Memory."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime

from .memory import Memory
from .store import MemoryEntry, MemoryStore


def _format_entry(e: MemoryEntry) -> str:
    ts = ""
    if e.updated_at:
        ts = datetime.fromtimestamp(e.updated_at).strftime("%Y-%m-%d %H:%M")
    return f"[{e.memory_type}] {e.name}  ({ts})\n  {e.description}"


def cmd_add(args):
    mem = Memory()
    content = args.content
    if not content and not sys.stdin.isatty():
        content = sys.stdin.read().strip()
    if not content:
        print("Error: --content required or pipe content via stdin", file=sys.stderr)
        sys.exit(1)
    entry = mem.remember(
        name=args.name,
        content=content,
        memory_type=args.type,
        description=args.description or "",
    )
    print(f"Saved: {_format_entry(entry)}")


def cmd_get(args):
    mem = Memory()
    entry = mem.recall(args.name)
    if entry:
        print(entry.content)
    else:
        print(f"Memory '{args.name}' not found.", file=sys.stderr)
        sys.exit(1)


def cmd_list(args):
    mem = Memory()
    entries = mem.all(memory_type=args.type or None)
    if not entries:
        print("(empty)")
        return
    for e in entries:
        print(_format_entry(e))


def cmd_search(args):
    mem = Memory()
    entries = mem.find(args.query)
    if not entries:
        print("No matches.")
        return
    for e in entries:
        print(_format_entry(e))


def cmd_delete(args):
    mem = Memory()
    ok = mem.forget(args.name)
    print("Deleted." if ok else f"Memory '{args.name}' not found.")


def cmd_context(args):
    mem = Memory()
    ctx = mem.context()
    print(ctx or "(no memories stored)")


def cmd_export(args):
    mem = Memory()
    path = mem.store.export_markdown(args.output)
    print(f"Exported to {path}")


def cmd_import(args):
    with open(args.file) as f:
        data = json.load(f)
    mem = Memory()
    mem.restore(data)
    print(f"Imported {len(data)} entries.")


def cmd_status(args):
    mem = Memory()
    count = mem.store.count()
    types = {}
    for e in mem.all():
        types[e.memory_type] = types.get(e.memory_type, 0) + 1
    print(f"Total memories: {count}")
    for t, c in sorted(types.items()):
        print(f"  {t}: {c}")


def main():
    parser = argparse.ArgumentParser(
        description="Claude Memory — persistent cross-session memory"
    )
    sub = parser.add_subparsers(dest="command")

    p_add = sub.add_parser("add", help="Save a new memory")
    p_add.add_argument("name", help="Short kebab-case identifier")
    p_add.add_argument("--content", "-c", help="Memory content (or pipe via stdin)")
    p_add.add_argument("--type", "-t", default="project",
                       choices=["user", "project", "feedback", "reference"])
    p_add.add_argument("--description", "-d", help="One-line summary")
    p_add.set_defaults(func=cmd_add)

    p_get = sub.add_parser("get", help="Retrieve a memory by name")
    p_get.add_argument("name")
    p_get.set_defaults(func=cmd_get)

    p_list = sub.add_parser("list", help="List all memories")
    p_list.add_argument("--type", "-t", choices=["user", "project", "feedback", "reference"])
    p_list.set_defaults(func=cmd_list)

    p_search = sub.add_parser("search", help="Search memories")
    p_search.add_argument("query")
    p_search.set_defaults(func=cmd_search)

    p_del = sub.add_parser("delete", help="Delete a memory")
    p_del.add_argument("name")
    p_del.set_defaults(func=cmd_delete)

    p_ctx = sub.add_parser("context", help="Print context block for prompt injection")
    p_ctx.set_defaults(func=cmd_context)

    p_exp = sub.add_parser("export", help="Export memories as Markdown files")
    p_exp.add_argument("--output", "-o", help="Output directory")
    p_exp.set_defaults(func=cmd_export)

    p_imp = sub.add_parser("import", help="Import memories from JSON file")
    p_imp.add_argument("file", help="JSON file path")
    p_imp.set_defaults(func=cmd_import)

    p_status = sub.add_parser("status", help="Show memory statistics")
    p_status.set_defaults(func=cmd_status)

    args = parser.parse_args()
    if args.command is None:
        parser.print_help()
        sys.exit(0)
    args.func(args)


if __name__ == "__main__":
    main()
