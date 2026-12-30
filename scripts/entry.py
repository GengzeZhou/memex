"""Turn a small, user-supplied task record into a Markdown daily entry."""
from pathlib import Path
import re
from urllib.parse import quote

MAX_ENTRY_BYTES = 12 * 1024
PRIVATE_DIRS = {".git", ".ssh", ".aws", "history", "mirror"}
PRIVATE_FILES = {"config.yaml", "workspaces.yaml", "settings.local.json"}


def local_path(root, name):
    """Restrict references to existing or planned paths inside the selected owner."""
    if not isinstance(name, str) or not name.strip() or not name.isprintable():
        raise ValueError("Expected a project-relative path.")
    path = Path(name)
    if path.is_absolute() or ".." in path.parts or name.startswith("~"):
        raise ValueError("Use paths relative to the project root.")
    target = root / path
    real = target.resolve()
    if not real.is_relative_to(root):
        raise ValueError("Reference leaves the project through a symlink.")
    for rel in (path, real.relative_to(root)):
        if (PRIVATE_DIRS.intersection(rel.parts) or rel.name.startswith(".env")
                or rel.name in PRIVATE_FILES):
            raise ValueError("Use a project file outside private stores.")
    return target


def line(value, label):
    if not isinstance(value, str) or not value.strip() or not value.isprintable() or len(value) > 500:
        raise ValueError(f"{label} must be a single nonempty line of at most 500 characters.")
    return value.strip()


def render(record, root, daily):
    """Check structure and reference existence, never infer a claim from file presence."""
    fields = ("goal", "progress", "verification", "limits", "next")
    if not isinstance(record, dict) or record.keys() - {*fields, "task", "status", "evidence", "run"}:
        raise ValueError("Expected one task object using the fields in examples/entry.json.")
    task = line(record.get("task"), "task")
    if not re.fullmatch(r"[\w.-]{1,80}", task):
        raise ValueError("Use a short task ID with letters, digits, dots, hyphens or underscores.")
    status = record.get("status")
    if status not in ("planned", "blocked", "partial", "verified"):
        raise ValueError("Expected planned, blocked, partial or verified.")
    values = {key: line(record.get(key), key) for key in fields}
    refs = record.get("evidence", [])
    if not isinstance(refs, list) or len(refs) > 12:
        raise ValueError("Evidence must be a list of at most 12 project-relative files.")
    if status in ("partial", "verified") and not refs:
        raise ValueError("Partial and verified work require a source or evidence file.")
    links = []
    for ref in refs:
        path = local_path(root, ref)
        if not path.is_file():
            raise ValueError("Evidence file missing in the owner project.")
        href = "../" * len(daily.relative_to(root).parts) + quote(path.relative_to(root).as_posix())
        links.append(f"[{len(links)+1}]({href})")

    rows = [f"## {task} — {status}", "", f"- Goal: {values['goal']}",
            f"- Progress: {values['progress']}"]
    if "run" in record:
        run = record["run"]
        if not isinstance(run, dict) or set(run) != {"id", "protocol", "scored", "total"}:
            raise ValueError("A run needs id, protocol, scored and total.")
        scored, total = run["scored"], run["total"]
        if type(scored) is not int or type(total) is not int or not 0 <= scored <= total or not total:
            raise ValueError("Run coverage must satisfy 0 <= scored <= total and total > 0.")
        if status == "verified" and scored != total:
            raise ValueError("Incomplete coverage. Keep this run partial or blocked.")
        rows.append(f"- Run: {line(run['id'], 'run.id')} · {line(run['protocol'], 'protocol')}"
                    f" · {scored}/{total} scored")
    rows += ["- Evidence: " + (" ".join(links) or "none yet"),
             f"- Verification: {values['verification']}", f"- Limits: {values['limits']}",
             f"- Next: {values['next']}"]
    draft = "\n".join(rows)
    if len(draft.encode()) > MAX_ENTRY_BYTES:
        raise ValueError("Keep the handoff under 12 KiB. Link to details in the project.")
    return draft


def last_entry(path):
    """Return just the final complete Memex entry, never backfill from older tasks."""
    if not path:
        return "No dated owner log available."
    with path.open("rb") as log:
        size = log.seek(0, 2)
        log.seek(max(0, size - MAX_ENTRY_BYTES - 8))
        lines = log.read().decode("utf-8", errors="replace").rstrip().splitlines()
    start = next((i for i in reversed(range(len(lines))) if lines[i].startswith("## ")), None)
    if start is not None:
        block = lines[start:]
        fields = ["Goal", "Progress", "Evidence", "Verification", "Limits", "Next"]
        if len(block) == 9:
            fields.insert(2, "Run")
        if (re.fullmatch(r"## [\w.-]+ — (planned|blocked|partial|verified)", block[0])
                and len(block) == len(fields) + 2 and block[1] == ""
                and all(row.startswith(f"- {name}: ") for row, name in zip(block[2:], fields))):
            return "\n".join(block)
    return "Latest log uses another format. Consult the latest daily path above."
