---
description: Review a local handoff for the next session
argument-hint: <name-or-path> [task-id]
---
Read AGENTS.md. Identify the owner and task in "$ARGUMENTS" as in
/memex:work. Verify the result against the source. Use the owner's daily
template and output index where applicable. A standalone project can use
`python3 scripts/project.py --root PATH --entry` for a Markdown draft.

For a registered task use `python3 scripts/memex.py close NAME` with
reviewed JSON on stdin. Include the dependencies actually used and the
starting `--base N` on an update. Check the preview and save only with
explicit workspace write scope using `--save`. If the task or input has
changed, resume it and reconcile before retrying. Never replace a newer
handoff blindly. For read-only work return the draft. Leave full evidence
and the detailed history in the project.
