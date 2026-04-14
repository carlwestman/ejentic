"""End-to-end KB smoke test. Runs against a temp DB so the committed KB is untouched.

Delegates to mcp_servers/kb/smoke_test.py.
"""

from __future__ import annotations

import runpy
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
target = REPO / "mcp_servers" / "kb" / "smoke_test.py"
if not target.exists():
    print(f"error: {target} not found", file=sys.stderr)
    raise SystemExit(1)

runpy.run_path(str(target), run_name="__main__")
