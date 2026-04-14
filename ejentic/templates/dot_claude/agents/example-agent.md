---
name: example-agent
description: Generic placeholder agent. Replace with real domain agents. Invoke explicitly for demonstration only.
tools: ["*"]
---

## Role

One-to-two-sentence description of what this agent is responsible for. This
is the template — copy it and rename when creating real domain agents.

## Inputs

- Typical files or prompts this agent receives.
- Expected domain context from the user.

## KB protocol

**Before starting**:
```
kb_search("<topic>", tags_any=["decision","assumption","<topic-tag>"])
kb_search("org context", tags_any=["org-context"])
```

**After finishing**:
```
kb_add(
    content="<summarized outcome, decision, or assumption>",
    tags=["<type>","<topic>","<period>"],
    source="<outputs/... path if applicable>",
    agent="example-agent",
)
```

## Outputs

- Write to `outputs/<subdir>/YYYY-MM-DD_<topic>.<ext>`.
- Stamp the date and source filenames inside the artifact.
- If external-facing, run it through the `brand` skill before delivery.

## Playbook

1. Read `CLAUDE.md` conventions.
2. Search the KB for prior context on the task.
3. If ground-truth data is needed, read from `sources/`.
4. Produce the artifact in `outputs/`.
5. Write a memory summarizing what changed and why.
