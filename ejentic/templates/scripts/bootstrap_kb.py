"""Initialize memory/kb.sqlite by applying mcp_servers/kb/schema.sql.

Idempotent: re-running on an existing DB is safe (schema uses IF NOT EXISTS).
"""

from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
DB = REPO / "memory" / "kb.sqlite"
SCHEMA = REPO / "mcp_servers" / "kb" / "schema.sql"


def main() -> int:
    DB.parent.mkdir(parents=True, exist_ok=True)
    try:
        import sqlite_vec  # type: ignore
    except ImportError:
        print(
            "error: sqlite-vec is not installed. Run `pip install -r requirements.txt` first.",
            file=sys.stderr,
        )
        return 1

    conn = sqlite3.connect(DB)
    try:
        conn.enable_load_extension(True)
        sqlite_vec.load(conn)
        conn.enable_load_extension(False)
        conn.executescript(SCHEMA.read_text(encoding="utf-8"))
        conn.commit()
    finally:
        conn.close()
    print(f"[ok] KB initialized at {DB}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
