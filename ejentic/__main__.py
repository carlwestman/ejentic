"""ejentic — CLI to scaffold an agent organization for Claude Code.

Usage:
    ejentic init <project-name> [--domain ...] [--reporting-currency EUR]
                                [--brand-name "..."] [--force]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .scaffold import ScaffoldError, render


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="ejentic",
        description="Scaffold an agent-organization workspace for Claude Code.",
    )
    parser.add_argument("--version", action="version", version=f"ejentic {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Create a new agent-org workspace.")
    p_init.add_argument("project_name", help="Directory name to create (also the org slug).")
    p_init.add_argument(
        "--domain",
        default="generic",
        help="Domain for the org: finance, marketing, pm, legal, research, custom, or free-text. Default: generic.",
    )
    p_init.add_argument(
        "--reporting-currency",
        default="EUR",
        help="Reporting currency (e.g. EUR, SEK, USD). Default: EUR.",
    )
    p_init.add_argument(
        "--brand-name",
        default=None,
        help="Display name for the organization / brand. Defaults to --project-name titlecased.",
    )
    p_init.add_argument(
        "--force",
        action="store_true",
        help="Overwrite existing files in a non-empty target directory.",
    )
    p_init.add_argument(
        "--target",
        default=None,
        help="Parent directory to create the project in. Default: current working directory.",
    )

    args = parser.parse_args(argv)

    if args.command == "init":
        parent = Path(args.target).resolve() if args.target else Path.cwd()
        target = parent / args.project_name
        brand = args.brand_name or args.project_name.replace("-", " ").replace("_", " ").title()
        ctx = {
            "project_name": args.project_name,
            "org_name": brand,
            "brand_name": brand,
            "domain": args.domain,
            "reporting_currency": args.reporting_currency,
        }
        try:
            result = render(target, ctx, force=args.force)
        except ScaffoldError as e:
            print(f"error: {e}", file=sys.stderr)
            return 2
        _print_quickstart(target, result["written"])
        return 0

    return 0


def _print_quickstart(target: Path, written: int) -> None:
    print(f"\n[OK] Scaffold created at {target}  ({written} files written)\n")
    print("Next steps:")
    print(f"  1. cd {target}")
    print("  2. python -m venv .venv && source .venv/Scripts/activate   (macOS/Linux: source .venv/bin/activate)")
    print("  3. pip install -r requirements.txt")
    print("  4. python scripts/bootstrap_kb.py       # initializes memory/kb.sqlite")
    print("  5. python scripts/smoke_test.py         # verifies KB round-trip")
    print("  6. Open the folder in Claude Code.")
    print("  7. Edit CLAUDE.md — fill in any TBD org facts.")
    print("  8. Customize .claude/skills/brand/brand.json with real colors/fonts.")
    print("  9. Replace .claude/agents/example-agent.md with real domain agents.")
    print(" 10. Drop reference material in context/inbox/ and run /ingest-context.\n")
    print("See README.md for details.")


if __name__ == "__main__":
    raise SystemExit(main())
