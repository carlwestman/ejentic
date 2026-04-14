"""Render the templates/ tree into a target directory.

Conventions:
- Files under `ejentic/templates/` are copied into the target.
- A leading `dot_` on any path segment is rewritten to `.` at render time.
  (Example: `templates/dot_claude/agents/example-agent.md` →
  `<target>/.claude/agents/example-agent.md`.) This keeps dotfiles shipping
  cleanly via setuptools package-data.
- A `.tmpl` suffix marks a file for `string.Template.safe_substitute` rendering;
  the suffix is stripped in the output. Unknown `${...}` placeholders
  (e.g. `${workspaceFolder}`) are preserved verbatim — that's safe_substitute.
- Everything else is copied byte-for-byte.

No third-party deps. Python 3.10+ stdlib only.
"""

from __future__ import annotations

import shutil
import subprocess
from importlib.resources import files
from pathlib import Path
from string import Template


class ScaffoldError(Exception):
    pass


TEMPLATES_PKG = "ejentic.templates"
TMPL_SUFFIX = ".tmpl"
DOT_PREFIX = "dot_"


def render(target: Path, ctx: dict[str, str], force: bool = False) -> dict:
    """Render the template tree into `target`. Returns {'written': N, 'skipped': M}."""
    target = Path(target).resolve()

    if target.exists() and any(target.iterdir()) and not force:
        raise ScaffoldError(
            f"target directory is not empty: {target}\n"
            f"       pass --force to overwrite."
        )
    target.mkdir(parents=True, exist_ok=True)

    root = files(TEMPLATES_PKG)
    written = 0
    for src_rel, payload in _walk(root):
        out_rel = _rewrite_path(src_rel)
        out_path = target / out_rel
        out_path.parent.mkdir(parents=True, exist_ok=True)
        if out_rel.suffix == TMPL_SUFFIX or str(out_rel).endswith(TMPL_SUFFIX):
            # remove .tmpl suffix from final output
            stripped = out_path.with_suffix("") if out_path.suffix == TMPL_SUFFIX else Path(str(out_path)[: -len(TMPL_SUFFIX)])
            text = payload.decode("utf-8")
            rendered = Template(text).safe_substitute(ctx)
            stripped.write_text(rendered, encoding="utf-8", newline="\n")
        else:
            out_path.write_bytes(payload)
        written += 1

    _maybe_git_init(target)
    return {"written": written, "target": str(target)}


def _walk(root) -> list[tuple[Path, bytes]]:
    """Walk a Traversable tree, yielding (relative_path, bytes) for every file."""
    out: list[tuple[Path, bytes]] = []

    def visit(node, rel: Path) -> None:
        if node.is_file():
            out.append((rel, node.read_bytes()))
            return
        if node.is_dir():
            for child in node.iterdir():
                visit(child, rel / child.name)

    for child in root.iterdir():
        visit(child, Path(child.name))
    return out


def _rewrite_path(rel: Path) -> Path:
    parts = []
    for seg in rel.parts:
        if seg.startswith(DOT_PREFIX):
            parts.append("." + seg[len(DOT_PREFIX):])
        else:
            parts.append(seg)
    return Path(*parts)


def _maybe_git_init(target: Path) -> None:
    if (target / ".git").exists():
        return
    git = shutil.which("git")
    if not git:
        return
    try:
        subprocess.run(
            [git, "init", "-q", "-b", "main"],
            cwd=target,
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except (subprocess.CalledProcessError, OSError):
        pass


__all__ = ["render", "ScaffoldError"]
