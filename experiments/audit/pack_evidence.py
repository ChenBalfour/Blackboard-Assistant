"""Package only the aggregate evidence and verify a clean, offline extraction."""
import csv
import hashlib
from io import StringIO
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

HERE = Path(__file__).resolve().parent
TARGET = HERE.parents[1]/"private/exports/Blackboard-Assistant-evidence.zip"
TABLES = ("trials summary paired failures first-request judge-remaining judge-transfer "
          "failure-types strata matched pair-rows").split()
TABLES += [f"{batch}-{table}" for batch in ("dev","replay","transfer","extension")
           for table in ("trials","summary","paired")]
FILES = ["metrics.py","check_tables.py","compare_pairs.py","plot_strata.py","strata.svg",
         "groups.csv","compare_notes.md","subgroups.md"] + [f"tables/{name}.csv" for name in TABLES]
README = """# Blackboard Assistant | Offline evidence

Extract the entire archive. Run these commands from the extracted folder using Python 3.9+.
The scripts use only the standard library. No API, network, credentials or model logs are needed.

~~~sh
python -B check_tables.py
python -B compare_pairs.py
~~~

[Version history and matched analysis](compare_notes.md) · [Task groups and limitations](subgroups.md)

The first command verifies 480 unique runs, summary tables, paired bootstrap intervals,
first-input costs and two masked model-rating batches. The second checks 176 comparison
rows and their summaries. An attempt may appear in multiple comparisons.
Use the [original table](tables/summary.csv), [new paired study](tables/transfer-summary.csv)
and [exploratory prompt study](tables/extension-summary.csv) separately.

These scripts reproduce statistics from sanitized per-attempt indicators. They cannot
rescore free text, recover historical model versions or substitute for independent human
ratings. The original study used 24 synthetic tasks. The paired follow-up used 20 new ones.
Rows with no final answer are failures. Costs are historical usage, not new API requests.

The group map was built from input metadata and manually tagged features in the source
repository. The exported table contains ID and group information only. File digests are
listed in SHA256SUMS. Use python -B plot_strata.py to regenerate the SVG.
"""


def contents():
    items = {"README.md": README.encode()}
    for filename in FILES:
        text = (HERE/filename).read_text("utf-8")
        if re.search(r"(?i)(?:\b[a-z]:[\\/]|/users/|/home/|sk-[a-z0-9]{14,}|gh[pousr]_|github_pat_)", text):
            raise ValueError(f"Review {filename} for private text")
        if filename.endswith(".csv"):
            for row in csv.reader(StringIO(text)):
                if any(not re.fullmatch(r"[-a-zA-Z0-9_. ]*", value) for value in row):
                    raise ValueError(f"Review fields in {filename}")
        items[filename] = text.encode()
    items["SHA256SUMS"] = "".join(f"{hashlib.sha256(v).hexdigest()}  {k}\n"
                                   for k,v in sorted(items.items())).encode()
    return items


def main():
    data = contents()
    with TemporaryDirectory() as temp:
        folder = Path(temp)
        archive = folder/"evidence.zip"
        with ZipFile(archive, "w") as bundle:
            for name, payload in sorted(data.items()):
                bundle.writestr(ZipInfo(name), payload, compress_type=ZIP_DEFLATED)
        clean = folder/"clean"
        with ZipFile(archive) as bundle:
            if bundle.testzip() or set(bundle.namelist()) != set(data):
                raise ValueError("Archive verification failed")
            bundle.extractall(clean)
        for name, payload in data.items():
            if (clean/name).read_bytes() != payload:
                raise ValueError(name)
        for command in ("check_tables.py", "compare_pairs.py"):
            subprocess.run([sys.executable, "-B", "-S", "-E", command], cwd=clean, check=True)
        TARGET.parent.mkdir(parents=True, exist_ok=True)
        TARGET.write_bytes(archive.read_bytes())
    print(len(data), "files, SHA-256", hashlib.sha256(TARGET.read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
