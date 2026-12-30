"""Three projects and separate sessions. Everything except the tools is temporary."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def demo(home):
    def put(path, text):
        file = home / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text, encoding="utf-8")
        return file

    def run(*args, data=None):
        return subprocess.check_output(
            [sys.executable, "-B", SCRIPTS / "memex.py", "--home", home, *args],
            cwd=home, input=json.dumps(data), text=True)

    def save(project, task, progress, evidence, check, next_step, base=0, **extra):
        record = dict(task=task, status="verified", goal="Check the example " + task,
                      progress=progress, evidence=[evidence], verification=check,
                      limits="Synthetic example only.", next=next_step)
        record.update(extra)
        run("close", project, "--base", str(base), "--save", data=record)

    put("projects/routes.json", json.dumps({
        "Evaluator": {"root": "tool", "layout": "standard"},
        "Paper": {"root": "study", "layout": "collection"},
        "Website": {"root": "site", "layout": "standard"},
    }))
    put("workspace/context.md", "Check units before publishing a number.")
    subprocess.check_call([sys.executable, "-B", SCRIPTS / "init.py", home / "study"],
                          stdout=subprocess.DEVNULL)
    put("study/.claude/memory/current-state.md", "The results table should match the export.")
    score = put("tool/score.txt", f"{3 / 4:.2f}")
    if score.read_text() != "0.75":
        raise RuntimeError("Unexpected fraction.")
    save("Evaluator", "metric", "Exported a fraction.", "score.txt",
         "Checked 3 out of 4.", "Keep the unit explicit.")
    table = put("study/output/table.txt", "Accuracy 0.75")
    if table.read_text().split()[-1] != score.read_text():
        raise RuntimeError("Unexpected table value.")
    save("Paper", "table", "Table uses 0.75.", "output/table.txt",
         "Compared the cell to the export.", "Review the caption.", uses={"Evaluator/metric": 1})
    page = put("site/index.html", '<nav><a href="#info">Info</a></nav>')
    if "#info" not in page.read_text():
        raise RuntimeError("Missing link.")
    save("Website", "nav", "Added the Info link.", "index.html",
         "Checked the link text.", "Add the target section.", status="partial")
    print("Before the unit change\n" + run("status"))

    score.write_text(f"{3 / 4:.0%}")
    if score.read_text() != "75%":
        raise RuntimeError("Unexpected percentage.")
    save("Evaluator", "metric", "Export now uses percentages.", "score.txt",
         "Checked that 3 out of 4 is 75%.", "Keep the unit explicit.", base=1)
    print("After the unit change\n" + run("status"))
    print("A new session resumes the paper\n" + run("resume", "Paper", "table"))

    table.write_text("Accuracy 75%")
    if table.read_text().split()[-1] != score.read_text():
        raise RuntimeError("Table still needs checking.")
    save("Paper", "table", "Table now uses 75%.", "output/table.txt",
         "Rechecked the cell and unit.", "Review the caption.", base=1,
         uses={"Evaluator/metric": 2})
    print("After checking the new export\n" + run("status"))


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="memex-workspace-") as temp:
        demo(Path(temp).resolve())
