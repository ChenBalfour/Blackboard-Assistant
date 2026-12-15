"""Content-address exp-001 before running any follow-up, without writing to the runs."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import zipfile

ROOT = Path(__file__).resolve().parents[2]
EXP = ROOT / "experiments"
RUNS = EXP / "runs"
FROZEN = EXP / "audit" / "exp-001.sha256"
PRIVATE = ROOT / "private" / "exp-001"


def sources():
    for name in ("harness", "rubric", "skills", "tasks", "results/exp-001"):
        for p in sorted((EXP / name).rglob("*")):
            if p.is_file() and p.suffix in {".py", ".md", ".json", ".zip", ".txt", ".pdf", ".csv", ".yaml"}:
                yield p
    for seed in (0, 1):
        for condition in ("bare", "skill-v1", "skill-v2"):
            d = RUNS / f"exp-001-s{seed}-{condition}"
            yield d / "judge" / "judge.json"
            for number in range(1, 25):
                yield d / f"h{number:02d}.json"


def manifest():
    return "".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(ROOT).as_posix()}\n" for p in sources())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--init", action="store_true")
    args = parser.parse_args()
    if args.init:
        PRIVATE.mkdir(exist_ok=True, parents=True)
        with FROZEN.open("x", encoding="utf-8", newline="\n") as out:
            out.write(manifest())
        with zipfile.ZipFile(PRIVATE / "original.zip", "x", compression=zipfile.ZIP_DEFLATED) as z:
            for p in sources():
                z.write(p, p.relative_to(ROOT).as_posix())
            z.write(FROZEN, FROZEN.name)
        with zipfile.ZipFile(PRIVATE / "original.zip") as z:
            if z.testzip():
                raise ValueError("Backup integrity check failed")
    expected = FROZEN.read_text("utf-8")
    if manifest() != expected:
        raise ValueError("exp-001 inputs or evidence changed")
    print("exp-001 verified", len(expected.splitlines()), "files including 144 run logs and six judge records")


if __name__ == "__main__":
    main()
