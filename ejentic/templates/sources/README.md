# sources/

**Ground-truth working files. Agents READ, never WRITE.**

This directory is **gitignored**. It holds the authoritative inputs that
agents open during a task: live data, spreadsheets, contracts, PDFs, exports
from upstream systems, anything sensitive.

## Rules

1. **Agents must never write here.** Derived artifacts go to `outputs/`.
2. **Never paste source contents verbatim** into the KB or outputs. Always
   summarize. The KB is for distilled knowledge, not bulk storage.
3. **Not for reference material.** Industry reports, competitor profiles,
   glossaries, meeting notes → those go in `context/inbox/` and get digested
   via `/ingest-context`.

## Suggested subfolders (domain-dependent)

- `sources/data/` — CSV/XLSX exports, dashboards, ground-truth numbers.
- `sources/docs/` — contracts, term sheets, audited filings.
- `sources/raw/` — anything else upstream systems have dropped.

Leave empty until you have real inputs.
