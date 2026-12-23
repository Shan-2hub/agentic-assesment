"""File triage agent with path allowlist and dry-run safety."""
import argparse
import csv
import json
import pathlib
import shutil
from runtime import Agent

ROOT = pathlib.Path("inbox").resolve()
ALLOWED_CATEGORIES = {"invoice", "contract", "other"}
DRY_RUN = True


def safe_path(name: str) -> pathlib.Path:
    p = (ROOT / name).resolve()
    if ROOT not in p.parents:
        raise ValueError("denied: path outside inbox")
    return p


def read_all_files() -> str:
    """Read every inbox file so the agent can classify from actual content."""
    files = []
    for p in sorted(ROOT.iterdir()):
        if p.is_file():
            files.append({
                "name": p.name,
                "content": p.read_text(errors="ignore")[:1500]
            })
    return json.dumps(files, ensure_ascii=False)


def apply_triage(rows: str | list[dict[str, str]]) -> str:
    """Validate agent classifications, move files safely, and write manifest."""
    if isinstance(rows, str):
        try:
            items = json.loads(rows)
        except json.JSONDecodeError:
            return "error: rows must be a JSON array"
    else:
        items = rows

    if not isinstance(items, list) or not items:
        return "error: expected a non-empty JSON array"

    validated = []
    seen = set()

    for item in items:
        if not isinstance(item, dict):
            return "error: each row must be an object"

        name = str(item.get("name", "")).strip()
        category = str(item.get("category", "")).strip().lower()

        if not name or category not in ALLOWED_CATEGORIES:
            return f"error: invalid filename or category for {name!r}"

        if name in seen:
            return f"error: duplicate filename {name}"

        seen.add(name)
        source = safe_path(name)

        if not source.is_file():
            return f"error: file not found: {name}"

        validated.append((name, category))

    actual_files = {p.name for p in ROOT.iterdir() if p.is_file()}
    if seen != actual_files:
        missing = sorted(actual_files - seen)
        extra = sorted(seen - actual_files)
        return f"error: classification must cover every inbox file; missing={missing}, extra={extra}"

    results = []

    for name, category in validated:
        source = safe_path(name)
        dest_dir = ROOT / category
        target = (dest_dir / name).resolve()

        if ROOT not in target.parents:
            return f"denied: destination outside inbox for {name}"

        if DRY_RUN:
            results.append(f"[dry-run] would move {name} -> {category}/")
        else:
            dest_dir.mkdir(exist_ok=True)
            shutil.move(str(source), str(target))
            results.append(f"moved {name} -> {category}/")

    with open("manifest.csv", "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["file", "category"])
        writer.writerows(validated)

    results.append(f"manifest.csv written ({len(validated)} rows)")
    return "\n".join(results)


TOOLS = {
    "read_all_files": {
        "fn": read_all_files,
        "args": [],
        "desc": "Read the names and contents of every file in the inbox."
    },
    "apply_triage": {
        "fn": apply_triage,
        "args": ["rows"],
        "desc": "Apply classifications. rows must be a JSON array of objects with name and category."
    }
}


def main():
    global DRY_RUN

    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()

    DRY_RUN = not args.live

    prompt = (
        "You are a document triage agent. First call read_all_files exactly once. "
        "Read the actual content of every file. Classify each file as exactly one "
        "of: invoice, contract, other. Then call apply_triage exactly once, passing "
        "rows as a JSON array like "
        '[{"name":"example.txt","category":"invoice"}]. '
        "Include every inbox filename exactly once. Do not invent filenames. "
        "Do not call tools repeatedly. Report the tool observation."
    )

    agent = Agent(TOOLS, prompt, max_steps=8)
    mode = "dry-run" if DRY_RUN else "live"
    result = agent.run(f"Classify every inbox file and write manifest.csv. Mode: {mode}.")

    pathlib.Path("traces").mkdir(exist_ok=True)
    pathlib.Path("traces/file_triage.json").write_text(
        json.dumps(result, indent=2), encoding="utf-8"
    )

    print(json.dumps(
        {k: v for k, v in result.items() if k != "trace"},
        indent=2
    ))


if __name__ == "__main__":
    main()
