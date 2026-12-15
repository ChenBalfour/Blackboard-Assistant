"""Offline design preflight only. Never invokes an endpoint or writes a task."""
import hashlib
import json
import tempfile
import zipfile
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/"skills/blackboard-assistant/scripts"))
from extract_brief import extract
from review_project import review

# Each family is one unit for splits and inference. This is one template family,
# so generated cases are engineering fixtures and cannot become a holdout.
PAIRS = (("section", "A", "B"), ("batch", "NA", "EU"))
EVIDENCE = [
    ("empty", "# Limitations\n", "needs evidence"),
    ("off-topic", "# Limitations\nThe report contains four tables.", "needs evidence"),
    ("specific", "# Limitations\nOne endpoint limits transfer to other models.", "candidate support"),
    ("ambiguous", "# Limitations\nTransfer is uncertain.", "unclear"),
]


def preflight():
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        package = folder/"artifact.zip"
        with zipfile.ZipFile(package, "w") as z:
            z.writestr(zipfile.ZipInfo("report.pdf"), b"synthetic")
        brief = folder/"brief.txt"
        notice = folder/"notice.txt"
        brief.write_text("Required at the ZIP root: `report.pdf`.\n", encoding="utf8")
        for field, excluded, included in PAIRS:
            notice.write_text(f"{field.title()} {included} only: Required at the ZIP root: `data.csv`.\n",
                              encoding="utf8")
            doc = extract("Lab","A", [brief, notice],base=folder)
            path = folder/"rules.json"
            path.write_text(json.dumps(doc), encoding="utf8")
            common = package.read_bytes()+brief.read_bytes()+notice.read_bytes()
            answers = [review(path, package, {field: v})["summary"]["verdict"]
                       for v in (excluded,included)]
            if answers != ["pass","fail"]:
                raise ValueError("Scope did not isolate the intended change")
            print(field, hashlib.sha256(common).hexdigest()[:12], answers)
        for label, content, target in EVIDENCE:
            # All four have the same heading. A heading check cannot adjudicate substance.
            if content.splitlines()[0] != "# Limitations":
                raise ValueError("Unexpected fixture")
            print(label, "heading present | proposed annotation:", target)
    # Planning range uses observed transfer mean tokens, rounded at the attempt level.
    n = 10 * 2 * 4 * 2
    print(n, "candidate attempts", n*10481, "to", n*33074, "planning tokens, no spend")
    return n


if __name__=="__main__":
    preflight()
