#!/usr/bin/env python3
"""Locate a local project and prepare an evidence-backed handoff."""
import argparse
from datetime import date
import json
from pathlib import Path
import re
import sys

if __name__ == "__main__":
    sys.dont_write_bytecode = True

from entry import last_entry, local_path, render

BASE = Path(__file__).resolve().parents[1]
LAYOUTS = {
    "collection": {
        "instructions": "AGENTS.md", "brief": "CLAUDE.md",
        "current": ".claude/memory/current-state.md",
        "decisions": ".claude/memory/decisions.md",
        "daily": ".claude/daily", "glossary": ".claude/memory/glossary.md",
        "agent changes": ".claude/agent/CHANGELOG.md",
    },
    "standard": {
        "brief": "README.md", "current": "memory/current.md",
        "decisions": "memory/decisions.md", "daily": "memory/daily",
    },
}

RESEARCH_PATHS = {
    "daily template": ".claude/templates/daily.md",
    "topic notes": ".claude/memory/projects",
    "manuscripts": "papers", "software index": "code/README.md",
    "received inputs": "resources", "output index": "output/README.md",
}
DIRECTORIES = {"daily", "manuscripts", "received inputs", "topic notes"}


def project_paths(root, layout, route):
    paths = dict(LAYOUTS[layout])
    if layout == "collection":
        paths.update({role: name for role, name in RESEARCH_PATHS.items()
                      if role not in route.get("links", {})})
    return {role: local_path(root, name) for role, name in paths.items()}


def unique_keys(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Duplicate JSON key.")
    return obj


def registry(base=BASE):
    """Index exact names without visiting project directories."""
    path = base / "projects/routes.json"
    if not path.exists():
        return {}, {}
    items = json.loads(path.read_bytes(), object_pairs_hook=unique_keys)
    if not isinstance(items, dict):
        raise ValueError("Expected projects/routes.json to map names to routes.")
    index = {}
    for key, info in items.items():
        if (not isinstance(info, dict) or info.keys() - {"root", "layout", "aliases", "links"}
                or not isinstance(info.get("root"), str) or not info["root"].strip()
                or not isinstance(info.get("layout"), str) or info["layout"] not in LAYOUTS
                or not isinstance(info.get("aliases", []), list)
                or not isinstance(info.get("links", {}), dict)):
            raise ValueError("Invalid route. See examples/routes.json.")
        reserved = {*LAYOUTS[info["layout"]], "owner", "latest daily"}
        if info.get("links", {}).keys() & reserved:
            raise ValueError("A link cannot replace a built-in layout path.")
        for name in [key, *info.get("aliases", [])]:
            if not isinstance(name, str) or not re.fullmatch(r"[\w][\w.+ -]*", name):
                raise ValueError("Invalid project name or alias.")
            if index.setdefault(name.casefold(), key) != key:
                raise ValueError("Ambiguous project name or alias in projects/routes.json.")
    return items, index


def list_projects(items, as_json):
    rows = [{"project": key, "layout": info["layout"], "aliases": info.get("aliases", [])}
            for key, info in sorted(items.items())]
    if as_json:
        print(json.dumps(rows, indent=2, ensure_ascii=False))
    elif not rows:
        print("No local projects. Try python3 examples/demo.py or create projects/routes.json.")
    else:
        for row in rows:
            print(f"{row['project']:22} {row['layout']:12} {', '.join(row['aliases'])}")


def latest_daily(folder):
    if not folder.is_dir():
        return None
    for path in sorted(folder.glob("????-??-??.md"), reverse=True):
        try:
            day = date.fromisoformat(path.stem)
        except ValueError:
            continue
        if day.isoformat() == path.stem and not path.is_symlink() and path.is_file():
            return path
    return None


def snapshot(path):
    if not path.is_file() or path.is_symlink():
        return "Current note missing or symlinked. Inspect the owner source."
    with path.open("rb") as handle:
        data = handle.read(12289)
    text = data.decode("utf-8", errors="replace")
    if len(data) > 12288 or len(text.splitlines()) > 100:
        return "Long snapshot. Consult the relevant section at source."
    return text.strip() or "Empty snapshot."


def brief(key, route, args):
    root = (BASE / Path(route["root"]).expanduser()).resolve()
    layout = route["layout"]
    paths = project_paths(root, layout, route)
    if args.entry:
        if not root.is_dir():
            raise ValueError("Owner root unavailable.")
        print(render(json.load(sys.stdin, object_pairs_hook=unique_keys), root, paths["daily"]))
        return True

    refs = []

    def add(role, path, exists, required=False):
        refs.append(dict(role=role, path=str(path), exists=exists, required=required))

    add("owner", root, root.is_dir(), True)
    for role, path in paths.items():
        exists = path.is_dir() if role in DIRECTORIES else path.is_file()
        add(role, path, exists, role in ("instructions", "brief", "current"))
    latest = latest_daily(paths["daily"])
    if latest:
        add("latest daily", latest, True)
    for role, name in route.get("links", {}).items():
        path = local_path(root, name)
        add(role, path, path.is_file() or path.is_dir(), True)

    ok = all(r["exists"] for r in refs if r["required"])
    out = dict(project=key, layout=layout, paths=refs, paths_ok=ok)
    if args.current:
        out["snapshot"] = snapshot(paths["current"])
    if args.latest:
        out["handoff"] = last_entry(latest)
    if args.json:
        print(json.dumps(out, ensure_ascii=False, indent=2))
    else:
        print(f"# {key} ({layout})")
        for ref in refs:
            state = "ok" if ref["exists"] else ("MISSING" if ref["required"] else "absent")
            print(f"  [{state}] {ref['role']}: {ref['path']}")
        for field in ("snapshot", "handoff"):
            if field in out:
                print(f"\nRecorded {field} (recheck against source)\n{out[field]}")
        print("\nPath checks only. Verify claims against the source.")
    return ok


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("project", nargs="?", help="exact project name or alias")
    parser.add_argument("--root", type=Path, help="open a research project directly, without a registry")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--list", action="store_true", help="list names without visiting projects")
    mode.add_argument("--check", action="store_true", help="exit 1 on missing required references")
    mode.add_argument("--entry", action="store_true", help="render a daily draft from JSON on stdin")
    parser.add_argument("--current", action="store_true", help="include a compact snapshot")
    parser.add_argument("--latest", action="store_true", help="include the final structured handoff")
    parser.add_argument("--json", action="store_true", help="machine-readable paths or list")
    args = parser.parse_args()
    if args.list and args.project:
        parser.error("Use --list without a project.")
    if not args.project and not args.root and (args.check or args.entry or args.current or args.latest):
        parser.error("Select a project.")
    if args.entry and (args.json or args.current or args.latest):
        parser.error("Use --entry on its own with a project name.")
    if args.root:
        if args.project or args.list:
            parser.error("Use --root instead of a registered name or inventory command.")
        root = args.root.expanduser().resolve()
        route = {"root": str(root), "layout": "collection"}
        ok = brief(root.name, route, args)
        return 1 if args.check and not ok else 0
    items, index = registry()
    if not args.project:
        list_projects(items, args.json)
        return 0
    key = index.get(args.project.casefold())
    if not key:
        parser.error("Unknown project. See --list.")
    ok = brief(key, items[key], args)
    return 1 if args.check and not ok else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, RuntimeError, OSError) as error:
        print(f"memex: {error}", file=sys.stderr)
        sys.exit(2)
