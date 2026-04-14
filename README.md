# ejentic

**Scaffold an agent organization for Claude Code.**

`ejentic` (from *agentic*, हिन्दी) generates a ready-to-commit workspace where a
team of Claude Code subagents collaborate on your domain's work — finance,
marketing, product, legal, research, ops, support, anything — sharing a single
persistent knowledge base, a brand, and a common set of conventions.

One CLI call produces a working MCP memory server, an ingestion pipeline, a
brand skill, and one generic example of each primitive (agent, skill, slash
command). You replace the examples with real ones; the bones stay.

```bash
pip install -e .
ejentic init acme-finance --domain finance --reporting-currency EUR --brand-name "Acme"
cd acme-finance
python -m venv .venv && source .venv/Scripts/activate     # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python scripts/bootstrap_kb.py
python scripts/smoke_test.py
# Open in Claude Code — the mcp__kb__* tools are wired automatically.
```

---

## Table of contents

1. [Why ejentic exists](#why-ejentic-exists)
2. [Design principles](#design-principles)
3. [What gets generated](#what-gets-generated)
4. [The four primitives](#the-four-primitives-agents-skills-commands-kb)
5. [The knowledge base, in depth](#the-knowledge-base-in-depth)
6. [Sources vs context vs outputs](#sources-vs-context-vs-outputs)
7. [Ingestion: `/ingest-context`](#ingestion-ingest-context)
8. [Brand guardrails](#brand-guardrails)
9. [Using the scaffold for your organization](#using-the-scaffold-for-your-organization)
10. [Customizing and extending the templates](#customizing-and-extending-the-templates)
11. [Operational notes](#operational-notes)
12. [Development](#development)

---

## Why ejentic exists

A single Claude Code session with no memory is a chat assistant. A single
Claude Code session with *persistent, shared* memory is the beginning of an
organization.

If you give every subagent in a repo access to the same searchable pool of
decisions, assumptions, facts, and context — and you teach each agent the
same conventions for writing to and reading from that pool — you get
something qualitatively different from "an LLM helping with one task":

- **Week-two Claude knows what week-one Claude decided.** No re-explaining.
- **Agents hand off cleanly.** The modeler's assumptions are visible to the
  memo-writer; the memo-writer's framing is visible to the deck-writer.
- **Onboarding a new agent means one file**, not rewiring the whole repo.
- **The KB travels in git.** The team's collective memory is a versioned,
  reviewable artifact — not a cloud silo, not a vendor lock-in.

ejentic is a generator for that pattern. It was extracted from a working
finance workspace (`AP_FPA`) and generalized so it works for any domain.

### Non-goals

- Not a hosted platform. Everything runs locally.
- Not a replacement for Claude Code — it generates a workspace *for* it.
- Not opinionated about your domain. It ships *one* generic example of
  each primitive; you write the domain-specific ones.
- No multi-user auth, no cloud sync. The KB is a local SQLite file that
  you commit.

---

## Design principles

These are baked into every generated workspace. Read them once; they explain
most of the layout below.

1. **Memory is the backbone.** Every agent reads from and writes to the
   same KB. No per-agent silos.
2. **Sources are ground truth; outputs are derived; context is digested.**
   Never mix the three. (See §[Sources vs context vs outputs](#sources-vs-context-vs-outputs).)
3. **The KB stores agent-summarized facts and decisions — not raw
   document dumps.** One memory = one idea.
4. **Skills are playbooks. Agents are roles. Commands are verbs.** The
   user triggers commands; the router picks agents; both invoke skills.
5. **Opinionated structure, empty domain layer.** The scaffold ships bones
   and a toy example of each primitive. You replace the toys.
6. **Brand-aware outputs by default.** Every external-facing artifact
   passes through a brand skill before delivery.
7. **Committed KB; gitignored sources.** The team's collective memory
   ships in git. Sensitive inputs don't.

---

## What gets generated

```
<project>/
├── CLAUDE.md                        # workspace guide, loaded into every session
├── README.md                        # quickstart for the generated project
├── .gitignore                       # sources/ + outputs/ excluded; memory/ kept
├── .mcp.json                        # wires the KB MCP server into Claude Code
├── requirements.txt                 # mcp[cli], sqlite-vec, fastembed
│
├── .claude/
│   ├── settings.local.json          # permissions stub
│   ├── agents/
│   │   ├── example-agent.md         # generic template — copy to add real agents
│   │   └── README.md                # how-to for authoring agents
│   ├── skills/
│   │   ├── brand/
│   │   │   ├── SKILL.md             # brand playbook + delivery checklist
│   │   │   └── brand.json           # machine-readable colors/fonts/logo/tagline
│   │   └── example-skill/
│   │       └── SKILL.md             # generic skill template
│   └── commands/
│       └── ingest-context.md        # /ingest-context — digest inbox → KB
│
├── mcp_servers/
│   └── kb/
│       ├── server.py                # FastMCP server: kb_add/search/list/get/update/delete
│       ├── schema.sql               # memories + vec_memories (vec0) + fts_memories (FTS5)
│       ├── smoke_test.py            # round-trip against a temp DB
│       └── README.md
│
├── memory/
│   └── kb.sqlite                    # committed — shared org memory (created by bootstrap)
│
├── sources/                         # gitignored — ground-truth inputs, agents only READ
│   └── README.md                    # "never write here" rules
│
├── context/                         # digested into KB
│   ├── inbox/                       # drop zone for new reference material
│   ├── ingested/                    # optional archive of processed files
│   └── .ingest-manifest.json        # hashes + kb_ids per ingested file (idempotency)
│
├── docs/                            # committed specs, architecture notes
│
├── outputs/                         # gitignored — generated artifacts
│   ├── decks/                       # YYYY-MM-DD_<topic>.pptx
│   ├── memos/                       # YYYY-MM-DD_<topic>.md
│   └── reports/                     # YYYY-MM-DD_<topic>.<ext>
│
└── scripts/
    ├── bootstrap_kb.py              # applies schema.sql to memory/kb.sqlite
    └── smoke_test.py                # end-to-end KB round-trip
```

30 files. ~4 KB of code you didn't have to write, and ~1 KB you now get to
delete and replace.

---

## The four primitives: agents, skills, commands, KB

Claude Code's extensibility rests on three authoring primitives plus one
shared state store. ejentic structures all four.

| Primitive | Lives in | Used for | Who triggers it |
|---|---|---|---|
| **Agent** | `.claude/agents/<name>.md` | A *role* — "who does what." | The router (auto) or the user ("use the X agent"). |
| **Skill** | `.claude/skills/<name>/SKILL.md` | A *playbook* — reusable procedure with a checklist. | The router picks it up when the description matches; agents can invoke explicitly. |
| **Command** | `.claude/commands/<name>.md` | A *verb* — explicit user trigger. | The user types `/<name>`. |
| **KB** | `memory/kb.sqlite` via MCP | *State* — persistent facts, decisions, context. | Every agent, every skill, every command. |

**Mental model**: the user types a command or asks a question. The router
picks an agent based on the request. The agent consults the KB, reads
relevant skills, reads `sources/`, produces an `outputs/` artifact, and
writes a memory back to the KB summarizing what happened. The next agent
— same session or next week — starts from a warmer context.

### Why this separation

- Roles, playbooks, and verbs decompose cleanly. You don't end up with
  2,000-line mega-agents; you end up with a 100-line agent that invokes
  three skills.
- Skills are reusable across agents. "Brand checklist" doesn't belong to
  the deck-writer — it belongs to anyone shipping external-facing output.
- Slash commands are for user-facing workflows you want to execute
  intentionally (like `/ingest-context`), not for every capability.
- The KB is the one piece of mutable state. Everything else is code and
  prompts, versioned in git.

---

## The knowledge base, in depth

The KB is a local SQLite database served over [MCP](https://modelcontextprotocol.io).
It's what makes cross-agent, cross-session collaboration work.

### Storage

Three tables, all in `memory/kb.sqlite`:

| Table | Kind | Purpose |
|---|---|---|
| `memories` | regular | `id, content, source, tags (JSON), agent, created_at, updated_at`. The canonical row. |
| `vec_memories` | `vec0` virtual table | 384-dim dense embeddings of `content`, via `BAAI/bge-small-en-v1.5` through `fastembed`. |
| `fts_memories` | FTS5 virtual table | BM25 index over `content`, `tags`, `source`. Content-linked to `memories`. |

On every `kb_add`, all three rows are written atomically. On `kb_update`,
the FTS row is rebuilt and the vector row is rebuilt *only* if `content`
changed (embeddings are expensive).

### Retrieval: hybrid RRF

`kb_search` runs both indexes in parallel and fuses them with
[Reciprocal Rank Fusion](https://plg.uwaterloo.ca/~gvcormac/cormacksigir09-rrf.pdf):

```
score(id) = Σ  1 / (RRF_K + rank_i(id))
            i
```

…where each retrieval system contributes `1 / (60 + rank_within_that_system)`.
Vector captures semantic similarity ("revenue forecast" ≈ "top-line
projection"); BM25 captures exact keywords and named entities that
embeddings often miss. RRF is a dumb-but-excellent fusion: no tuning, no
learned weights, robust to either side failing silently.

Tag filters (`tags_any`, `tags_all`) are applied *after* fusion as a
post-filter. This keeps retrieval recall high and filtering precise.

### Tools exposed over MCP

All appear in Claude Code as `mcp__kb__<name>`:

| Tool | Purpose |
|---|---|
| `kb_add` | Insert a memory. `content`, `tags[]`, `source`, `agent`. Returns `{id, ok}`. |
| `kb_search` | Hybrid vector + BM25, fused via RRF. `query`, `k`, `tags_any`, `tags_all`. |
| `kb_list` | Filter-browse by `tags_any` / `source`. Not for semantic retrieval — for admin browsing. |
| `kb_get` | Full content by id. |
| `kb_update` | Edit content and/or tags; re-embeds if content changes. |
| `kb_delete` | Remove by id. |

### Why SQLite

- **No server.** No port, no auth layer, no "is the vector DB up?"
- **Commits cleanly.** `git add memory/kb.sqlite` is a valid diff. You can
  review KB deltas in a PR. You can `git revert` a bad ingestion run.
- **Portable.** One file. Works on Windows, Mac, Linux. Works inside a
  devcontainer. Works on a plane.
- **Fast enough.** `vec0` handles tens of thousands of rows trivially. FTS5
  is the same full-text engine behind major production deployments.
- **Escape hatches.** SQLite → Postgres/pgvector is a day of work, not a
  rewrite.

### Why this embedding model

`BAAI/bge-small-en-v1.5` is 384 dimensions, ~130 MB on disk, runs CPU-only
via `fastembed` (ONNX Runtime). It sits near the top of [MTEB](https://huggingface.co/spaces/mteb/leaderboard)
for small open models. For a private, local-first KB this is the right
trade-off: good retrieval quality, no API cost, no network at query time
after the first model download, reasonable memory footprint.

### KB protocol every agent follows

Enforced by the generated `CLAUDE.md`:

**Before each task** — `kb_search` with relevant tags and a natural-language
query. Examples:

```python
kb_search("revenue forecast Q3 2026",
          tags_any=["assumption","forecast"])
kb_search("competitor Acme positioning",
          tags_any=["competitor","competitor:acme"])
kb_search("org context reporting currency",
          tags_any=["org-context"])
```

**After each task** — summarize what changed and `kb_add`:

```python
kb_add(
    content="Decision: ship the payments integration behind a kill-switch "
            "for week 1. Rationale: unknown blast radius on paid plans. "
            "Reviewer: user. Owner: platform team.",
    tags=["decision","risk","period:q2-2026","project:payments"],
    source="outputs/memos/2026-04-14_launch-plan.md",
    agent="product-lead",
)
```

**Rules** (baked into `CLAUDE.md`):

- Agent-summarized notes only — never raw file dumps, raw Excel cells, or
  full PDF contents. If the KB ends up as a dumping ground, search quality
  collapses.
- One memory = one fact, decision, or coherent paragraph. Don't pile.
- Always include period and scope tags where applicable.
- Always include `source=` if the memory derives from a file.

### Tag taxonomy (generic; extend per domain)

| Namespace | Examples |
|---|---|
| **Type** | `decision`, `assumption`, `kpi`, `risk`, `note`, `context`, `org-context`, `architecture` |
| **Period** | `period:q3-2026`, `period:fy-2025`, `period:ytd-2026` |
| **Topic** | `industry`, `competitor`, `product`, `team`, `customer`, `regulatory`, `glossary`, `meeting`, `partner`, `legal`, `tech` |
| **Entity** | `competitor:<name>`, `customer:<name>`, `partner:<name>`, `person:<name>` |
| **Scope** | `project:<name>`, `campaign:<name>`, `workstream:<name>` |
| **Source type** | `source-type:report`, `source-type:notes`, `source-type:spec`, `source-type:transcript` |
| **Deliverable** | `deliverable:<artifact>` |

The namespace discipline (`<namespace>:<value>`) is what makes tag filters
work predictably. Add new tags freely; add new namespaces deliberately
(and update `CLAUDE.md` when you do).

---

## Sources vs context vs outputs

The single most important distinction in an ejentic workspace. It
determines what an agent is allowed to read, write, summarize, and commit.

### `sources/` — ground truth, read-only, gitignored

Files agents **open** during a task as authoritative input: live
spreadsheets, signed contracts, audited filings, CSV exports from
upstream systems, term sheets, raw customer data.

- **Agents never write here.** Derived artifacts go to `outputs/`.
- **Never paste contents verbatim** into the KB or an output. Summarize.
- Gitignored because it's typically sensitive. The scaffold's `.gitignore`
  excludes the whole directory.

### `context/inbox/` — reference material, digested into KB

Reports, competitor profiles, glossaries, meeting notes, industry
briefings, partner specs — anything where the *ideas* matter more than
the raw file. You drop files here and run `/ingest-context`.

The command reads each file, summarizes it into one memory per distinct
idea, tags them, `kb_add`s, and tracks hashes in
`context/.ingest-manifest.json` so re-runs are idempotent.

### `outputs/` — derived artifacts, gitignored

Decks, memos, reports, dashboards, models that agents *produce*. Named
`YYYY-MM-DD_<topic>.<ext>`, stamped inside with date + source filenames
for auditability.

### The shorthand

> Live cap-table Excel → `sources/`. Industry report PDF → `context/inbox/`.
> Investor update memo you just wrote → `outputs/memos/`. The decision
> "we're raising at €40M pre" → `kb_add`.

---

## Ingestion: `/ingest-context`

The slash command that turns dropped files into searchable memories.

### Flow

1. User drops PDFs, markdown, transcripts, spreadsheets, `.docx` into
   `context/inbox/`.
2. User types `/ingest-context`.
3. The command loads `context/.ingest-manifest.json`, globs
   `context/inbox/**` and `docs/**`, classifies each file as NEW /
   CHANGED / UNCHANGED by mtime + size.
4. For each new or changed file: reads (using `pdf`, `xlsx`, `docx`
   skills if installed), summarizes into **one memory per distinct
   idea**, tags with `context` + topic + period + entity + source-type,
   calls `kb_add` for each.
5. Updates the manifest with hashes + written kb_ids.
6. Prints a per-file summary.

### Why this shape

- **One memory per idea, not per file.** A 12-page industry report
  should become 8–12 memories — decisions, facts, figures-with-context.
  Dumping the whole PDF as one memory makes it unsearchable.
- **Idempotent.** Re-running on an unchanged inbox is a no-op. Change
  detection is by mtime + size (the spec calls for optional sha256 in
  the manifest).
- **Re-ingest overwrites.** If a file changes, the old manifest entry is
  replaced. Superseded memories can be cleaned up via `kb_list` +
  `kb_delete` when the user cares; we don't try to track versions in the
  manifest.
- **Errors don't abort.** One bad PDF doesn't kill the run — it gets
  logged and skipped.

---

## Brand guardrails

Every scaffold ships a `brand` skill because *most* external-facing output
quality problems are brand consistency problems, and "remember to follow
brand" is a reliably forgettable instruction.

Two files:

- `.claude/skills/brand/SKILL.md` — tone of voice, colors, typography,
  logo rules, tagline, hashtag, and a **delivery checklist** that runs
  before any external-facing artifact ships.
- `.claude/skills/brand/brand.json` — machine-readable companion. Any
  code that generates `.pptx`, charts, dashboards, or styled HTML
  *reads from this file* rather than hardcoding hex values. That means
  updating one file re-skins every artifact going forward.

The generated `CLAUDE.md` enforces:

> Read the brand skill before producing decks, memos, one-pagers,
> dashboards, emails, or social posts. Run the checklist before delivery.
> Internal-only working files are exempt.

The CLI populates `brand.json` with your `--brand-name` and placeholder
colors/fonts; you fill in the rest.

---

## Using the scaffold for your organization

### Step 1 — run the CLI

```bash
ejentic init <project-name> \
    --domain "finance | marketing | pm | legal | research | <free-text>" \
    --reporting-currency EUR \
    --brand-name "Your Org"
```

| Flag | Purpose |
|---|---|
| `<project-name>` | Directory to create. Also used as the slug. |
| `--domain` | Your functional area. Fills in `CLAUDE.md` framing. Free-text. |
| `--reporting-currency` | Finance-flavored default. Ignore for non-finance domains. |
| `--brand-name` | Display name used in the brand skill and docs. |
| `--target <path>` | Parent directory to create the project in. Default: cwd. |
| `--force` | Overwrite files in a non-empty target. |

### Step 2 — bootstrap the KB

```bash
cd <project>
python -m venv .venv
source .venv/Scripts/activate        # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt      # mcp[cli], sqlite-vec, fastembed
python scripts/bootstrap_kb.py       # creates memory/kb.sqlite
python scripts/smoke_test.py         # round-trips add/search/get/update/delete
```

The first KB write downloads the `BAAI/bge-small-en-v1.5` model (~130 MB)
into fastembed's cache directory. Subsequent runs are offline.

### Step 3 — open in Claude Code

The generated `.mcp.json` tells Claude Code to launch the KB server with
`python -m mcp_servers.kb.server` from the workspace root. On opening the
folder, the `mcp__kb__*` tools appear automatically. Confirm with a quick
`kb_search` call.

### Step 4 — fill in the org context

Edit `CLAUDE.md` — replace `_TBD_` markers with real facts (stage, fiscal
calendar, headcount, stakeholders). These become the foundational context
every agent reads.

Optionally, `kb_add` the same facts with tag `org-context` so they show up
in semantic search too.

### Step 5 — make the brand real

Edit `.claude/skills/brand/brand.json` — your actual colors, fonts, logo
paths, tagline, hashtag. Drop logo files into
`.claude/skills/brand/assets/`. Edit `SKILL.md` to capture tone of voice
and any domain-specific rules.

### Step 6 — define real agents

Copy `.claude/agents/example-agent.md` to named files. For each:

- `name:` kebab-case, matches filename.
- `description:` **one line, starting with a trigger verb** ("Build",
  "Draft", "Reconcile"). This is what the router matches against.
- `tools:` usually `["*"]`; narrow if you need isolation.
- Body: Role, Inputs, KB protocol, Outputs, Playbook.

Suggested starter sets per domain:

| Domain | Suggested agents |
|---|---|
| **Finance / FP&A** | `fpa-modeler`, `investor-deck-writer`, `data-room-curator`, `variance-analyst` |
| **Marketing / Growth** | `content-strategist`, `campaign-brief-writer`, `landing-page-copywriter`, `attribution-analyst` |
| **Product** | `prd-writer`, `user-research-synthesizer`, `release-notes-drafter`, `roadmap-curator` |
| **Legal** | `contract-reviewer`, `policy-drafter`, `compliance-checker`, `redline-summarizer` |
| **Research** | `lit-reviewer`, `experiment-designer`, `data-summarizer`, `paper-drafter` |
| **Support / CX** | `ticket-triager`, `macro-writer`, `escalation-summarizer`, `voice-of-customer` |

Add them to the `Subagents` table in `CLAUDE.md` so the workspace guide is
self-describing.

### Step 7 — define real skills

Copy `.claude/skills/example-skill/SKILL.md` to named folders. A skill is
a playbook, not a role — "write a board memo", "run a DCF", "draft a
launch announcement." If two agents would both benefit from a procedure,
it's a skill.

### Step 8 — ingest reference material

Drop anything you'd want an agent to "know but not open every time" into
`context/inbox/`: industry reports, customer interviews, competitor
briefs, glossaries, strategy docs. Run `/ingest-context`. Verify with a
sample `kb_search`.

### Step 9 — commit

```bash
git add .
git commit -m "Bootstrap workspace"
```

`memory/kb.sqlite` ships in the commit. The team memory is now a
versioned artifact.

---

## Customizing and extending the templates

Everything under `ejentic/templates/` is the generator's input. Conventions:

### File naming

- `dot_<name>` in the template tree becomes `.<name>` in the output.
  This is a pragmatic workaround so setuptools `package-data` reliably
  ships hidden files. Example:
  `ejentic/templates/dot_claude/agents/example-agent.md` →
  `<project>/.claude/agents/example-agent.md`.
- `.tmpl` suffix on a file marks it for substitution. The suffix is
  stripped in the output.

### Templating

Substitution is `string.Template.safe_substitute`. Placeholders use
`${name}` syntax. Unknown placeholders are preserved verbatim — that's
how `.mcp.json` keeps `${workspaceFolder}` intact for Claude Code.

Available placeholders:

| Placeholder | Source |
|---|---|
| `${project_name}` | First positional CLI arg. |
| `${org_name}` | Same as `${brand_name}` (alias for `CLAUDE.md` readability). |
| `${brand_name}` | `--brand-name` flag; defaults to project-name title-cased. |
| `${domain}` | `--domain` flag. |
| `${reporting_currency}` | `--reporting-currency` flag. |

### Adding or modifying a template

1. Edit files in `ejentic/templates/`.
2. `pip install -e .` if you haven't already; no rebuild needed after that.
3. `pytest` — the test suite asserts the tree shape, substitution, and
   idempotency.
4. Smoke-test: `ejentic init demo --domain x --brand-name "X" --target /tmp`.

### Extending the CLI

`ejentic/__main__.py` uses stdlib `argparse`. Add flags there, thread them
into the `ctx` dict, reference as `${new_var}` in templates. Keep the
stdlib-only stance — it's a feature; nothing to install to install the
thing.

---

## Operational notes

### Cloning a generated workspace

Anyone who clones the repo runs:

```bash
pip install -r requirements.txt
# No bootstrap needed — memory/kb.sqlite is in the clone.
```

…and is up to speed. The whole team's memory travels with the code.

### Reviewing KB changes in PRs

`git diff memory/kb.sqlite` is opaque. Two workable patterns:

- **Accept opacity.** Review KB changes by running `kb_list` on the PR
  branch and eyeballing the added rows.
- **Dump-diff.** Add a pre-commit hook that `sqlite3 memory/kb.sqlite
  '.dump'` → `memory/kb.sql` and commit both. Diff the SQL dump. (Not
  included in the scaffold; add if you want it.)

### Multi-branch KB divergence

If two branches both `kb_add`, merging the binary file conflicts. Options:

- Serialize KB writes to one branch (simplest).
- Treat KB changes like migrations — one author at a time.
- Export/re-import around merges using `sqlite3 ... '.dump'`.

For small teams, the "one author at a time" convention is fine. The
scaffold does not try to solve merge conflicts on the SQLite file.

### Model download

`fastembed` downloads `BAAI/bge-small-en-v1.5` (~130 MB) on first use to
the platform cache (`~/.cache/fastembed/`). Subsequent launches are
offline. To pre-populate, run any `kb_add` once after install.

### Performance

- `kb_add`: ~50–200 ms (embedding dominates).
- `kb_search`: ~30–80 ms for 8 results over 10k memories on a laptop.
- Practical ceiling on a single SQLite file: tens of thousands of
  memories before you consider partitioning or migrating to pgvector.

### Platform notes

- Windows: use `source .venv/Scripts/activate` in bash, or
  `.venv\Scripts\activate` in cmd/PowerShell.
- The `.mcp.json` uses forward slashes and `${workspaceFolder}` — cross-platform.
- `git init` is best-effort: the scaffold tries, silently skips if git
  isn't on PATH.

### Dependencies

Generator (this package): **Python 3.10+, stdlib only.** Zero third-party
deps. Installs anywhere Python installs.

Generated workspace:

- `mcp[cli] >= 1.0` — the MCP protocol / `FastMCP` helper.
- `sqlite-vec == 0.1.9` — vector extension for SQLite.
- `fastembed >= 0.3` — local CPU embeddings via ONNX Runtime.

Pin updates in `ejentic/templates/requirements.txt` as those projects
release.

---

## Development

```bash
git clone <this-repo>
cd Commons
pip install -e . pytest
pytest                  # 11 tests: tree shape, substitution, idempotency, CLI e2e
```

### Project layout

```
ejentic/
├── __init__.py
├── __main__.py          # argparse CLI: `ejentic init`
├── scaffold.py          # render(): walk templates/, substitute, write
└── templates/           # everything that ends up in a generated project
tests/
└── test_scaffold.py     # renders into tmpdir, asserts invariants
```

### Running the CLI locally

```bash
python -m ejentic init demo --domain research --brand-name "Demo Lab" \
    --target /tmp --force
```

### Contributing

- Keep the generator stdlib-only.
- New flags → `__main__.py` → threaded into `ctx` → referenced as
  `${name}` in templates.
- New templates → drop the file in `ejentic/templates/`, use `dot_` for
  hidden paths, `.tmpl` for substitutable files.
- Add an assertion to `tests/test_scaffold.py` for any new file the
  scaffold must produce.

### Acknowledgments

The pattern is extracted from a working ARC Power FP&A workspace; the
MCP KB server and `/ingest-context` command are direct generalizations
of the battle-tested originals there.

---

## License

MIT.
