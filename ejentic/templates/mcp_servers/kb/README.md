# `kb` — MCP knowledge-base server

Local SQLite + FTS5 + sqlite-vec hybrid memory store. Shared by every agent in
this workspace. All memories live in `../../memory/kb.sqlite` (committed).

## Tools (exposed as `mcp__kb__<name>`)

| Tool | Purpose |
|---|---|
| `kb_add` | Insert a memory. `content`, `tags[]`, `source`, `agent`. |
| `kb_search` | Hybrid vector + BM25, fused via RRF. `query`, `k`, `tags_any`, `tags_all`. |
| `kb_list` | Filter-browse by tag/source. Not for semantic retrieval. |
| `kb_get` | Full content by id. |
| `kb_update` | Edit content and/or tags; re-embeds on content change. |
| `kb_delete` | Remove by id. |

## Wiring

Already wired via the repo's `.mcp.json`. When you open this workspace in
Claude Code, the tools appear automatically.

## Initial setup

```
pip install -r requirements.txt
python scripts/bootstrap_kb.py
python scripts/smoke_test.py
```

## Environment

- `KB_DB_PATH` — override the SQLite path (defaults to `memory/kb.sqlite`).
- Embeddings: `BAAI/bge-small-en-v1.5` via `fastembed` (local, downloads on first use).
