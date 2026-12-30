---
description: Prepare a factual handoff for one substantive task in the owning project
argument-hint: <path-or-alias> [task-id]
---
Read AGENTS.md. Resolve the owner from "$ARGUMENTS" using /memex:work.
Check the current deliverable against its source, inputs and evidence. Update
the owner's output index for changed artifacts when authorized.

Use the owner's daily template or supply a small JSON record on stdin to
`python3 scripts/project.py --root PATH --entry`. A registered name can
replace --root PATH. Review the result against the evidence and check the
links from the daily folder. Never invent a result.

When authorized, append the reviewed entry once to the project's dated log.
Otherwise return the draft with its intended location. Update current state
for durable changes, decisions for rationale and the agent changelog for tools.
Keep one set of project notes.
