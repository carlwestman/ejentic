# Spec: `agent-org` — scaffolding an agent organization with shared memory, context, skills, and MCP

## Context

The user has built a working agent-organization pattern inside `AP_FPA/` — a finance workspace with specialized subagents, a shared SQLite-backed KB (hybrid FTS + vector) exposed via MCP, ingestion pipeline from `context/inbox/` into the KB, domain skills, slash commands, and a brand skill. They want to generalize this into a reusable scaffold ("a very light OpenClaw") that anyone can use to set up an agent org for any department (finance, marketing, PM, legal, R&D, etc.).

The deliverable is a **specification document** the user will paste into a new, empty project so Claude Code can generate the scaffold. The scaffold is distributed as a **CLI init script** (`npx create-agent-org` or `python -m agent_org init` — to be decided during build). It ships a **working KB MCP server**, **one generic example** of each primitive (agent / skill / slash command), and **fully specified ingestion infra**.

The plan file below is the spec the user will copy out.

---

# SPEC: `agent-org` — a lightweight scaffold for domain agent organizations

> Paste this document into a new empty repo and tell Claude Code: *"Build this scaffold end-to-end, following the spec exactly. Ask me before making architectural deviations."*

## 1. Purpose

`agent-org` is a project scaffold that gives any team — finance, marketing, PM, legal, R&D, ops, support — a ready-made structure for running an **organization of Claude Code subagents** with:

- **Persistent, shared memory** across sessions and agents (SQLite + FTS + vector, exposed via MCP).
- **Shared context** ingested from dropped files into the memory store.
- **Shared skills** (reusable playbooks) and **slash commands**.
- **Domain subagents** that auto-route work and share the same memory.
- **Brand/style guardrails** for any external-facing output.
- **Sources vs outputs vs context** directory discipline.

It is domain-agnostic. The same bones work for an FP&A team, a growth team, a legal team, or a research group — only the agents, skills, and brand differ.

## 2. Design principles

1. **Memory is the backbone.** Every agent reads from and writes to the same KB. No per-agent silos.
2. **Sources are ground truth, outputs are derived, context is digested.** Never mix.
3. **The KB stores *agent-summarized* facts and decisions, not raw document dumps.**
4. **Skills = playbooks (reusable procedures). Agents = roles (who does what). Commands = verbs (explicit user triggers).**
5. **Opinionated structure, empty domain layer.** The scaffold ships one toy example of each primitive; the user replaces them.
6. **Brand-aware outputs by default.** External-facing artifacts pass through a brand skill before delivery.
7. **Committed KB, gitignored sources.** The team's collective memory ships in git; sensitive inputs don't.

## 3. Deliverable: a CLI init script

Ship as a CLI that generates the scaffold in the current directory:

```
agent-org init <project-name> \
  --domain "finance|marketing|pm|legal|research|custom" \
  --reporting-currency EUR \
  --brand-name "<Org Name>"
```

Implementation target: Python (stdlib-only where possible) so it runs anywhere Claude Code runs. Publish as `pipx install agent-org` or equivalent. (Node/`npx create-agent-org` is an acceptable alternative — pick one during build, do not ship both.)

The CLI writes a filled-in directory tree (see §4), initializes git, creates an empty KB at `memory/kb.sqlite` with the schema applied, writes a starter `CLAUDE.md` with the user's domain pre-filled, and prints next-step instructions.

**Idempotent:** re-running `init` in a non-empty dir prints what would change and exits non-zero unless `--force`.

## 4. Generated directory structure

```
<project>/
├── CLAUDE.md                          # Workspace guide (see §5), generated from template
├── README.md                          # User-facing quickstart
├── .gitignore                         # Ignores sources/, outputs/, __pycache__, venvs
├── .mcp.json                          # Wires the KB MCP server into Claude Code
├── requirements.txt                   # Python deps for KB server + ingestion
│
├── .claude/
│   ├── settings.local.json            # Empty stub
│   ├── agents/
│   │   └── example-agent.md           # One generic agent (§7)
│   ├── skills/
│   │   ├── brand/                     # Brand skill (SKILL.md + brand.json) — §8
│   │   │   ├── SKILL.md
│   │   │   └── brand.json
│   │   └── example-skill/
│   │       └── SKILL.md               # One generic domain skill
│   └── commands/
│       └── ingest-context.md          # Ingestion slash command (§9)
│
├── mcp_servers/
│   └── kb/                            # Working KB MCP server (§6)
│       ├── server.py
│       ├── schema.sql
│       ├── README.md
│       └── smoke_test.py
│
├── memory/
│   ├── kb.sqlite                      # Committed — shared org memory
│   └── .gitkeep
│
├── sources/                           # Gitignored — ground-truth inputs
│   ├── README.md                      # Explains the rule: agents READ, never WRITE
│   └── .gitkeep
│
├── context/                           # Digested into KB via /ingest-context
│   ├── inbox/                         # Drop zone for new reference material
│   │   └── .gitkeep
│   ├── ingested/                      # Optional archive
│   │   └── .gitkeep
│   └── .ingest-manifest.json          # Tracks hashes of processed files
│
├── docs/                              # Committed specs, architecture notes
│   └── .gitkeep
│
├── outputs/                           # Generated artifacts
│   ├── decks/
│   ├── memos/
│   ├── models/                        # Or "reports/", "briefs/" — domain-appropriate
│   └── .gitkeep in each
│
└── scripts/
    ├── bootstrap_kb.py                # Applies schema.sql to memory/kb.sqlite
    └── smoke_test.py                  # End-to-end: add memory → search → retrieve
```

### Gitignore rules

```
sources/
outputs/
__pycache__/
*.pyc
.venv/
node_modules/
.DS_Store
```

**Do NOT gitignore `memory/kb.sqlite`.** It is the committed team memory.

## 5. `CLAUDE.md` template (generated)

The generated `CLAUDE.md` MUST contain, in order:

1. **Org context block** — filled from CLI flags, with TBD placeholders for anything not provided. Stored facts: org name, domain, stage, reporting currency, fiscal calendar, headcount, primary stakeholders.
2. **Directory conventions table** — exactly the table from §4 with read/write rules per path.
3. **Sources vs context vs outputs** explainer:
   - `sources/` = files agents OPEN during a task as ground truth. Never write.
   - `context/` = knowledge that gets DIGESTED into the KB. Drop files in `context/inbox/`.
   - `outputs/` = derived artifacts. Write here. Stamp with date + source files.
4. **KB protocol**:
   - **Before each task**: `kb_search` with topic + relevant tags.
   - **After each task**: `kb_add` with an agent-summarized memory, proper tags, and `source=`.
   - **Rules**: summaries only (no raw cell/PDF dumps); one memory = one fact/decision; include period and scope tags; cite source files.
5. **Tag taxonomy** (see §10) — generic namespaces.
6. **Subagents list** — generated from `.claude/agents/`.
7. **Brand rule** — every external-facing output runs through `.claude/skills/brand/` before delivery.
8. **Non-negotiables**:
   - `memory/kb.sqlite` is committed.
   - `sources/` is gitignored. Never paste source contents into KB or outputs verbatim.
   - Never invent numbers. Sources win over KB in a conflict; update the KB.
   - Stamp every output with date + source filenames.
   - Brand guidelines apply to every external-facing artifact.

The template uses `{{placeholders}}` replaced at init time.

## 6. KB MCP server (`mcp_servers/kb/`)

**Ships working, out of the box.** Port of the pattern already proven in `AP_FPA`.

### 6.1 Storage

SQLite at `memory/kb.sqlite` with three tables:

- `memories` — `id, content, source, tags (JSON array), agent, created_at, updated_at`.
- `vec_memories` — `vec0` virtual table, 384-dim embeddings (BAAI/bge-small-en-v1.5 via `fastembed`).
- `fts_memories` — FTS5 content-linked index over `content, tags, source`.

Schema file committed at `mcp_servers/kb/schema.sql`. `scripts/bootstrap_kb.py` applies it on a fresh clone.

### 6.2 Tools exposed over MCP

| Tool | Purpose |
|---|---|
| `kb_add` | Insert a memory. Params: `content` (str, required), `tags` (list[str]), `source` (str), `agent` (str). Returns new id. Writes to all three tables. |
| `kb_search` | Hybrid search. Params: `query` (str), `tags_any` (list[str]), `tags_all` (list[str]), `limit` (int, default 10). Returns memories ranked by RRF of BM25 + vector cosine. |
| `kb_get` | Fetch by id. |
| `kb_list` | List with filters: `tag`, `agent`, `source`, `since`, `limit`. For browsing, not retrieval. |
| `kb_update` | Edit content/tags by id. |
| `kb_delete` | Remove by id. |

### 6.3 Wiring

`.mcp.json` in project root:

```json
{
  "mcpServers": {
    "kb": {
      "command": "python",
      "args": ["-m", "mcp_servers.kb.server"],
      "cwd": "${workspaceFolder}"
    }
  }
}
```

Tools appear as `mcp__kb__kb_add`, `mcp__kb__kb_search`, etc.

### 6.4 Smoke test

`scripts/smoke_test.py` must:
1. Add a memory.
2. Search by keyword and by tag.
3. Assert the added memory appears in both.
4. Exit 0 on success, 1 on failure.

Run it in CI and in a post-init hook.

## 7. Subagents (`.claude/agents/`)

Ship **one generic example** — `example-agent.md` — as a reference. Structure every agent file:

```markdown
---
name: example-agent
description: One-line description of when to invoke this agent (used by auto-routing).
tools: ["*"]   # or explicit allowlist
---

## Role
<1-2 sentences: what this agent is responsible for>

## Inputs
- Typical files/prompts it receives

## KB protocol
- Before starting: kb_search with tags=[...]
- After finishing: kb_add with tags=[...] and source=

## Outputs
- Where it writes (outputs/<subdir>/YYYY-MM-DD_<topic>.<ext>)
- Naming convention

## Playbook
<stepwise procedure the agent follows>
```

Users add more agents by copying this file. Document the pattern in `.claude/agents/README.md`.

## 8. Brand skill (`.claude/skills/brand/`)

Every scaffold ships a brand skill — even if skeletal — because external-facing output quality is a common pain point.

- `SKILL.md` — describes when to invoke, tone of voice, color usage rules, logo placement, an 8-point delivery checklist.
- `brand.json` — machine-readable companion: `{ colors: {...}, fonts: {...}, logo_path, tagline, hashtag }`. Any code that generates pptx/charts/dashboards reads this file.

The init CLI populates `brand.json` with placeholder values and the org name from `--brand-name`. User fills in the rest.

`CLAUDE.md` §7 enforces: "Read the brand skill before producing decks, memos, one-pagers, dashboards, emails, or social posts. Run the checklist before delivery. Internal-only working files are exempt."

## 9. Ingestion: `context/inbox/` → KB

### 9.1 Flow

1. User drops reference material (PDFs, markdown notes, transcripts, reports, `.docx`, `.xlsx`) into `context/inbox/`.
2. User runs `/ingest-context`.
3. Command digests new + changed files into the KB as summarized memories with `tag: context` plus topic tags.
4. Optionally moves processed files to `context/ingested/`.
5. Updates `context/.ingest-manifest.json`.

### 9.2 Manifest format

```json
{
  "version": 1,
  "files": {
    "context/inbox/industry-report-2026.pdf": {
      "sha256": "…",
      "ingested_at": "2026-04-10T12:34:56Z",
      "memory_ids": [42, 43, 44]
    }
  }
}
```

Re-running on an unchanged inbox is a no-op. Hash change → re-ingest (delete old memory ids, insert new ones).

### 9.3 `/ingest-context` command spec (`.claude/commands/ingest-context.md`)

Procedure the command instructs Claude to follow:

1. Read `context/.ingest-manifest.json`. Create if missing.
2. Glob `context/inbox/**/*` and `docs/**/*.md`. For each file, compute sha256.
3. For each new or changed file:
   a. Read the file (use appropriate tool: PDF reader, xlsx reader, markdown read).
   b. Summarize into **one memory per distinct idea** — not one memory per file. Decisions, facts, definitions, risks, numbers-with-context all become separate memories.
   c. Tag each memory: always include `context`, a topic tag (`industry`, `competitor`, `customer`, `regulatory`, `glossary`, `meeting`, `partner`, `product`, etc.), and a source-type tag (`source-type:report` | `notes` | `spec` | `transcript`).
   d. Always include `source=` pointing to the relative file path.
   e. Call `kb_add` for each.
4. Update the manifest with new hashes and memory ids.
5. Print a summary: files processed, memories added, memories replaced.

Idempotent. Safe to re-run.

## 10. Tag taxonomy (generic)

Ship this taxonomy in `CLAUDE.md`. It's domain-agnostic:

| Namespace | Examples |
|---|---|
| **Type** | `decision`, `assumption`, `kpi`, `risk`, `note`, `forecast` (if relevant), `org-context`, `context`, `architecture` |
| **Period** | `period:q3-2026`, `period:fy-2025`, `period:ytd-2026` |
| **Topic** | `industry`, `competitor`, `product`, `team`, `customer`, `regulatory`, `glossary`, `meeting`, `partner`, `legal`, `tech` |
| **Entity** | `competitor:<name>`, `customer:<name>`, `partner:<name>`, `person:<name>` |
| **Scope** | `model:base`, `campaign:<name>`, `project:<name>`, `workstream:<name>` |
| **Source type** | `source-type:report`, `source-type:notes`, `source-type:spec`, `source-type:transcript` |
| **Document scope** | `deliverable:<artifact>` |

Rule: keep namespaces consistent. New tags welcome; new namespaces require a `CLAUDE.md` update.

## 11. Output naming

- `outputs/decks/YYYY-MM-DD_<topic>.pptx`
- `outputs/memos/YYYY-MM-DD_<topic>.md`
- `outputs/<domain-dir>/YYYY-MM-DD_<topic>.<ext>`

Enforced by `CLAUDE.md`. Agents must stamp date and source filenames in the artifact itself for auditability.

## 12. Skills (`.claude/skills/`)

Ship one generic domain skill (`example-skill/SKILL.md`) plus the `brand/` skill. Document the pattern:

```markdown
---
name: example-skill
description: When to invoke this skill (shown to the router). Be specific — use trigger verbs.
---

## When to use
<trigger conditions — specific verbs/nouns the user would say>

## Procedure
<numbered steps>

## Inputs required
<what the skill needs from the caller>

## Outputs
<what it produces and where>

## KB interaction
<what to search before; what to write after>

## Checklist
<delivery gate>
```

Users create more skills by copying this file.

## 13. What ships vs. what the user fills in

| Category | Scaffold ships | User fills in |
|---|---|---|
| KB MCP server | ✅ Working, tested | — |
| `.mcp.json` | ✅ Wired | — |
| `CLAUDE.md` | ✅ Template with domain-specific sections filled from CLI flags | Remaining TBDs |
| Brand skill | ✅ Structure + placeholder `brand.json` | Colors, fonts, tone, checklist items |
| Example agent / skill / command | ✅ One of each | Real domain agents/skills/commands |
| Ingestion | ✅ `/ingest-context` fully specced and scripted | — |
| Sources | Empty `sources/` with README | All domain inputs |
| Tag taxonomy | ✅ Generic namespaces | Domain-specific entity tags |

## 14. Post-init quickstart (printed by CLI)

```
✔ Scaffold created at <path>

Next steps:
  1. cd <path>
  2. python -m venv .venv && source .venv/bin/activate  (Windows: .venv\Scripts\activate)
  3. pip install -r requirements.txt
  4. python scripts/bootstrap_kb.py          # initializes memory/kb.sqlite
  5. python scripts/smoke_test.py            # verifies KB + MCP server
  6. Open the folder in Claude Code.
  7. Edit CLAUDE.md — fill in any TBD org facts.
  8. Customize .claude/skills/brand/brand.json with your real colors/fonts.
  9. Replace .claude/agents/example-agent.md with your real domain agents.
 10. Drop reference material in context/inbox/ and run /ingest-context.

See README.md for details.
```

## 15. Acceptance criteria (for the Claude Code run that builds this)

1. `agent-org init demo --domain finance --reporting-currency EUR --brand-name "Demo Co"` produces a complete, committable directory.
2. In the generated repo: `python scripts/bootstrap_kb.py && python scripts/smoke_test.py` exits 0.
3. Opening the generated repo in Claude Code: `mcp__kb__kb_add` and `mcp__kb__kb_search` are available and working.
4. `/ingest-context` with one sample file in `context/inbox/` produces ≥1 memory tagged `context` and updates the manifest.
5. Re-running `/ingest-context` with no changes is a no-op.
6. `memory/kb.sqlite` is tracked; `sources/` and `outputs/` are gitignored.
7. The generated `CLAUDE.md` passes a self-check: every directory in the table exists; every agent listed has a file in `.claude/agents/`.

## 16. Non-goals (explicit)

- Not a hosted platform. Purely a local scaffold.
- Not opinionated about which domain — no domain-specific agents beyond the generic example.
- No multi-user auth, no cloud sync, no RAG over the entire filesystem — the KB is the retrieval boundary.
- Does not wrap or replace Claude Code. It generates a workspace *for* Claude Code.

## 17. Stretch (mark explicitly out of scope for v1)

- `agent-org add-agent <name>` / `add-skill <name>` generators.
- Pluggable embedding backends (currently fastembed-only).
- Optional Postgres/pgvector backend for multi-user teams.
- Git hook that rejects commits containing raw `sources/` contents in the KB.

---

## Verification

After Claude Code builds the scaffold:

1. **Unit**: `python mcp_servers/kb/smoke_test.py` — KB add/search/get round-trip.
2. **Integration**: run `agent-org init testproj` in a tmpdir → `bootstrap_kb.py` → `smoke_test.py` → exit 0.
3. **MCP**: open generated repo in Claude Code, confirm `mcp__kb__*` tools appear, run one `kb_add` + `kb_search` from an agent turn.
4. **Ingestion**: drop a sample `.md` into `context/inbox/`, run `/ingest-context`, confirm memory appears in KB and manifest updates.
5. **Idempotency**: re-run `/ingest-context` with no changes → 0 new memories, manifest unchanged.

## Critical files to produce

- `cli/agent_org/__main__.py` (or equivalent) — the init entry point
- `cli/agent_org/templates/` — all templated files (`CLAUDE.md`, `.mcp.json`, agent/skill/command stubs, KB server files)
- `cli/agent_org/scaffold.py` — template-rendering + directory-creation logic
- Packaging: `pyproject.toml` with a console script entry point

Reuse from existing `AP_FPA/`:
- `mcp_servers/kb/schema.sql` and `server.py` — copy verbatim into templates.
- `.claude/commands/ingest-context.md` — copy and strip ARC-Power-specific wording.
- `CLAUDE.md` — use as the base template, replacing ARC-Power specifics with `{{placeholders}}`.
