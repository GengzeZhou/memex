# Research project guide

Start in this directory. Codex and Claude share the same project notes.
The project can be used on its own without the Memex checkout.

## Start work

1. Read [the brief](CLAUDE.md), [current state](.claude/memory/current-state.md)
   and [decisions](.claude/memory/decisions.md). Check today's daily file when
   present. Consult the previous relevant entry, glossary or topic notes as needed.
2. Confirm which paper, repository and version own the task. Follow nested
   instructions. An independent paper keeps its own scientific state under
   its own root. The parent only needs a pointer and shared administration.
3. Inspect the source behind the relevant claim. Identify the input, check,
   expected artifact and any open question before changing anything.

## Put each file with its owner

- `papers/<paper>/` holds a manuscript checkout. Check its source of truth
  and local edits before editing. Keep submission assets beside the manuscript.
- `code/<component>/` holds project-owned software. On first use add
  `code/README.md` with the component, entry point, environment and check.
  Reference externally owned code in the brief with its revision and access
  boundary. Leave it in its original repository.
- `resources/` holds received originals when needed. Keep large or restricted
  data at its approved source and record only an appropriate reference.
- `output/<artifact>/` holds durable results, editable figure sources, data,
  checks and reproduction steps. [The output index](output/README.md) is the
  single list of current deliverables. Link to authoritative files elsewhere.
- `.claude/` holds small shared text notes. See [the memory guide](.claude/README.md).
  Use temporary storage for build products and scratch work.

## Verify and finish

Check the artifact and its sources before updating the output index. For
experiments record the question, protocol, version, split, run, coverage,
failures and limits. Separate measurements, estimates, hypotheses and plans.
Recheck transient status before relying on it. Report any unchecked claims.

When authorized, append one compact task entry to today's daily file. Update
the snapshot only for durable changes. Append decisions with their rationale
and log tooling changes separately. For read-only tasks return a handoff.
Keep logs, credentials and chat transcripts out of project notes. External
writes, transfers and publication need explicit authorization.
