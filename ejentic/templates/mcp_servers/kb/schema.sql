-- Knowledge Base schema
-- SQLite + sqlite-vec (vec0) + FTS5 hybrid retrieval

CREATE TABLE IF NOT EXISTS memories (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  content TEXT NOT NULL,
  source TEXT,
  tags TEXT,                       -- JSON array, e.g. '["decision","period:q3-2026"]'
  agent TEXT,                      -- which subagent wrote it
  created_at TEXT NOT NULL DEFAULT (datetime('now')),
  updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_memories_source ON memories(source);
CREATE INDEX IF NOT EXISTS idx_memories_agent  ON memories(agent);
CREATE INDEX IF NOT EXISTS idx_memories_created ON memories(created_at);

-- Vector store: 384-dim BAAI/bge-small-en-v1.5 embeddings via fastembed.
-- rowid here is the same as memories.id.
CREATE VIRTUAL TABLE IF NOT EXISTS vec_memories USING vec0(
  embedding float[384]
);

-- Full-text BM25 index, content-linked to memories.
CREATE VIRTUAL TABLE IF NOT EXISTS fts_memories USING fts5(
  content, tags, source,
  content='memories', content_rowid='id'
);
