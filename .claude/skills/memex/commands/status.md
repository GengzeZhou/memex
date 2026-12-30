---
description: Show project progress and changed inputs for one task or across projects
argument-hint: [name-or-path] [task-id]
---
Read AGENTS.md. With no arguments run `python3 scripts/memex.py status`.
Report tasks needing rechecks or blocked on inputs first, then other
next actions. Do not open the projects for this overview.

For a project in "$ARGUMENTS" follow /memex:work. Verify the relevant
source within scope. Separate the last recorded progress from what you
checked now. A daily timestamp or a path check cannot establish completion.
No conversation imports, remote probes or writes.
