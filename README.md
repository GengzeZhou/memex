# Memex · a research project template

[中文说明](README.zh-CN.md) · [Browse the project template](templates/research/) · [Daily entry](templates/research/.claude/templates/daily.md)

Open the research project itself in Codex or Claude Code. Its files tell you
where to edit the paper, how to run the code, which result supports a figure,
and what to check next. The project works on its own. No conversation import,
account, registry or sync service is needed.

## Where things live

```text
my-study/
├── AGENTS.md                   How to work here and verify a change
├── CLAUDE.md                   Short brief and source ownership
├── papers/<paper>/             Manuscript checkout and submission assets
├── code/
│   ├── README.md               Component entry points and test commands
│   └── <component>/            Project-owned software and tests
├── resources/                  Received originals and input provenance
├── output/
│   ├── README.md               Single index of current deliverables
│   └── <artifact>/             Result, editable source, evidence and recipe
└── .claude/                    Small Markdown notes shared by both assistants
    ├── memory/
    │   ├── current-state.md    Goal, verified baseline, blockers, next check
    │   ├── decisions.md        Dated choices and rationale
    │   ├── glossary.md         Terms and stable references
    │   └── projects/<topic>.md Deep notes on demand
    ├── daily/YYYY-MM-DD.md     One entry per substantive task
    ├── agent/CHANGELOG.md      Workflow and tooling changes
    └── templates/daily.md      Reusable handoff format
```

The files above live in **your study folder**. This repository's `scripts/`
and `tests/` implement Memex itself. Its optional Claude plugin lives in
`.claude/skills/memex/`. Neither the plugin nor a copy of Memex belongs in
each project.

## Start a study

From this checkout, with Python 3.9+ and the standard library, run

```sh
python3 scripts/init.py ../my-study --code --resources
python3 scripts/project.py --root ../my-study --check
```

Choose a new or empty directory. Omit `--code` or `--resources` until needed.
The initializer makes no Git repository, edits no registry and refuses to
merge into existing work. It writes a local `.gitignore` to keep the workspace
private by default. Manage manuscript and software checkouts separately.
Ignore rules cannot protect already tracked files or forced additions.

Open `../my-study` directly. Fill in the [brief](templates/research/CLAUDE.md)
and [current state](templates/research/.claude/memory/current-state.md).
The [project instructions](templates/research/AGENTS.md) tell either assistant
how to continue. For an existing project, keep its established sources,
memory and indexes. Adopt only missing conventions after checking ownership.

## Follow a result from code to paper

Suppose a validation run returns scores for two of three expected cases.

1. Preserve the original lists under [resources/](templates/research/resources/README.md).
   Put the reusable check in `code/audit/check.py`, its tests next to it and the
   command in [code/README.md](templates/research/code/README.md). When another
   repository owns the code, record its location, revision and access boundary
   in the brief. Leave that checkout in place.
2. Keep the check result in `output/coverage/`. Add a row to the
   [output index](templates/research/output/README.md) linking the result,
   input version, source, rebuild command, status and verification date.
   A one-figure plotting script can stay beside its figure here.
3. In [papers/](templates/research/papers/README.md), describe the observed
   coverage as **2/3, partial**. Leave the full-split metric open. Keep an
   independent paper's scientific state inside its own project.
4. Append the check and its limits to today's daily file. Update current
   state if the missing case is now a blocker. A change to the evaluation
   protocol goes in decisions. A change to an assistant tool goes in the
   agent changelog. See [the memory guide](templates/research/.claude/README.md).

Run the walkthrough in a temporary synthetic project and run the test suite.

```sh
python3 examples/demo.py
python3 -B -m unittest discover -s tests -v
```

## Optional tools

Use the following from the Memex checkout. Direct paths bypass the registry.

```sh
python3 scripts/project.py --root ../my-study --current --latest
python3 scripts/project.py --root ../my-study --json
```

- `--check` tests required entry files and declared links. Missing required
  paths return 1. The entry files are AGENTS.md, CLAUDE.md and the current
  snapshot for a research project. Other layout paths are optional. Invalid
  input returns 2. Verify findings separately.
- `--current` reads up to 100 lines and 12 KiB. `--latest` shows only a final
  structured handoff from the newest dated log. Other formats stay at source.
- `--entry` accepts [a task object](examples/entry.json) on stdin. Substitute
  your actual project-relative evidence paths. Review the printed Markdown
  before appending it. Partial and verified results require files. An
  incomplete run cannot be marked verified.
- For aliases, create a private `projects/routes.json` as shown in
  [the example](examples/routes.json). Use `collection` for this template,
  e.g. `{"Study": {"root": "../my-study", "layout": "collection"}}`.
  Existing `standard` projects can keep `README.md` and `memory/current.md`.
  Use `--list` for aliases, then replace `--root PATH` with a registered name.
- For the optional plugin, run `claude --plugin-dir ./.claude/skills/memex`.
  Use `/memex:work`, `/memex:plan`, `/memex:status` and `/memex:close`.

If upgrading from v1, keep the old workspace intact. This checkout contains
only reusable files and synthetic examples. Keep personal configuration and
project notes local. Check staged files before sharing.

[MIT license](LICENSE)
