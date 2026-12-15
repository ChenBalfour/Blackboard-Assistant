"""Freeze observable task groups from the prompts, without reading model outputs."""
import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
# Additional non-exclusive tags coded from the task text. Revisions are explicit
# reversals or substitutions of file obligations. Scope means section/track rules.
TAGS = {
    "scope": "h07 h08 h13 h15 h20 h24 t03 t04 t09 t11 t12",
    "replacement": "h12 t06 t11 t19",
    "conflict": "h15 t13",
    "separate_file": "h21 t10 t14 t20",
}


def mapping():
    rows = []
    for prefix, n, root in (("h", 24, EXP / "tasks/heldout"),
                            ("t", 20, EXP / "followup/transfer/inputs")):
        for i in range(1, n+1):
            task = f"{prefix}{i:02d}"
            folder = root / task
            meta = json.loads((folder / "meta.json").read_text("utf-8"))
            notice = (folder / "notice.md").is_file()
            if meta["task_id"] != task or notice != ("notice.md" in meta["sources"]):
                raise ValueError(f"Check task metadata for {task}")
            rows.append(dict(task=task, tier=meta.get("tier", ""),
                             difficulty=meta.get("difficulty", ""), notice=int(notice),
                             **{k: int(task in v.split()) for k,v in TAGS.items()}))
    for group, tasks in TAGS.items():
        if set(tasks.split()) - {row["task"] for row in rows}:
            raise ValueError(group)
    return rows


if __name__ == "__main__":
    data = mapping()
    with (HERE / "groups.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(data[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(data)
    print("Mapped", len(data), "tasks from inputs only.")
