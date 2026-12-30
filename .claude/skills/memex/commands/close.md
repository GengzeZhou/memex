---
description: Prepare a factual handoff for one substantive task in the owning project
argument-hint: <project-or-alias> [task-id]
---
Read AGENTS.md. Resolve the owner from "$ARGUMENTS" using /memex:work.
Use examples/entry.json as the field guide. Supply a short JSON record on stdin
to `python3 scripts/project.py NAME --entry` using a literal project name.
Review the rendered Markdown against the actual evidence. Do not pipe it to a file.
If the owner is unclear, resolve it before drafting. Never invent a result.

When the current task authorizes owner edits, append the reviewed entry once
to that owner's dated daily file, respecting its own template. Check the links
from there. Otherwise return a draft with the intended location. Update the
snapshot only for durable changes, decisions only for new rationale, and the
agent changelog only for tooling. Keep one log in the owning project.
