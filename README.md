# Claude Memory

Persistent cross-session memory system for [Claude Code](https://claude.ai/code).

Claude Code's built-in memory is project-scoped and session-isolated — memories don't carry across sessions. Claude Memory provides a persistent SQLite-backed store that survives reboots, sessions, and project changes.

## Features

- **SQLite persistence** — zero config, no server, cross-platform
- **Structured types** — user, project, feedback, reference (matching Claude Code's memory model)
- **CLI-first** — pipeable, scriptable, composable
- **Markdown export** — compatible with Claude Code's native memory format
- **Search** — full-text search across all memories
- **Context injection** — generate a compact block for prompt injection

## Install

```bash
pip install -e .
```

Or:

```bash
pip install git+https://github.com/lyhozdc9988-lab/claude-memory.git
```

## Quick start

```bash
# Save a memory
mem add my-username --type user --content "I prefer async/await over raw promises"

# Save from stdin
echo "Deploy freeze starts 2026-06-10" | mem add deploy-freeze --type project -d "June deploy freeze"

# List all memories
mem list

# Search
mem search "deploy"

# Read one
mem get my-username

# Generate context block for prompts
mem context

# Export to Claude Code compatible Markdown
mem export -o ~/.claude/memory

# Backup/restore
python -c "import json; from claude_memory import Memory; json.dump(Memory().snapshot(), open('backup.json','w'))"
mem import backup.json

# Delete
mem delete old-entry
```

## Integration with Claude Code

Add to your `CLAUDE.md`:

```markdown
## Memory

At the start of each conversation, run `mem context` to load persistent memories.
When you learn something worth remembering, save it with `mem add`.
```

Or use a startup hook in `settings.json`:

```json
{
  "hooks": {
    "SessionStart": [
      {"command": "mem context"}
    ]
  }
}
```

## Schema

| Field | Description |
|-------|-------------|
| name | Unique kebab-case identifier |
| memory_type | user / project / feedback / reference |
| content | Full memory body (markdown) |
| description | One-line summary for indexing |
| metadata | Arbitrary JSON |

## License

MIT
