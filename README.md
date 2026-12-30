# Memex v2

Memex helps a person or coding assistant resume a project from its sources. A local
route points to the project. A short handoff records what changed, the evidence
behind it, what remains uncertain and the next check.

The command line runs offline with Python 3.9+ and the standard library. It
doesn't collect conversations, contact remote machines or change project files.

## Try it in a clean checkout

Run these commands from the repository root.

```sh
python3 scripts/project.py --list
python3 examples/demo.py
python3 -B -m unittest discover -s tests -v
```

An empty list is expected on first use. The demo builds a temporary, synthetic
study and calls the real CLI. Two of three expected cases have scores. The
handoff reports `partial` and points to the missing case. The demo saves and
recovers that draft inside its temporary directory, then cleans up. It never
opens your local routes.

## Point to a project

Create a local `projects/routes.json` using [the route example](examples/routes.json).
Keep the example unchanged. Choose the folder that owns the source, give it a
stable name, and add short aliases if useful. Names and aliases are exact and
case-insensitive. A route's `root` can be absolute, home-relative or relative to
this checkout. Each optional `links` entry names a file or directory inside it.

| Layout | Required files at the project root | Optional context |
| --- | --- | --- |
| `standard` | `README.md` and `memory/current.md` | `memory/decisions.md` and `memory/daily/` |
| `collection` | `AGENTS.md`, `CLAUDE.md` and `.claude/memory/current-state.md` | `.claude/memory/decisions.md`, `.claude/daily/`, glossary and agent changelog |

Use the existing layout. If several projects share a folder, identify the
correct sources before relying on a shared note. Keep measurements, working
files and deliverables with their owner.

After registration, replace `demo` below with your project's name or alias.

```sh
python3 scripts/project.py demo --check
python3 scripts/project.py demo --current --latest
python3 scripts/project.py demo --json
```

- By default the briefing lists paths. `--check` exits with 1 if required files
  or declared links are missing. Bad input or an unknown project exits with 2.
- `--current` reads a snapshot of at most 100 lines and 12 KiB. For longer
  notes, consult the relevant section at the source.
- `--latest` looks at the end of the newest `YYYY-MM-DD.md` daily file. If the
  last block uses another format, Memex points to that file and skips older
  entries. A recorded observation may need a fresh check.
- `--json` returns a machine-readable inventory or briefing.

## Close a task

Use [the synthetic handoff](examples/entry.json) as a field guide. Supply your
own JSON object on standard input, then review the Markdown draft.

```sh
python3 scripts/project.py demo --entry < projects/entry.json
```

Use `planned` or `blocked` for open work. Both `partial` and `verified` require
a reference to an existing file inside the project. For an experiment, include
the run ID, protocol, scored count and expected total in `run`. Incomplete
coverage cannot be marked `verified`. Memex checks the fields and file references.
A human or assistant still needs to inspect the evidence and evaluate the claim.

The CLI prints the draft. When authorized, append it once to the owner's
dated daily file. Links are relative to that folder. Update the current note
only for a durable change and record important decisions with their rationale.

## Use with an assistant

Codex reads [AGENTS.md](AGENTS.md). [CLAUDE.md](CLAUDE.md) points to the same
workflow. To load the optional Claude Code plugin from this checkout, run
`claude --plugin-dir ./.claude/skills/memex`.

| Command | Purpose |
| --- | --- |
| `/memex:work` | Locate the owner and check the baseline |
| `/memex:status` | Report what is established, missing or blocked |
| `/memex:plan` | Choose the next check and its success condition |
| `/memex:close` | Prepare and review a task handoff |

## Privacy and migration

This distribution contains framework files, synthetic examples and tests.
A fresh checkout has no personal routes or access to another machine. Keep
private routes, drafts and context local. Treat CLI output as potentially
sensitive because it can contain local paths or requested notes.

If you used v1, keep your existing workspace intact. Try v2 in a separate
checkout, then register projects individually. There is no archive import,
sync service or automatic migration. The default ignore rules limit new Git
candidates to named framework paths. They do not remove tracked data or protect
content pasted into a tracked file. Review the entire staged diff before sharing.

[MIT license](LICENSE)
