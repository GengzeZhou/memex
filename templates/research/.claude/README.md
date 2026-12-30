# Shared project memory

These Markdown files belong to this project. Both Codex and Claude use them.
They work without a conversation archive or a global assistant profile.

| Question | File | Update rule |
| --- | --- | --- |
| What is the project about? | [Brief](../CLAUDE.md) | Keep stable facts and source ownership short |
| What is true now? | [Current state](memory/current-state.md) | Rewrite only when durable state changes |
| What happened? | `daily/YYYY-MM-DD.md` | Append one entry per substantive task using [the template](templates/daily.md) |
| Why this choice? | [Decisions](memory/decisions.md) | Append dated rationale, link superseded choices |
| What does a term mean? | [Glossary](memory/glossary.md) | Maintain definitions and canonical pointers |
| What details will we need again? | `memory/projects/<topic>.md` | Create on demand and link from current state |
| What changed in the assistant workflow? | [Agent changelog](agent/CHANGELOG.md) | Append instructions, tooling or automation changes |

A note points to the evidence. Keep results and editable sources under
their owner. When the source contradicts a note, update the snapshot and
append a dated correction. Never paste credentials, transcripts or raw logs.
