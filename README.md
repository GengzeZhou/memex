# Memex

**A personal workspace for sharing context across AI sessions and managing parallel projects.**

Pick up a task in a fresh session, see what changed while you were away, and find the evidence behind the last decision. Codex, Claude Code and a terminal can all use the same local workspace.

![One workspace connects the sessions working on an evaluator, a paper and a website. Only the paper uses the evaluator's result.](docs/figures/workspace.svg)

Try the [three-project example](examples/workspace.py) from this checkout. It runs separate processes in a temporary directory with Python 3.9+ and the standard library.

```sh
python3 examples/workspace.py
```

## What changed since my last session?

A paper reports an accuracy of `0.75`. Another session updates the evaluator to export `75%`. The value is equivalent, but the table's units need checking. Meanwhile, work on the website can continue.

![Parallel session timeline. The paper uses evaluator revision one. Revision two triggers a recheck. Another session checks the percentage and saves the revised table. The website stays partial.](docs/figures/handoff.svg)

```text
Evaluator/metric r2  [verified]  Keep the unit explicit.
Paper/table r1  [recheck]  Check Evaluator/metric r1 -> r2
Website/nav r1  [partial]  Add the target section.
```

A **handoff** is the latest reviewed note for one task. It records what changed, the evidence, what remains uncertain and the next action. Two tasks in one project have separate handoffs. A session can end at any point.

| From the Memex directory | What you get |
| --- | --- |
| `python3 scripts/memex.py status` | All registered projects, each task's state and next action |
| `python3 scripts/memex.py resume Paper` | Shared preferences, the project's current note and its tasks |
| `python3 scripts/memex.py resume Paper table` | The selected task, its evidence paths and a summary of each direct input |
| `python3 scripts/memex.py close Paper < task.json` | A preview to check before saving |

## Set up your workspace

Keep your existing repositories where they are. Create `projects/routes.json` in this checkout and give each project a stable name. Relative paths start from the Memex directory. Replace these examples with your own locations.

```json
{
  "Evaluator": {"root": "../evaluator", "layout": "standard", "aliases": ["eval"]},
  "Paper":     {"root": "../paper",     "layout": "collection"},
  "Website":   {"root": "../website",   "layout": "standard"}
}
```

Use `standard` for an ordinary project and `collection` for the [research template](templates/research/). A project can start with just a directory. Add a short current note when useful. Keep preferences that apply to **every** session in the optional `workspace/context.md`, for example “Show sample counts with every metric.”

```text
memex/                             One checkout for all your projects
├── projects/routes.json           Private names, paths and aliases
├── workspace/
│   ├── context.md                 Preferences and priorities you choose to share
│   └── handoffs.sqlite3           Latest handoff per task, created on first save
├── scripts/                       Workspace and project commands
└── templates/research/            Optional starter for a research project

website/                           A separate standard project
├── README.md                      Entry points and checks
├── src/                           Project code in its usual place
└── memory/
    ├── current.md                 Current goal, constraints and next check
    ├── decisions.md               Reasons for durable choices
    └── daily/YYYY-MM-DD.md        Project history when needed
```

## Hand a task to the next session

1. **Resume.** Run `python3 scripts/memex.py resume Paper`. Open the listed project, follow its instructions and check the actual source. Use a stable task ID such as `table`.
2. **Work and verify.** Keep the editable result and supporting files in the project. Check the units, inputs and coverage. Record what is still unknown.
3. **Close.** Prepare a short JSON object on stdin. In this example the paper already has `output/table.txt` and the evaluator has a verified `metric` handoff at revision 1.

```json
{
  "task": "table",
  "status": "verified",
  "goal": "Match the table to the evaluator export.",
  "progress": "Recorded accuracy as 0.75.",
  "evidence": ["output/table.txt"],
  "verification": "Compared the cell and unit against the export.",
  "limits": "Only the accuracy row was checked.",
  "next": "Review the caption.",
  "uses": {"Evaluator/metric": 1}
}
```

Save the example as a private `task.json` for the following commands. Omit `uses` for independent work. The first save creates revision 1.

```sh
python3 scripts/memex.py close Paper < task.json
python3 scripts/memex.py close Paper --save < task.json
python3 scripts/memex.py resume Paper table
```

When the evaluator advances to revision 2, the next `status` or `resume` flags dependent work as `recheck`. Inspect the new export, update the table and revise the handoff, including `"uses": {"Evaluator/metric": 2}`. Save against **the paper task's own starting revision**.

```sh
python3 scripts/memex.py close Paper --base 1 --save < task.json
```

If another session already updated the table, Memex refuses the stale save. Resume again and reconcile the two changes. This protects the handoff. Coordinate edits to shared project files separately.

- Use `planned`, `blocked`, `partial` or `verified`. Partial and verified work require existing project-relative evidence files. See [an incomplete run](examples/entry.json).
- `uses` names a verified input by canonical `Project/task` and revision. Keep these inputs on updates or explicitly pass `"uses": {}` when the task becomes independent. Changes propagate through dependencies. A revision tracks a saved handoff. Memex does **not** watch files, infer dependencies or verify claims automatically.
- `status` reads the registry and handoffs without visiting project directories. `resume` reads the shared note and the selected project's current note, each limited to 100 lines and 12 KiB. Check sources again before relying on remembered results.

## Project template · research

For a new study, start in a new or empty directory. The [template](templates/research/AGENTS.md) also works on its own. Omit `--code` or `--resources` when an external owner already manages them.

```sh
python3 scripts/init.py ../paper --code --resources
python3 scripts/project.py --root ../paper --check
```

```text
paper/
├── AGENTS.md                      How to work here and verify changes
├── CLAUDE.md                      Brief and source ownership
├── papers/<paper>/                Manuscript checkout and submission assets
├── code/<component>/              Reusable software and tests
├── resources/                     Original inputs and provenance
├── output/
│   ├── README.md                  Index of current deliverables
│   └── <artifact>/                Result, editable source, evidence and recipe
└── .claude/                       Markdown shared by Codex and Claude
    ├── memory/current-state.md    Snapshot of verified progress and blockers
    ├── memory/decisions.md        Dated choices and rationale
    ├── memory/glossary.md         Terms and stable references
    ├── memory/projects/<topic>.md Optional deep notes
    ├── daily/YYYY-MM-DD.md        One entry per substantive task
    └── agent/CHANGELOG.md         Workflow and tooling changes
```

Put reusable checks in [code/](templates/research/code/README.md). Keep a figure's plotting script beside the figure and link its inputs and rebuild command in the [output index](templates/research/output/README.md). Record the result and its limits in the [project notes](templates/research/.claude/README.md). A compact workspace handoff lets the next session find this evidence.

```sh
python3 examples/demo.py
python3 scripts/project.py --root ../paper --current --latest
```

The walkthrough checks a partial run and recovers its [daily entry](templates/research/.claude/templates/daily.md). Use `project.py NAME --check` for registered projects or `--entry` with [entry JSON](examples/entry.json) to print a daily draft. Review it before appending. Opening or registering an existing project never requires initialization.

## Local operation

- Point each session at the same workspace. For a separate private directory, pass `--home DIR` before a `memex.py` command and put `projects/routes.json` and `workspace/` there. Use `--json` before the command for structured output.
- Agents can follow [AGENTS.md](AGENTS.md). The optional [Claude Code plugin](.claude/skills/memex/) loads with `claude --plugin-dir ./.claude/skills/memex` and provides `/memex:work`, `/memex:plan`, `/memex:status` and `/memex:close`.
- Keep the registry, task drafts, database and notes private. They are local, unencrypted and ignored by default in this checkout. Check what each assistant may read. A fresh clone has no personal context. Memex imports no conversations and performs no Git sync.
- Upgrading from an earlier version? Keep existing files and project logs in place. Register projects as needed and start with one active task. Only its latest saved handoff lives in the workspace. The project retains its history.

Run the synthetic test suite with `python3 -B -m unittest discover -s tests -v`.

[MIT license](LICENSE)
