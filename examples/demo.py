"""Run a synthetic coverage audit in a temporary research project."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

BASE = Path(__file__).resolve().parents[1]
AUDIT = """from pathlib import Path
import sys

expected = set(Path(sys.argv[1]).read_text().splitlines())
observed = set(Path(sys.argv[2]).read_text().splitlines())
print(f"{len(expected & observed)}/{len(expected)} scored")
print("missing:", sorted(expected - observed))
"""


def main():
    with tempfile.TemporaryDirectory(prefix="memex-demo-") as temp:
        root = Path(temp) / "Study"

        def run(script, *args, data=None):
            return subprocess.check_output([sys.executable, "-B", str(script), *args],
                                           cwd=temp, input=data, text=True)

        def save(name, content):
            path = root / name
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_text(content, encoding="utf-8")

        def project(*args, data=None):
            return run(BASE / "scripts/project.py", "--root", root, *args, data=data)

        run(BASE / "scripts/init.py", root, "--code", "--resources")
        save("resources/expected.txt", "1\n2\n3\n")
        save("resources/observed.txt", "1\n2\n")
        save("code/audit/check.py", AUDIT)
        result = run(root / "code/audit/check.py", root / "resources/expected.txt",
                     root / "resources/observed.txt")
        if result.splitlines() != ["2/3 scored", "missing: ['3']"]:
            raise RuntimeError("Unexpected coverage in the synthetic example.")

        save("code/README.md", "# Code\n\n[Audit](audit/check.py) · Python 3 · "
             "`python3 code/audit/check.py resources/expected.txt resources/observed.txt`\n")
        save("output/coverage/check.txt", result)
        save("output/README.md", "# Current outputs\n\n[Coverage audit](coverage/check.txt)"
             " · partial, 2/3 · checked 2000-01-01 · [source](../code/audit/check.py) · "
             "rebuild from the project root with "
             "`python3 code/audit/check.py resources/expected.txt resources/observed.txt`\n")
        save("papers/study/draft.md", "Case 3 is missing. No full-split result is available.\n")
        save(".claude/memory/current-state.md", "Case 3 missing. Check the attempt log next.\n")
        print(project("--check", "--current"))

        record = json.loads((BASE / "examples/entry.json").read_bytes())
        record["evidence"] = ["output/coverage/check.txt", "code/audit/check.py"]
        draft = project("--entry", data=json.dumps(record))
        save(".claude/daily/2000-01-01.md", draft)
        state = json.loads(project("--latest", "--json"))
        if state["handoff"] != draft.strip():
            raise RuntimeError("The handoff did not round-trip.")
        print("\nRecovered handoff\n" + state["handoff"])


if __name__ == "__main__":
    main()
