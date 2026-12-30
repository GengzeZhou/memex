"""Check the public entry point with fresh processes and synthetic projects."""
import concurrent.futures
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest

BASE = Path(__file__).resolve().parents[1]


class Workspace(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name).resolve()
        self.store = self.home / "workspace"
        self.routes = {"App": {"root": "tool", "layout": "standard", "aliases": ["dev"]},
                       "Paper": {"root": "study", "layout": "collection"},
                       "Web": {"root": "site", "layout": "standard"}}
        self.put("projects/routes.json", json.dumps(self.routes))
        self.put("study/.claude/memory/current-state.md", "RESULTS_NOTE")
        self.put("tool/memory/current.md", "CODE_NOTE")
        for root in ("tool", "study", "site"):
            self.put(root + "/proof.txt", "RAW_DATA")
        self.record = dict(task="metric", status="verified", goal="Check units",
                           progress="Recorded a fraction", verification="Compared units",
                           next="Update caption", limits="Example only", evidence=["proof.txt"])
        self.cmd = [sys.executable, "-B", BASE / "scripts/memex.py", "--home", self.home, "--json"]

    def put(self, path, value):
        path = self.home / path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(value, encoding="utf-8")
        return path

    def call(self, *args, data=None, fail=False):
        proc = subprocess.run([*self.cmd, *args], cwd=self.home, capture_output=True,
                              input=json.dumps(data), text=True, timeout=15)
        self.assertNotIn("Traceback", proc.stderr)
        if fail:
            self.assertNotEqual(proc.returncode, 0)
            return proc.stderr
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return json.loads(proc.stdout)

    def save(self, project="App", base=0, fail=False, **fields):
        return self.call("close", project, "--base", str(base), "--save",
                         data=dict(self.record, **fields), fail=fail)

    def states(self):
        return {row["name"]: row["state"] for row in self.call("status")}

    def test_preview_leaves_no_store(self):
        self.assertEqual(self.states(), {"App": "new", "Paper": "new", "Web": "new"})
        self.assertEqual(self.call("resume", "dev")["tasks"], [])
        self.assertFalse(self.call("close", "App", data=self.record)["saved"])
        self.assertFalse(self.store.exists())
        self.call("resume", "App", "absent", fail=True)
        self.call("close", "App", "--sav", data=self.record, fail=True)
        self.assertFalse(self.store.exists())

    def test_scope_and_aliases(self):
        self.put("workspace/context.md", "SHARED_NOTE")
        self.put("history/trace.json", "PRIVATE_TRACE")
        self.save("dev")
        self.save("Paper", task="table", uses={"App/metric": 1})
        self.save("Paper", task="intro", progress="OTHER_TASK")
        self.save("Web", progress="OTHER_OWNER")
        state = self.call("resume", "PAPER", "table")
        self.assertEqual(state["current"], "RESULTS_NOTE")
        self.assertEqual(state["shared"], "SHARED_NOTE")
        self.assertEqual(state["tasks"][0]["inputs"][0]["name"], "App/metric")
        for name in ("CODE_NOTE", "PRIVATE_TRACE", "OTHER_TASK", "OTHER_OWNER", "RAW_DATA"):
            self.assertNotIn(name, str(state))
        self.assertNotIn("SHARED_NOTE", str(self.call("status")))
        self.assertNotIn(b"RAW_DATA", (self.store / "handoffs.sqlite3").read_bytes())
        self.assertEqual(len(self.call("resume", "Paper")["tasks"]), 2)
        self.assertEqual((self.home / "study/.claude/memory/current-state.md").read_text(),
                         "RESULTS_NOTE")

    def test_change_propagates_and_recheck_resolves(self):
        self.save()
        self.save("Paper", task="table", uses={"App/metric": 1})
        self.save("Web", task="chart", uses={"Paper/table": 1})
        self.save("Web", task="nav", status="partial")
        self.save(base=1, progress="Changed units")
        self.assertEqual(self.states(), {"App/metric": "verified", "Paper/table": "recheck",
                                        "Web/chart": "recheck", "Web/nav": "partial"})
        self.save("Paper", task="table", base=1, fail=True, uses={"App/metric": 1})
        self.save("Paper", task="table", base=1, fail=True)
        self.save("Web", task="chart", base=1, fail=True, uses={"Paper/table": 1})
        self.save("Paper", task="table", base=1, uses={"App/metric": 2})
        self.assertEqual(self.states()["Paper/table"], "verified")
        self.assertEqual(self.states()["Web/chart"], "recheck")
        self.save("Web", task="chart", base=1, uses={"Paper/table": 2})
        self.assertEqual(self.states()["Web/chart"], "verified")

    def test_no_blind_overwrite(self):
        self.save()
        self.save(base=1, progress="Updated")
        self.assertIn("Task changed", self.save(base=1, fail=True))
        self.save(fail=True)
        task = self.call("resume", "App", "metric")["tasks"][0]
        self.assertEqual(task["revision"], 2)
        self.assertEqual(task["record"]["progress"], "Updated")

    def test_concurrent_writers(self):
        def write(task):
            return subprocess.run([*self.cmd, "close", "App", "--save"], cwd=self.home,
                                  input=json.dumps(dict(self.record, task=task)), text=True,
                                  capture_output=True, timeout=15)
        with concurrent.futures.ThreadPoolExecutor(4) as workers:
            results = list(workers.map(write, ("a", "a", "b", "c")))
        self.assertEqual(sorted(r.returncode for r in results), [0, 0, 0, 1])
        self.assertIn("Task changed", "".join(r.stderr for r in results))
        self.assertEqual(len(self.call("resume", "app")["tasks"]), 3)

    def test_evidence_and_input_validation(self):
        self.save(status="partial")
        self.save("Web", uses={"App/metric": 1}, fail=True)
        self.save(base=1)
        for value in [None, [], {"Web/no": 1}, {"App/metric": True}, {"App/metric": 0}]:
            self.save("Web", uses=value, fail=True)
        self.save("Web", uses={"App/metric": 2})
        self.assertIn("cycle", self.save(base=2, uses={"Web/metric": 1}, fail=True))
        for name in ("../tool/proof.txt", "missing", ".env"):
            self.save("Paper", evidence=[name], fail=True)
        self.save("Paper", run=dict(id="a", protocol="b", scored=2, total=3), fail=True)

    def test_project_change_cannot_revive_old_record(self):
        self.save(progress="OLD_RECORD")
        self.save("Paper", uses={"App/metric": 1})
        self.routes["App"]["root"] = "site"
        self.put("projects/routes.json", json.dumps(self.routes))
        self.assertNotIn("OLD_RECORD", str(self.call("resume", "App")))
        self.assertEqual(self.states()["Paper/metric"], "recheck")
        self.save(fail=True)

    def test_private_files_and_symlinks(self):
        outside = self.home / "outside"
        outside.mkdir()
        self.store.symlink_to(outside, target_is_directory=True)
        self.save(fail=True)
        self.assertFalse(list(outside.iterdir()))
        self.store.unlink()
        self.store.mkdir()
        (self.store / "handoffs.sqlite3").symlink_to(outside / "file")
        self.save(fail=True)
        self.assertFalse(list(outside.iterdir()))

    def test_resume_does_not_parse_other_tasks(self):
        self.save()
        self.save("Paper")
        with sqlite3.connect(self.store / "handoffs.sqlite3") as db:
            db.execute("UPDATE handoffs SET record='bad' WHERE name='Paper/metric'")
        self.assertEqual(self.call("resume", "App", "metric")["tasks"][0]["revision"], 1)

    def test_workspace_demo(self):
        output = subprocess.check_output([sys.executable, "-B", BASE / "examples/workspace.py"],
                                         cwd=self.home, env=dict(os.environ, HOME=str(self.home)),
                                         text=True, timeout=25)
        self.assertIn("Paper/table r1  [recheck]", output)
        self.assertIn("Paper/table r2  [verified]", output)
        self.assertEqual(output.count("Website/nav r1  [partial]"), 3)
        self.assertFalse(self.store.exists())


if __name__ == "__main__":
    unittest.main()
