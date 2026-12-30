"""Try the CLI in a temporary synthetic project without opening local routes."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

EXAMPLES = Path(__file__).resolve().parent


def main():
    with tempfile.TemporaryDirectory(prefix="memex-demo-") as temp:
        base = Path(temp)
        scripts = base / "scripts"
        scripts.mkdir()
        for name in ("project.py", "entry.py"):
            shutil.copyfile(EXAMPLES.parent / "scripts" / name, scripts / name)
        owner = base / "projects/Study"
        for folder in ("memory/daily", "inputs"):
            (owner / folder).mkdir(parents=True)
        shutil.copyfile(EXAMPLES / "routes.json", base / "projects/routes.json")
        (owner / "README.md").write_text("# Synthetic study\n", encoding="utf-8")
        (owner / "memory/current.md").write_text("Expected cases: 1, 2, 3.\n", encoding="utf-8")
        (owner / "inputs/scores.csv").write_text("case,score\n1,1\n2,0\n", encoding="utf-8")

        def run(*args, data=None):
            return subprocess.check_output(
                [sys.executable, "-B", "scripts/project.py", *args],
                cwd=base, input=data, text=True,
            )

        print(run("--list"))
        print(run("demo", "--check", "--current"))
        draft = run("demo", "--entry", data=(EXAMPLES / "entry.json").read_text(encoding="utf-8"))
        # Only this demo writes the synthetic draft, in its temporary directory.
        (owner / "memory/daily/2000-01-01.md").write_text(draft, encoding="utf-8")
        state = json.loads(run("demo", "--latest", "--json"))
        if state["handoff"] != draft.strip():
            raise RuntimeError("The handoff did not round-trip.")
        print("\nRecovered handoff\n" + state["handoff"])


if __name__ == "__main__":
    main()
