#!/usr/bin/env python3
"""Continue a task or see what changed across local projects."""
import argparse
from contextlib import closing
import json
import os
from pathlib import Path
import sqlite3
import sys

if __name__ == "__main__":
    sys.dont_write_bytecode = True

from entry import MAX_ENTRY_BYTES, local_path, render
from project import BASE, LAYOUTS, registry, snapshot, unique_keys


def connect(folder, save):
    """A read or preview never creates the workspace. Serialize check + save."""
    path = folder / "handoffs.sqlite3"
    if folder.is_symlink() or path.is_symlink():
        raise ValueError("Use a local workspace directory and database, without symlinks.")
    if save:
        folder.mkdir(mode=0o700, exist_ok=True)
    elif not path.exists():
        return sqlite3.connect(":memory:")
    return sqlite3.connect(path.as_uri() + ("?mode=rwc" if save else "?mode=ro"), uri=True)


def load(db, projects, save, selected=None, task=None, inputs=()):
    db.execute("BEGIN IMMEDIATE" if save else "BEGIN")
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name='handoffs'").fetchone():
        if save:
            db.execute("""CREATE TABLE handoffs (
                name TEXT PRIMARY KEY, owner TEXT, revision INTEGER,
                updated TEXT, record TEXT)""")
        return {}
    # Read payloads only for the selected tasks and their declared inputs.
    if task:
        pending = {f"{selected}/{task}", *inputs}
    else:
        query = "SELECT name FROM handoffs"
        names = (db.execute(query + " WHERE instr(name, ?) = 1", (selected + "/",))
                 if selected else db.execute(query))
        pending = {key for key, in names}
    rows = {}
    while pending:
        key = pending.pop()
        name = key.split("/", 1)[0]
        if name not in projects or key in rows:
            continue
        row = db.execute("SELECT owner, revision, updated, record FROM handoffs WHERE name=?",
                         (key,)).fetchone()
        if not row or row[0] != projects[name]["root"]:
            continue
        record = json.loads(row[3])
        rows[key] = dict(revision=row[1], updated=row[2], record=record)
        pending.update(record.get("uses", {}))
    return dict(sorted(rows.items()))


def check_inputs(rows, uses, trail=(), checked=None):
    """Explain the first invalid edge, including indirect changes."""
    if checked is None:
        checked = set()
    for key, expected in uses.items():
        if key in trail:
            return f"Dependency cycle at {key}"
        if key not in rows:
            return f"{key} r{expected} unavailable"
        row = rows[key]
        if row["revision"] != expected:
            return f"{key} r{expected} -> r{row['revision']}"
        if row["record"]["status"] != "verified":
            return f"{key} r{expected} is {row['record']['status']}"
        if key in checked:
            continue
        issue = check_inputs(rows, row["record"].get("uses", {}), (*trail, key), checked)
        checked.add(key)
        if issue:
            return issue
    return ""


def summary(rows, key):
    row = rows[key]
    record = row["record"]
    issue = check_inputs(rows, record.get("uses", {}))
    return dict(name=key, revision=row["revision"], updated=row["updated"],
                state="recheck" if issue else record["status"], reason=issue,
                next=record["next"])


def overview(rows, projects):
    result = []
    for name in sorted(projects):
        keys = [key for key in rows if key.startswith(name + "/")]
        if not keys:
            result.append(dict(name=name, state="new", next="Choose a task."))
        result.extend(summary(rows, key) for key in keys)
    return result


def resume(folder, rows, name, root, layout, task):
    shared = folder / "context.md"
    current = local_path(root, layout["current"])
    keys = [k for k in rows if k.startswith(name + "/")]
    if task:
        key = f"{name}/{task}"
        if key not in rows:
            raise ValueError("Unknown task. Resume the project to list its handoffs.")
        keys = [key]
    tasks = []
    for key in keys:
        record = rows[key]["record"]
        inputs = []
        for dep in record.get("uses", {}):
            if dep in rows:
                upstream = rows[dep]["record"]
                inputs.append(dict(summary(rows, dep), progress=upstream["progress"],
                                   limits=upstream["limits"]))
        tasks.append(dict(summary(rows, key), record=record, inputs=inputs))
    return dict(project=name, root=str(root), shared=snapshot(shared) if shared.exists() else "",
                current=snapshot(current), tasks=tasks)


def prepare(root, layout):
    raw = sys.stdin.buffer.read(MAX_ENTRY_BYTES + 1)
    if len(raw) > MAX_ENTRY_BYTES:
        raise ValueError("Keep the handoff under 12 KiB.")
    record = json.loads(raw, object_pairs_hook=unique_keys)
    if not isinstance(record, dict):
        raise ValueError("Expected a task object.")
    declared = "uses" in record
    uses = record.pop("uses", {})
    if not isinstance(uses, dict) or any(
            not k.isprintable() or k.count("/") != 1 or type(v) is not int or v < 1
            for k, v in uses.items()):
        raise ValueError("Map each Project/task in uses to a positive revision number.")
    render(record, root, local_path(root, layout["daily"]))
    if record["task"] != record["task"].strip() or record["task"] in (".", ".."):
        raise ValueError("Use a literal task ID without padding.")
    if declared:
        record["uses"] = uses
    return record


def close(db, rows, name, route, record, base, save):
    key = name + "/" + record["task"]
    old = rows.get(key, {})
    if old.get("revision", 0) != base:
        raise ValueError("Task changed. Resume it and use its current revision as --base.")
    uses = record.get("uses", {})
    issue = check_inputs(rows, uses, (key,))
    if issue:
        raise ValueError(issue + ". Check the input before saving.")
    if old.get("record", {}).get("uses") and "uses" not in record:
        raise ValueError("Review the previous inputs. Supply uses explicitly on this update.")
    if save:
        db.execute("""INSERT INTO handoffs VALUES (?, ?, ?, CURRENT_TIMESTAMP, ?)
            ON CONFLICT(name) DO UPDATE SET revision=excluded.revision,
            updated=excluded.updated, record=excluded.record WHERE owner=excluded.owner""",
                   (key, route["root"], base + 1, json.dumps(record, ensure_ascii=False)))
        if not db.total_changes:
            raise ValueError("This project name previously pointed elsewhere. Use a new name.")
        db.commit()
    return dict(name=key, revision=base + 1, saved=save, record=record)


def headline(item):
    version = f" r{item['revision']}" if "revision" in item else ""
    action = ("Check " + item["reason"]) if item.get("reason") else item["next"]
    return f"{item['name']}{version}  [{item['state']}]  {action}"


def display(result):
    if isinstance(result, list):
        return "\n".join(map(headline, result)) or "No projects. Create projects/routes.json."
    if "saved" in result:
        label = "Saved" if result["saved"] else "Preview only"
        return (f"{label}  {result['name']} r{result['revision']}\n"
                + json.dumps(result["record"], ensure_ascii=False, indent=2))
    lines = [f"{result['project']}  {result['root']}"]
    if result["shared"]:
        lines.append("Shared\n" + result["shared"])
    lines.append("Project note\n" + result["current"])
    for item in result["tasks"]:
        lines.append(headline(item) + f"  ({item['updated']} UTC)")
        for field, value in item["record"].items():
            if field != "task":
                data = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
                label = "recorded status" if field == "status" else field
                lines.append(f"  {label}: {data}")
        for dep in item["inputs"]:
            lines.append(f"  Input  {headline(dep)}\n    {dep['progress']}  {dep['limits']}")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--home", type=Path, default=BASE, help="root of private routes and workspace")
    parser.add_argument("--json", action="store_true")
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("status", help="list tasks and changed inputs without opening projects")
    start = commands.add_parser("resume", help="read shared context and one project or task")
    start.add_argument("project")
    start.add_argument("task", nargs="?")
    end = commands.add_parser("close", allow_abbrev=False, help="preview a handoff from JSON on stdin")
    end.add_argument("project")
    end.add_argument("--base", type=int, default=0, help="revision you started from, zero for new work")
    end.add_argument("--save", action="store_true", help="save the reviewed handoff locally")
    args = parser.parse_args()
    home = args.home.expanduser().resolve()
    folder = home / "workspace"
    projects, aliases = registry(home)
    if args.action != "status":
        name = aliases.get(args.project.casefold())
        if not name:
            raise ValueError("Unknown project. Check projects/routes.json.")
        route = projects[name]
        root = (home / Path(route["root"]).expanduser()).resolve()
        if not root.is_dir():
            raise ValueError("Project root unavailable.")
        layout = LAYOUTS[route["layout"]]
    save = args.action == "close" and args.save
    if args.action == "close":
        record = prepare(root, layout)
    with closing(connect(folder, save)) as db:
        if args.action == "status":
            result = overview(load(db, projects, False), projects)
        elif args.action == "resume":
            rows = load(db, projects, False, name, args.task)
            result = resume(folder, rows, name, root, layout, args.task)
        else:
            rows = load(db, projects, save, name, record["task"], record.get("uses", {}))
            result = close(db, rows, name, route, record, args.base, save)
    print(json.dumps(result, ensure_ascii=False, indent=2) if args.json else display(result))


if __name__ == "__main__":
    os.umask(0o077)
    try:
        main()
    except (ValueError, RuntimeError, OSError, sqlite3.Error) as error:
        sys.exit(f"memex: {error}")
