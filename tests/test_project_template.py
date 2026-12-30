"""Integration checks for a project with no registration or conversation archive."""
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

BASE = Path(__file__).resolve().parents[1]


class ResearchProject(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="research-project-")
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name).resolve()
        self.root = self.work / "Study One"

    def cli(self, script, *args, data=None, code=0):
        result = subprocess.run(
            [sys.executable, "-B", str(BASE / "scripts" / script), *args],
            input=data, capture_output=True, text=True, timeout=15, cwd=self.work,
        )
        self.assertEqual(result.returncode, code, (result.stdout, result.stderr))
        self.assertNotIn("Traceback", result.stderr)
        return result.stdout + result.stderr

    def test_start_outside_framework(self):
        self.cli("init.py", self.root.name)
        self.assertFalse((self.root / "code").exists())
        self.assertFalse((self.root / "resources").exists())
        self.assertFalse((self.root / ".git").exists())
        self.assertFalse((self.root / "memory").exists())
        self.assertTrue((self.root / ".claude/daily").is_dir())
        self.assertFalse(list((self.root / ".claude/daily").iterdir()))
        self.assertEqual(list(self.work.iterdir()), [self.root])
        self.cli("project.py", "--root", self.root.name, "--check")

    def test_full_project_and_document_links(self):
        self.root.mkdir()
        self.cli("init.py", self.root, "--code", "--resources")
        state = json.loads(self.cli("project.py", "--root", self.root, "--check", "--json"))
        paths = {item["role"]: item["path"] for item in state["paths"] if item["exists"]}
        for role, name in {"manuscripts": "papers", "software index": "code/README.md",
                           "output index": "output/README.md", "received inputs": "resources",
                           "current": ".claude/memory/current-state.md",
                           "daily template": ".claude/templates/daily.md"}.items():
            self.assertEqual(paths[role], str(self.root / name))
        for doc in self.root.rglob("*.md"):
            for link in re.findall(r"\]\(([^)]+)\)", doc.read_text()):
                self.assertTrue((doc.parent / link).exists(), (doc, link))

    def test_keep_existing_work(self):
        self.root.mkdir()
        original = self.root / ".note"
        original.write_text("author's edits")
        self.cli("init.py", self.root, "--code", code=2)
        self.assertEqual(list(self.root.iterdir()), [original])
        self.assertEqual(original.read_text(), "author's edits")
        empty = self.work / "empty"
        empty.mkdir()
        link = self.work / "link"
        link.symlink_to(empty, target_is_directory=True)
        self.cli("init.py", link, code=2)
        self.assertFalse(list(empty.iterdir()))

    def test_daily_round_trip(self):
        self.cli("init.py", self.root)
        record = json.loads((BASE / "examples/entry.json").read_bytes())
        record["evidence"] = ["output/check.txt"]
        args = ("project.py", "--root", self.root)
        self.cli(*args, "--entry", data=json.dumps(record), code=2)
        (self.root / "output/check.txt").write_text("two of three")
        draft = self.cli(*args, "--entry", data=json.dumps(record))
        day = self.root / ".claude/daily/2000-01-01.md"
        self.assertFalse(day.exists())
        day.write_text(draft, encoding="utf-8")
        self.assertIn("../../output/check.txt", draft)
        latest = json.loads(self.cli(*args, "--latest", "--json"))
        self.assertEqual(latest["handoff"], draft.strip())
        self.cli(*args, "--list", code=2)
        self.cli(*args, "unrelated", code=2)


if __name__ == "__main__":
    unittest.main()
