"""Smoke-test the KB server tool functions directly (no MCP transport).

Imports server.py and exercises kb_add / kb_search / kb_get / kb_update /
kb_list / kb_delete against a temporary DB. Exits non-zero on failure.
"""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

THIS = Path(__file__).resolve().parent
os.environ["KB_DB_PATH"] = str(Path(tempfile.gettempdir()) / "kb_smoke.sqlite")
db = Path(os.environ["KB_DB_PATH"])
if db.exists():
    db.unlink()

sys.path.insert(0, str(THIS))
import server  # noqa: E402

add = server.kb_add
search = server.kb_search
get = server.kb_get
update = server.kb_update
lst = server.kb_list
delete = server.kb_delete


def assert_eq(actual, expected, label):
    if actual != expected:
        print(f"FAIL {label}: expected {expected!r}, got {actual!r}")
        sys.exit(1)
    print(f"  ok  {label}")


def assert_true(cond, label):
    if not cond:
        print(f"FAIL {label}")
        sys.exit(1)
    print(f"  ok  {label}")


print("== kb_add ==")
r1 = add(
    content="Primary KPI for H1 2026: reach 10k weekly active users across the core product surface.",
    tags=["kpi", "decision", "period:h1-2026"],
    source="docs/okrs/2026-h1.md",
    agent="example-agent",
)
assert_eq(r1["ok"], True, "add #1 ok")
assert_true(isinstance(r1["id"], int), "add #1 returned id")

r2 = add(
    content="Competitor Acme launched a free tier in March 2026; differentiation is deeper integrations, not price.",
    tags=["context", "competitor", "competitor:acme", "source-type:report"],
    source="context/inbox/market-snapshot-2026-03.pdf",
    agent="ingest-context",
)
assert_true(r2["ok"], "add #2 ok")

r3 = add(
    content="Open risk: no signed DPA with our top-3 customer; legal review blocked on their side.",
    tags=["risk", "note"],
    source="outputs/memos/2026-04-10_open-risks.md",
    agent="example-agent",
)
assert_true(r3["ok"], "add #3 ok")

print("== kb_search (vector + bm25 hybrid) ==")
hits = search(query="weekly active users goal", k=3)
assert_true(len(hits) >= 1, "search returned at least 1 hit")
assert_true(any("10k" in h["content_preview"] for h in hits), "KPI in results")
print(f"  top hit score={hits[0]['score']}, id={hits[0]['id']}")

print("== kb_search with tag filter ==")
hits2 = search(query="competitor", k=5, tags_any=["risk"])
ids2 = [h["id"] for h in hits2]
assert_true(r3["id"] in ids2, "risk tag filter matches risk memory")
assert_true(r1["id"] not in ids2, "KPI memory excluded by tag filter")

print("== kb_list ==")
all_rows = lst(limit=10)
assert_true(len(all_rows) == 3, f"list returned 3 rows (got {len(all_rows)})")

print("== kb_get ==")
got = get(id=r1["id"])
assert_eq(got["id"], r1["id"], "get returns correct id")
assert_true("10k weekly active" in got["content"], "get returns full content")
assert_true("kpi" in got["tags"], "get returns tags")

print("== kb_update ==")
upd = update(
    id=r1["id"],
    content="REVISED primary KPI for H1 2026: 12k weekly active users (upgraded from 10k after March overperformance).",
    tags=["kpi", "decision", "period:h1-2026", "revised"],
)
assert_true(upd["ok"], "update ok")
got2 = get(id=r1["id"])
assert_true("REVISED" in got2["content"], "update content persisted")
assert_true("revised" in got2["tags"], "update tags persisted")

hits3 = search(query="12k weekly active users", k=3)
assert_true(any(h["id"] == r1["id"] for h in hits3), "revised content found by new query")

print("== kb_delete ==")
d = delete(id=r2["id"])
assert_true(d["ok"], "delete ok")
all_rows2 = lst(limit=10)
assert_eq(len(all_rows2), 2, "list shows 2 after delete")
assert_true(get(id=r2["id"]).get("error"), "deleted memory returns error on get")

print("\nALL SMOKE TESTS PASSED")
