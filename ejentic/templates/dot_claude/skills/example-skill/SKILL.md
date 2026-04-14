---
name: example-skill
description: Generic placeholder skill. Replace with a real domain skill. Describe WHEN to invoke using specific trigger verbs and nouns.
---

# example-skill

Replace this file with a real reusable playbook from your domain. Keep the
frontmatter `description:` precise — it's what the auto-router uses to decide
whether to invoke the skill.

## When to use

- Trigger verbs: *TBD — e.g. "summarize", "reconcile", "forecast", "draft"*
- Trigger nouns: *TBD — e.g. "a board memo", "weekly metrics", "a variance"*
- Do NOT invoke for: *TBD*

## Procedure

1. Step one.
2. Step two.
3. Step three.

## Inputs required

- What the caller must provide.

## Outputs

- What this skill produces and where it writes.

## KB interaction

- **Before**: `kb_search("<topic>", tags_any=["<relevant tags>"])`.
- **After**: `kb_add(...)` summarizing decisions, assumptions, results.

## Checklist (delivery gate)

- [ ] Inputs present and validated.
- [ ] Procedure completed end-to-end.
- [ ] Output written to the right location with date + source stamp.
- [ ] KB memory written.
- [ ] Brand checklist run if external-facing.
