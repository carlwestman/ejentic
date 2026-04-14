"""Unit tests for ejentic.scaffold.render.

Runs the scaffold into a tmpdir and asserts the spec §4 tree exists,
templated files are substituted, hidden files are renamed correctly,
and idempotency protection works.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from ejentic.scaffold import ScaffoldError, render


CTX = {
    "project_name": "demo",
    "org_name": "Demo Co",
    "brand_name": "Demo Co",
    "domain": "finance",
    "reporting_currency": "EUR",
}


@pytest.fixture
def rendered(tmp_path: Path) -> Path:
    target = tmp_path / "demo"
    render(target, CTX)
    return target


def test_core_tree_exists(rendered: Path) -> None:
    must_exist = [
        "CLAUDE.md",
        "README.md",
        ".gitignore",
        ".mcp.json",
        "requirements.txt",
        ".claude/settings.local.json",
        ".claude/agents/example-agent.md",
        ".claude/agents/README.md",
        ".claude/skills/brand/SKILL.md",
        ".claude/skills/brand/brand.json",
        ".claude/skills/example-skill/SKILL.md",
        ".claude/commands/ingest-context.md",
        "mcp_servers/kb/server.py",
        "mcp_servers/kb/schema.sql",
        "mcp_servers/kb/smoke_test.py",
        "mcp_servers/kb/README.md",
        "sources/README.md",
        "context/.ingest-manifest.json",
        "scripts/bootstrap_kb.py",
        "scripts/smoke_test.py",
    ]
    for rel in must_exist:
        assert (rendered / rel).exists(), f"missing: {rel}"


def test_tmpl_suffix_stripped(rendered: Path) -> None:
    for stray in rendered.rglob("*.tmpl"):
        pytest.fail(f"unrendered .tmpl file leaked: {stray}")


def test_substitution_happened(rendered: Path) -> None:
    claude = (rendered / "CLAUDE.md").read_text(encoding="utf-8")
    assert "Demo Co" in claude
    assert "finance" in claude
    assert "EUR" in claude
    # No unresolved placeholders for our known keys.
    for key in CTX:
        assert f"${{{key}}}" not in claude, f"unresolved ${{{key}}} in CLAUDE.md"


def test_mcp_json_preserves_workspace_folder(rendered: Path) -> None:
    mcp = (rendered / ".mcp.json").read_text(encoding="utf-8")
    data = json.loads(mcp)
    assert data["mcpServers"]["kb"]["cwd"] == "${workspaceFolder}"


def test_brand_json_valid_and_substituted(rendered: Path) -> None:
    data = json.loads((rendered / ".claude/skills/brand/brand.json").read_text(encoding="utf-8"))
    assert data["brand"] == "Demo Co"
    assert "colors" in data and "typography" in data


def test_ingest_manifest_is_empty(rendered: Path) -> None:
    data = json.loads((rendered / "context/.ingest-manifest.json").read_text(encoding="utf-8"))
    assert data == {"version": 1, "files": {}}


def test_gitkeeps_present_in_empty_dirs(rendered: Path) -> None:
    for rel in ["memory/.gitkeep", "context/inbox/.gitkeep",
                "context/ingested/.gitkeep", "docs/.gitkeep",
                "outputs/decks/.gitkeep", "outputs/memos/.gitkeep",
                "outputs/reports/.gitkeep", "sources/.gitkeep"]:
        assert (rendered / rel).exists(), f"missing: {rel}"


def test_no_dot_prefixed_leakage(rendered: Path) -> None:
    """Ensure the dot_ prefix was rewritten everywhere."""
    for p in rendered.rglob("dot_*"):
        # Exception: none expected at all — every dot_ should have been rewritten.
        pytest.fail(f"un-rewritten dot_ file: {p.relative_to(rendered)}")


def test_idempotency_blocks_nonempty(tmp_path: Path) -> None:
    target = tmp_path / "demo"
    render(target, CTX)
    with pytest.raises(ScaffoldError):
        render(target, CTX, force=False)


def test_force_overwrites(tmp_path: Path) -> None:
    target = tmp_path / "demo"
    render(target, CTX)
    (target / "CLAUDE.md").write_text("stomped", encoding="utf-8")
    render(target, CTX, force=True)
    assert "Demo Co" in (target / "CLAUDE.md").read_text(encoding="utf-8")


def test_cli_init_end_to_end(tmp_path: Path) -> None:
    """Invoke the CLI via subprocess to confirm console entry + argparse wiring."""
    result = subprocess.run(
        [sys.executable, "-m", "ejentic", "init", "demo",
         "--domain", "finance", "--reporting-currency", "EUR",
         "--brand-name", "Demo Co",
         "--target", str(tmp_path)],
        capture_output=True, text=True,
    )
    assert result.returncode == 0, f"stderr: {result.stderr}\nstdout: {result.stdout}"
    assert (tmp_path / "demo" / "CLAUDE.md").exists()
