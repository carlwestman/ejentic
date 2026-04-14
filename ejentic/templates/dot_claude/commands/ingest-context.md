---
description: Ingest new and changed files from context/inbox/ and docs/ into the shared KB
argument-hint: [optional path to a single folder, e.g. context/inbox/competitors]
---

# /ingest-context

You are running an ingestion pass for this workspace's context inbox. Your job
is to find new or changed files under `context/inbox/` and `docs/`, summarize
them, and persist the summaries to the shared KB so all agents can retrieve
them later via `kb_search`.

This command is **idempotent**: re-running on an unchanged inbox is a no-op.
Files that have changed (mtime differs from manifest) are re-ingested.

If `$ARGUMENTS` is non-empty, treat it as a single relative folder path to
process instead of the defaults. Otherwise process both `context/inbox/` and
`docs/`.

## Procedure

### 1. Load the manifest

Read `context/.ingest-manifest.json`. If it doesn't exist, initialize an empty
in-memory manifest:

```json
{ "version": 1, "files": {} }
```

The `files` map is keyed by relative file path (POSIX-style, forward slashes)
and each entry has:

```json
{
  "mtime": "2026-04-10T14:32:11Z",
  "size_bytes": 12345,
  "sha256_short": "abc123def456",
  "kb_ids": [42, 43, 44],
  "ingested_at": "2026-04-10T15:00:00Z",
  "title": "Brief title from the file",
  "tag_set": ["context", "industry", "source-type:report"]
}
```

### 2. Discover candidate files

Glob the target roots:

- `context/inbox/**/*` (recursive, all extensions)
- `docs/**/*` (recursive, all extensions)

Skip:
- Hidden files (start with `.`)
- `.gitkeep`
- Anything inside `node_modules/`, `__pycache__/`, `.venv/`, `.git/`
- Lockfiles and binary build artifacts

For each candidate, get its mtime and size.

### 3. Classify each candidate

- **NEW**: not in manifest → ingest
- **CHANGED**: in manifest but mtime differs → re-ingest
- **UNCHANGED**: in manifest with matching mtime → skip
- **MOVED**: not on disk anymore but in manifest → leave manifest entry; the
  KB summaries already exist and are still valid

Build three lists: `to_ingest_new`, `to_ingest_changed`, `to_skip`. If both
ingest lists are empty, print "Nothing new to ingest." and stop.

### 4. Read and summarize each file

- **Markdown / text** (`.md`, `.txt`): use `Read` directly.
- **PDF** (`.pdf`): use the `pdf` skill if installed; otherwise flag as failed.
- **Excel / CSV** (`.xlsx`, `.xls`, `.csv`): use the `xlsx` skill if installed.
- **Word** (`.docx`): use the `docx` skill if installed.
- **JSON / YAML / TOML**: read directly; summarize the meaningful fields.
- **Images / video / binary**: skip with a "skipped (binary)" note.

After reading, **summarize**:

- Identify distinct facts, decisions, definitions, assumptions, or context
  worth persisting.
- **One memory = one idea.** A 12-paragraph industry report becomes ~8–12
  memories, not 1. A short glossary file might be ~5–15 memories (one per
  term). A meeting note might be 3–5 memories (decisions, action items,
  context).
- Don't dump raw content. Distill it. The KB is retrievable knowledge, not
  bulk storage.
- Don't invent. If a fact is unclear, skip it or note "(unclear in source)".

### 5. Write to the KB

For each summarized memory:

```
kb_add(
  content="<one fact or coherent paragraph>",
  tags=["context", "<topic-tag>", ...],
  source="<relative file path>",
  agent="ingest-context",
)
```

**Tagging rules** (always include `context` plus at least one topic tag):

- **Topic**: pick from `industry`, `competitor`, `product`, `team`,
  `customer`, `regulatory`, `glossary`, `meeting`, `partner`, `legal`,
  `tech`, `org-context`. Add more if none fit.
- **Period** (when applicable): `period:fy-2025`, `period:q1-2026`.
- **Specific entity**: `competitor:<name>`, `customer:<name>`,
  `partner:<name>`, `person:<name>`.
- **Source type**: `source-type:report`, `source-type:notes`,
  `source-type:spec`, `source-type:transcript`.

Track the returned `id` for each `kb_add` call so you can record them in the
manifest.

### 6. Update the manifest

For each file successfully processed, set its manifest entry to:

```json
{
  "mtime": "<ISO 8601 UTC>",
  "size_bytes": <int>,
  "sha256_short": "<first 12 hex chars, optional>",
  "kb_ids": [<ids written this run>],
  "ingested_at": "<now, ISO 8601 UTC>",
  "title": "<one-line file title>",
  "tag_set": ["<deduped union of all tags written for this file>"]
}
```

For re-ingested files: **overwrite** the entry. The user cleans up superseded
memories manually via `kb_list` + `kb_delete` if they care.

Write the updated manifest back to `context/.ingest-manifest.json` with
2-space indent. Validate JSON before writing.

### 7. Report

```
Ingest summary
--------------
New files ingested:        N  (M memories added)
Changed files re-ingested: N  (M memories added)
Files skipped (unchanged): N
Files failed:              N

Per-file detail:
  context/inbox/market-report-2026.pdf  → 11 memories  [industry, regulatory]
  context/inbox/competitor-acme.md      → 4 memories   [competitor, competitor:acme]
  docs/architecture/overview.md         → 6 memories   [tech, source-type:spec]
  ...

Failures:
  context/inbox/some-image.jpg  → skipped (binary)
```

## Rules

- **Never invent.** If unclear, skip or flag.
- **One memory = one idea.** Don't pile.
- **Tag aggressively.** Future `kb_search` calls depend on it.
- **Idempotency.** Don't re-process unchanged files.
- **Don't move or delete inbox files.** The user manages archiving.
- **Don't write to `sources/`.** That's for working ground-truth files only.
- **Errors don't abort the run.** Skip the failing file, log it, continue.
