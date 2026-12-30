#!/usr/bin/env python3
"""Create a self-contained research project in a new or empty directory."""
import argparse
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / "templates/research"
FILES = (
    "AGENTS.md", "CLAUDE.md", "papers/README.md", "output/README.md",
    ".claude/README.md", ".claude/memory/current-state.md",
    ".claude/memory/decisions.md", ".claude/memory/glossary.md",
    ".claude/templates/daily.md", ".claude/agent/CHANGELOG.md",
)


def create(target, code=False, resources=False):
    if target.is_symlink() or (target.exists() and (not target.is_dir() or any(target.iterdir()))):
        raise ValueError("Choose a new or empty directory. Existing work was left alone.")
    names = list(FILES)
    if code:
        names.append("code/README.md")
    if resources:
        names.append("resources/README.md")

    # Only starter files are eligible. Read them before touching the destination.
    files = {}
    for name in names:
        source = SOURCE / name
        if source.resolve() != source or not source.is_file():
            raise ValueError(f"Missing or symlinked starter file: {name}")
        files[name] = source.read_bytes()
    files[".gitignore"] = (
        b"# Keep this workspace local. Manage nested repositories separately.\n"
        b"/*\n!/.gitignore\n"
    )
    target.mkdir(mode=0o700, exist_ok=True)
    for name, content in files.items():
        path = target / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as handle:
            handle.write(content)
    (target / ".claude/daily").mkdir()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="project folder inside an existing parent")
    parser.add_argument("--code", action="store_true", help="include the local software index")
    parser.add_argument("--resources", action="store_true", help="include the input inventory")
    args = parser.parse_args()
    try:
        root = args.directory.expanduser()
        create(root, args.code, args.resources)
    except (ValueError, OSError, RuntimeError) as error:
        parser.error(str(error))
    print(f"Created {root.resolve()}")
    print("Open this project directly. Start with AGENTS.md, then fill in CLAUDE.md")
    print("and .claude/memory/current-state.md. No registration or Git setup required.")


if __name__ == "__main__":
    main()
