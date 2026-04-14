"""Knowledge Base — local MCP server.

Thin SQLite + sqlite-vec + FTS5 hybrid memory store, exposed to Claude Code
subagents as MCP tools. Embeddings via local fastembed (no network at runtime
after the first model download).

Tools exposed (as mcp__kb__<name>):
    kb_add, kb_search, kb_list, kb_get, kb_update, kb_delete

Run standalone for the dev inspector:
    .venv/Scripts/python mcp_servers/kb/server.py
or
    mcp dev mcp_servers/kb/server.py
"""

from __future__ import annotations

import json
import os
import sqlite3
import struct
from pathlib import Path
from typing import Optional

import sqlite_vec
from mcp.server.fastmcp import FastMCP

EMBED_MODEL_NAME = "BAAI/bge-small-en-v1.5"
EMBED_DIM = 384
RRF_K = 60  # reciprocal rank fusion constant

REPO_ROOT = Path(__file__).resolve().parents[2]
DB_PATH = Path(os.environ.get("KB_DB_PATH") or (REPO_ROOT / "memory" / "kb.sqlite"))
SCHEMA_PATH = Path(__file__).parent / "schema.sql"

mcp = FastMCP("kb")

_embedder = None  # lazy


def get_embedder():
    global _embedder
    if _embedder is None:
        from fastembed import TextEmbedding

        _embedder = TextEmbedding(model_name=EMBED_MODEL_NAME)
    return _embedder


def embed_one(text: str) -> bytes:
    vec = list(next(get_embedder().embed([text])))
    return struct.pack(f"{len(vec)}f", *vec)


def get_conn() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.enable_load_extension(True)
    sqlite_vec.load(conn)
    conn.enable_load_extension(False)
    conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
    return conn


def parse_tags(raw: Optional[str]) -> list[str]:
    if not raw:
        return []
    try:
        v = json.loads(raw)
        return v if isinstance(v, list) else []
    except Exception:
        return []


def row_to_dict(row: sqlite3.Row, preview: bool = False) -> dict:
    content = row["content"]
    if preview and len(content) > 240:
        content = content[:240] + "…"
    return {
        "id": row["id"],
        "content_preview" if preview else "content": content,
        "source": row["source"],
        "tags": parse_tags(row["tags"]),
        "agent": row["agent"],
        "created_at": row["created_at"],
    }


def matches_tags(row_tags: list[str], any_: list[str], all_: list[str]) -> bool:
    rs = set(row_tags)
    if any_ and not (rs & set(any_)):
        return False
    if all_ and not set(all_).issubset(rs):
        return False
    return True


@mcp.tool()
def kb_add(
    content: str,
    tags: Optional[list[str]] = None,
    source: str = "",
    agent: str = "",
) -> dict:
    """Add a memory to the KB. Returns {id, ok}.

    Pass agent-summarized notes — never raw file dumps. Tag examples:
    "decision", "assumption", "kpi", "period:q3-2026", "competitor:acme",
    "context", "source-type:report".
    """
    tags = tags or []
    conn = get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO memories(content, source, tags, agent) VALUES(?,?,?,?)",
            (content, source or None, json.dumps(tags), agent or None),
        )
        mem_id = cur.lastrowid
        conn.execute(
            "INSERT INTO vec_memories(rowid, embedding) VALUES(?, ?)",
            (mem_id, embed_one(content)),
        )
        conn.execute(
            "INSERT INTO fts_memories(rowid, content, tags, source) VALUES(?,?,?,?)",
            (mem_id, content, " ".join(tags), source or ""),
        )
        conn.commit()
        return {"id": mem_id, "ok": True}
    finally:
        conn.close()


@mcp.tool()
def kb_search(
    query: str,
    k: int = 8,
    tags_any: Optional[list[str]] = None,
    tags_all: Optional[list[str]] = None,
) -> list[dict]:
    """Hybrid search: vector (sqlite-vec) + BM25 (FTS5), fused via RRF.

    Returns up to k results, each with id, score, content_preview, source,
    tags, agent, created_at. Use tags_any / tags_all to narrow.
    """
    tags_any = tags_any or []
    tags_all = tags_all or []
    conn = get_conn()
    try:
        over_k = max(k * 4, 20)
        vec_rows = conn.execute(
            """
            SELECT m.id, m.content, m.source, m.tags, m.agent, m.created_at,
                   v.distance
            FROM vec_memories v
            JOIN memories m ON m.id = v.rowid
            WHERE v.embedding MATCH ? AND k = ?
            ORDER BY v.distance
            """,
            (embed_one(query), over_k),
        ).fetchall()

        try:
            fts_rows = conn.execute(
                """
                SELECT m.id, m.content, m.source, m.tags, m.agent, m.created_at,
                       bm25(fts_memories) AS bm25
                FROM fts_memories
                JOIN memories m ON m.id = fts_memories.rowid
                WHERE fts_memories MATCH ?
                ORDER BY bm25
                LIMIT ?
                """,
                (query, over_k),
            ).fetchall()
        except sqlite3.OperationalError:
            fts_rows = []

        scores: dict[int, float] = {}
        rowmap: dict[int, sqlite3.Row] = {}
        for rank, r in enumerate(vec_rows):
            scores[r["id"]] = scores.get(r["id"], 0.0) + 1.0 / (RRF_K + rank)
            rowmap[r["id"]] = r
        for rank, r in enumerate(fts_rows):
            scores[r["id"]] = scores.get(r["id"], 0.0) + 1.0 / (RRF_K + rank)
            rowmap.setdefault(r["id"], r)

        ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)
        out: list[dict] = []
        for mem_id, score in ranked:
            r = rowmap[mem_id]
            row_tags = parse_tags(r["tags"])
            if not matches_tags(row_tags, tags_any, tags_all):
                continue
            d = row_to_dict(r, preview=True)
            d["score"] = round(score, 6)
            out.append(d)
            if len(out) >= k:
                break
        return out
    finally:
        conn.close()


@mcp.tool()
def kb_list(
    tags_any: Optional[list[str]] = None,
    source: str = "",
    limit: int = 50,
    offset: int = 0,
) -> list[dict]:
    """List memories filtered by tags_any / source. Newest first."""
    tags_any = tags_any or []
    conn = get_conn()
    try:
        sql = "SELECT * FROM memories"
        where, params = [], []
        if source:
            where.append("source = ?")
            params.append(source)
        if where:
            sql += " WHERE " + " AND ".join(where)
        sql += " ORDER BY created_at DESC LIMIT ? OFFSET ?"
        params.extend([max(limit * 4, limit), offset])
        rows = conn.execute(sql, params).fetchall()
        out = []
        for r in rows:
            row_tags = parse_tags(r["tags"])
            if tags_any and not (set(row_tags) & set(tags_any)):
                continue
            out.append(row_to_dict(r, preview=True))
            if len(out) >= limit:
                break
        return out
    finally:
        conn.close()


@mcp.tool()
def kb_get(id: int) -> dict:
    """Fetch a memory by id, full content."""
    conn = get_conn()
    try:
        r = conn.execute("SELECT * FROM memories WHERE id = ?", (id,)).fetchone()
        if not r:
            return {"error": f"no memory with id={id}"}
        return row_to_dict(r, preview=False)
    finally:
        conn.close()


@mcp.tool()
def kb_update(
    id: int,
    content: Optional[str] = None,
    tags: Optional[list[str]] = None,
) -> dict:
    """Update content and/or tags of an existing memory. Re-embeds if content changes."""
    conn = get_conn()
    try:
        r = conn.execute("SELECT * FROM memories WHERE id = ?", (id,)).fetchone()
        if not r:
            return {"ok": False, "error": f"no memory with id={id}"}
        new_content = content if content is not None else r["content"]
        new_tags = tags if tags is not None else parse_tags(r["tags"])
        new_source = r["source"]
        conn.execute(
            "UPDATE memories SET content=?, tags=?, updated_at=datetime('now') WHERE id=?",
            (new_content, json.dumps(new_tags), id),
        )
        conn.execute("DELETE FROM fts_memories WHERE rowid=?", (id,))
        conn.execute(
            "INSERT INTO fts_memories(rowid, content, tags, source) VALUES(?,?,?,?)",
            (id, new_content, " ".join(new_tags), new_source or ""),
        )
        if content is not None:
            conn.execute("DELETE FROM vec_memories WHERE rowid=?", (id,))
            conn.execute(
                "INSERT INTO vec_memories(rowid, embedding) VALUES(?, ?)",
                (id, embed_one(new_content)),
            )
        conn.commit()
        return {"ok": True, "id": id}
    finally:
        conn.close()


@mcp.tool()
def kb_delete(id: int) -> dict:
    """Delete a memory by id."""
    conn = get_conn()
    try:
        conn.execute("DELETE FROM memories WHERE id=?", (id,))
        conn.execute("DELETE FROM vec_memories WHERE rowid=?", (id,))
        conn.execute("DELETE FROM fts_memories WHERE rowid=?", (id,))
        conn.commit()
        return {"ok": True, "id": id}
    finally:
        conn.close()


if __name__ == "__main__":
    mcp.run()
