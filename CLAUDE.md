# Memex

Follow @AGENTS.md for the shared workflow and privacy boundaries.
Use `python3 scripts/memex.py status` for a cross-project overview or
`python3 scripts/memex.py resume NAME [TASK]` to continue one task.
Check the owning project's instructions and evidence before editing.
The [research starter](templates/research/AGENTS.md) works independently.

The optional plugin in `.claude/skills/memex` provides `/memex:work`,
`/memex:plan`, `/memex:status` and `/memex:close`. See [README](README.md)
for a walkthrough. No startup or closeout requires history collection,
remote access or Git.
