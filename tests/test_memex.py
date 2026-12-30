"""Exercise the CLI from synthetic, isolated directories."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

SOURCE = Path(__file__).resolve().parents[1]
SCRIPTS = ("project.py", "entry.py")


class Memex(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="memex-test-")
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name).resolve()
        self.base = self.work / "memex"
        self.home = self.work / "home"
        self.home.mkdir()
        (self.base / "scripts").mkdir(parents=True)
        for name in SCRIPTS:
            shutil.copy2(SOURCE / "scripts" / name, self.base / "scripts" / name)
        self.bin = self.work / "bin"
        self.bin.mkdir()
        self.env = dict(PATH=f"{self.bin}:{os.environ['PATH']}", HOME=str(self.home),
                        TMPDIR=str(self.work), GIT_CONFIG_NOSYSTEM="1",
                        GIT_CONFIG_GLOBAL=os.devnull, PYTHONDONTWRITEBYTECODE="1")
        for name in ("ssh", "git", "rsync", "scp", "curl", "wget"):
            self.fake(name, 'echo "unexpected" >> "$HOME/network"; exit 9')
        self.routes = self.example("routes")
        self.record = self.example("entry")
        self.routes["Paper"] = {"root": "~/owner", "layout": "collection", "aliases": ["venue"]}
        self.owner = self.home / "owner"
        self.study = self.base / "projects/Study"
        self.save_routes()
        for path in ("AGENTS.md", "CLAUDE.md", ".claude/memory/current-state.md",
                     ".claude/daily/2026-03-02.md", ".claude/daily/2026-02-30.md",
                     ".claude/daily/2026-03-01.md"):
            self.put(self.owner / path, "FOREIGN_NOTE")
        for path in ("README.md", "memory/current.md", "inputs/scores.csv"):
            self.put(self.study / path, "SELECTED_NOTE")
        self.put(self.base / "history/local/projects/a/session.jsonl", "SECRET_PROMPT")
        self.put(self.base / "mirror/old/README.md", "MIRROR_SECRET")
        self.put(self.base / "schedule/deadlines.md", "SECRET_SCHEDULE")

    def tearDown(self):
        self.assertFalse((self.home / "network").exists(), "Unexpected external command")

    def put(self, path, text):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def fake(self, name, body):
        path = self.bin / name
        self.put(path, "#!/bin/sh\n" + body + "\n")
        path.chmod(0o700)

    def example(self, name):
        return json.loads((SOURCE / f"examples/{name}.json").read_bytes())

    def save_routes(self):
        self.put(self.base / "projects/routes.json", json.dumps(self.routes))

    def files(self):
        return {p: p.read_bytes() for p in self.work.rglob("*") if p.is_file()}

    def call(self, *args, code=0, stdin=""):
        path = str(self.base / "scripts/project.py")
        cmd = [sys.executable, path]
        r = subprocess.run([*cmd, *args], input=stdin, cwd=self.work, env=self.env,
                           capture_output=True, text=True, timeout=12)
        self.assertEqual(r.returncode, code, (args, r.stdout, r.stderr))
        self.assertNotIn("Traceback", r.stderr)
        return r.stdout + r.stderr

    def test_no_routes(self):
        (self.base / "projects/routes.json").unlink()
        self.assertEqual(json.loads(self.call("--list", "--json")), [])
        self.assertIn("No local projects", self.call())
        self.call("demo", code=2)

    def test_default_read_only(self):
        before = self.files()
        for args in ((), ("--list",), ("demo",), ("demo", "--check"), ("venue", "--json")):
            result = self.call(*args)
            for secret in ("FOREIGN_NOTE", "SELECTED_NOTE", "SECRET_PROMPT",
                           "MIRROR_SECRET", "SECRET_SCHEDULE"):
                self.assertNotIn(secret, result)
        self.assertEqual(before, self.files())

    def test_alias_and_owner(self):
        listing = json.loads(self.call("--list", "--json"))
        self.assertEqual(len(listing), 2)
        for alias in ("DeMo", "study"):
            state = json.loads(self.call(alias, "--current", "--json"))
            self.assertEqual(state["project"], "Study")
            self.assertEqual(state["snapshot"], "SELECTED_NOTE")

    def test_fail_closed(self):
        for args in (("demo", "--check-remote"), ("--entry",), ("--current",),
                     ("demo", "--entry", "--json"), ("demo", "--entry", "--check")):
            self.call(*args, code=2)
        self.put(self.base / "projects/routes.json", '{"Study": {}, "Study": {}}')
        self.assertIn("Duplicate", self.call("--list", code=2))

    def test_missing_and_ambiguous(self):
        for query in ("Pape", "unknown", "../Study"):
            self.assertIn("Unknown project", self.call(query, code=2))
        self.routes["PaperTwo"] = dict(root="missing", layout="standard")
        self.save_routes()
        self.assertIn("MISSING", self.call("PaperTwo", "--check", code=1))
        self.routes["PaperTwo"]["aliases"] = ["Venue"]
        self.save_routes()
        self.assertIn("Ambiguous", self.call("venue", code=2))

    def test_no_need_for_old_configuration(self):
        for name in ("config.yaml", "workspaces.yaml", "projects/registry.yaml"):
            self.put(self.base / name, "malformed: [PRIVATE_VALUE")
        self.assertIn("Study", self.call("demo", "--check"))
        self.assertNotIn("PRIVATE_VALUE", self.call("--list"))

    def test_owner_scoped_filenames(self):
        result = self.call("venue", "--check")
        self.assertIn(str(self.owner / ".claude/daily/2026-03-02.md"), result)
        self.assertNotIn("2026-02-30", result)
        self.assertNotIn("2026-03-01", result)
        self.assertNotIn(str(self.study), result)

    def test_snapshot_budget(self):
        for content in ("SENSITIVE\n" * 101, "SENSITIVE" * 3000):
            self.put(self.study / "memory/current.md", content)
            result = self.call("demo", "--current")
            self.assertIn("Long snapshot", result)
            self.assertNotIn("SENSITIVE", result)

    def test_reference_escape(self):
        (self.study / "inputs/escape").symlink_to(self.owner / "AGENTS.md")
        self.routes["Study"]["links"] = {"unsafe": "inputs/escape"}
        self.save_routes()
        self.assertIn("symlink", self.call("demo", code=2))

    def draft(self, code=0, **updates):
        return self.call("demo", "--entry", stdin=json.dumps(dict(self.record, **updates)), code=code)

    def test_draft_is_read_only(self):
        self.put(self.study / "inputs/figure 1#.csv", "SYNTHETIC")
        before = self.files()
        result = self.draft(evidence=["inputs/figure 1#.csv"])
        self.assertIn("../../inputs/figure%201%23.csv", result)
        self.assertIn("2/3 scored", result)
        self.assertIn("partial", result)
        self.assertNotIn("SYNTHETIC", result)
        self.assertEqual(before, self.files())

    def test_resume_only_final_record(self):
        path = self.study / "memory/daily/2026-05-06.md"
        draft = self.draft(next="Check last case.")
        self.put(path, "# Daily\n" + "OLD PRIVATE TASK\n" * 2000 + self.draft(task="older") + "\n" + draft)
        self.assertNotIn("Check last case.", self.call("demo"))
        state = json.loads(self.call("demo", "--latest", "--json"))
        self.assertEqual(state["handoff"], draft.strip())
        self.put(path, draft + "\n## Owner correction\nPRIVATE_NOTE\n")
        result = self.call("demo", "--latest")
        self.assertIn("another format", result)
        self.assertNotIn("PRIVATE_NOTE", result)
        self.assertNotIn("Check last case.", result)

    def test_resume_without_experiment(self):
        self.record.pop("run")
        draft = self.draft(status="blocked", evidence=[])
        self.put(self.study / "memory/daily/2026-05-07.md", draft)
        self.assertIn(draft.strip(), self.call("demo", "--latest", "--check"))

    def test_evidence_and_coverage(self):
        self.assertIn("Incomplete coverage", self.draft(status="verified", code=2))
        full = dict(self.record["run"], scored=3)
        self.assertIn("3/3 scored", self.draft(status="verified", run=full))
        for bad in (True, -1, 4, 1.2):
            self.draft(run=dict(full, scored=bad), code=2)
        self.record.pop("run")
        self.draft(status="verified", evidence=[], code=2)
        self.draft(status="verified", verification=" ", code=2)
        self.draft(status="verified", limits="missing\n## injected", code=2)
        self.assertIn("none yet", self.draft(status="blocked", evidence=[]))
        self.assertIn("planned", self.draft(status="planned", evidence=[]))

    def test_unsafe_evidence(self):
        (self.study / "inputs/escape").symlink_to(self.owner / "AGENTS.md")
        self.put(self.study / ".env", "PRIVATE")
        (self.study / "private-link").symlink_to(self.study / ".env")
        for path in ("../routes.json", str(self.owner / "AGENTS.md"), "missing", "inputs/escape",
                     ".env", "inputs", "private-link"):
            self.draft(evidence=[path], code=2)

    def test_demo_uses_its_own_routes(self):
        before = self.files()
        out = subprocess.check_output([sys.executable, str(SOURCE / "examples/demo.py")],
                                      cwd=self.base, env=self.env, text=True, timeout=15)
        self.assertIn("Recovered handoff", out)
        self.assertIn("2/3 scored", out)
        self.assertNotIn("SELECTED_NOTE", out)
        self.assertEqual(before, self.files())

    def test_plugin_contract(self):
        plugin = SOURCE / ".claude/skills/memex"
        self.assertEqual(json.loads((plugin / ".claude-plugin/plugin.json").read_bytes())["name"], "memex")
        for name in ("work", "status", "plan", "close"):
            prompt = (plugin / "commands" / (name + ".md")).read_text()
            self.assertNotIn("!`", prompt)
        self.assertIn("python3 scripts/project.py", (plugin / "commands/work.md").read_text())

    def test_git_default_visibility(self):
        git = shutil.which("git")
        if not git:
            self.skipTest("git unavailable")
        shutil.copyfile(SOURCE / ".gitignore", self.base / ".gitignore")
        def run(*args):
            return subprocess.check_output([git, *args], cwd=self.base, env=self.env, text=True)
        run("init", "-q")
        exposed = {"AGENTS.md", ".claude/skills/memex/commands/close.md", "tests/test_memex.py"}
        for name in (*exposed, "context/note.md", "config.yaml", ".env", "workspaces.yaml",
                     "output/a.pdf", "reports/index.html", "tmp/cache", ".claude/projects/p/secret",
                     ".claude/settings.local.json", ".claude/daily/day.md", "scripts/private.py",
                     "tests/private.json", ".claude/skills/memex/commands/private.md", "unknown.md"):
            self.put(self.base / name, "fixture")
        visible = set(run("ls-files", "--others", "--exclude-standard").splitlines())
        self.assertEqual(visible, exposed | {".gitignore"} | {"scripts/" + s for s in SCRIPTS})


if __name__ == "__main__":
    unittest.main()
