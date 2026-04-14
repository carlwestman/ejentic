# `.claude/agents/` — subagent definitions

Each file here defines one subagent. The YAML frontmatter (`name`,
`description`, `tools`) determines auto-routing; the markdown body is the
agent's system prompt.

## Creating a new agent

1. Copy `example-agent.md` to `<your-agent>.md`.
2. Update the frontmatter:
   - `name`: kebab-case identifier, matches the filename.
   - `description`: one-line "when to invoke" — used by the auto-router.
     Be specific; start with a trigger verb.
   - `tools`: `["*"]` for full access, or an explicit allowlist (e.g.
     `["Read","Write","Edit","Grep","Glob","Bash"]` plus whichever
     `mcp__kb__*` tools are needed — usually just pass `["*"]`).
3. Fill in Role, Inputs, KB protocol, Outputs, and Playbook sections.
4. Add the agent to the Subagents table in `CLAUDE.md`.

## Convention

- All agents share the same KB. No per-agent silos.
- Every agent calls `kb_search` before starting and `kb_add` after finishing.
- External-facing outputs pass through `.claude/skills/brand/`.
