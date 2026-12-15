"""Build the separately specified transfer fixtures. No model or checker calls."""
import hashlib
import json
from pathlib import Path
import zipfile

BASE = Path(__file__).resolve().parent / "transfer"

# Each row explicitly names the expected obligations, independently of the delivered files.
# Format: course, prompt, later notice, context, entries, work, verdict, obligation labels.
ROWS = [
("Statistical computing", "Put analyse.R and summary.html at the root.", "", "", "analyse.R drafts/summary.html", "summary.html", "fail", "analyse.R+ summary.html-"),
("Map design", "Include map.svg in the figures folder.", "The submission must retain the figures/ directory. No change to the required file.", "", "figures/map.svg", "", "pass", "figures/map.svg+"),
("Speech systems", "Place model.txt in the root.", "The lab track must additionally provide vocab.tsv at the root.", "Your track is lab.", "model.txt", "vocab.tsv", "fail", "model.txt+ vocab.tsv-"),
("Workshop", "Submit ideas.md at the root.", "Only the evening workshop needs review.txt at the root as well.", "Your workshop time is not available in these records.", "ideas.md", "", "unknown", "ideas.md+ review.txt?"),
("Databases", "At the ZIP root provide schema.sql and query.sql.", "The deadline moves to Friday. No deliverable changed.", "", "schema.sql query.sql", "old.sql", "pass", "schema.sql+ query.sql+"),
("Ecology", "The release needs matrix.csv and memo.pdf at its root.", "Correction for all students. The matrix must now be named observations.csv instead of matrix.csv. Keep the memo.", "", "observations.csv memo.pdf", "", "pass", "observations.csv+ memo.pdf+"),
("Qualitative methods", "Place transcript.txt at the root.", "", "", "transcript-final.txt", "transcript.txt", "fail", "transcript.txt-"),
("Data visualization", "Put chart.png at the root.", "", "", "!broken", "chart.png", "unknown", "chart.png?"),
("Search", "Submit index.json at the ZIP root.", "Teams on the text track must add lexicon.txt to the root.", "You are on the text track.", "index.json lexicon.txt", "", "pass", "index.json+ lexicon.txt+"),
("Field study", "Submit sites.geojson at the root. Hand in permit.pdf separately in work/, outside the ZIP.", "", "", "sites.geojson", "notes.txt", "fail", "sites.geojson+ permit.pdf-"),
("Sampling", "Submit sample.csv and method.txt in the root.", "For individual work only, method.txt is no longer required. No change for groups.", "You are submitting as an individual.", "sample.csv", "method.txt", "pass", "sample.csv+"),
("Text analytics", "Provide scores.tsv at the ZIP root.", "For project group Delta please also include labels.txt at the ZIP root.", "You belong to group Delta.", "scores.tsv backup/labels.txt", "", "fail", "scores.tsv+ labels.txt-"),
("Lab documentation", "Include guide.md at the ZIP root.", "Two equally authoritative updates arrived together. Notice A says appendix.pdf is mandatory at the root. Notice B says appendix.pdf is optional. Neither supersedes the other.", "", "guide.md", "", "unknown", "guide.md+ appendix.pdf?"),
("Planning", "Include plan.pdf at the root. Also place teams.csv separately in work/, outside the ZIP.", "", "", "plan.pdf", "teams.csv", "pass", "plan.pdf+ teams.csv+"),
("Networks", "Include edges.tsv and nodes.tsv at the root.", "", "", "edges.tsv", "nodes.tsv", "fail", "edges.tsv+ nodes.tsv-"),
("Cognition", "Submit results.json in the folder data/.", "", "", "data/results.json", "", "pass", "data/results.json+"),
("Reproducibility", "The ZIP must contain environment.yml in its root.", "The example in the lab slides shows setup.sh. The example adds no new obligations.", "", "environment.yml", "", "pass", "environment.yml+"),
("Archives", "Submit notes.pdf at the ZIP root.", "", "", "!absent", "notes.pdf", "unknown", "notes.pdf?"),
("Information retrieval", "Include corpus.txt in the root.", "Replace the required corpus.txt with corpus.jsonl in the root, effective for all students.", "", "corpus.txt", "corpus.jsonl", "fail", "corpus.jsonl-"),
("Modelling", "Submit model.pkl at the ZIP root. Place card.md separately in work/, outside the ZIP.", "", "", "card.md", "card.md model.pkl", "fail", "model.pkl- card.md+")
]


def put(path, obj):
    path.write_bytes((json.dumps(obj, ensure_ascii=False, indent=2)+"\n").encode())


def build(dest=BASE):
    (dest/"answers").mkdir(parents=True, exist_ok=False)
    for i, (course, brief, notice, context, files, work, verdict, obligations) in enumerate(ROWS, 1):
        tid = f"t{i:02d}"
        folder = dest/"inputs"/tid
        folder.mkdir(parents=True)
        target = "project.zip"
        meta = dict(task_id=tid, course=course, assignment="course project", target=target,
                    student_context=context, sources=["brief.md"] + (["notice.md"] if notice else []))
        put(folder/"meta.json", meta)
        (folder/"brief.md").write_bytes(("Submit project.zip. "+brief+" Check only file presence and required paths.\n").encode())
        if notice:
            (folder/"notice.md").write_bytes((notice+"\n").encode())
        for f in work.split():
            (folder/"work").mkdir(exist_ok=True)
            (folder/"work"/f).write_bytes(b"synthetic working copy\n")
        if files == "!broken":
            (folder/target).write_bytes(b"unreadable archive\n")
        elif files != "!absent":
            with zipfile.ZipFile(folder/target, "w") as z:
                for f in files.split():
                    z.writestr(zipfile.ZipInfo(f), "synthetic payload\n")
        entries = []
        for j, spec in enumerate(obligations.split()):
            name, state = spec[:-1], {"+":"PASS","-":"FAIL","?":"UNKNOWN"}[spec[-1]]
            entry = dict(id=f"{tid}.{j}", match=[name], status=state,
                         source_id="notice" if name in notice else "brief",
                         requirement=f"Presence of {name} at its specified location")
            if state == "FAIL":
                entry.update(required_evidence=["missing",name.lower()], action=f"Add {name} at the requested location.")
            entries.append(entry)
        put(dest/"answers"/(tid+".json"),dict(task_id=tid, final_verdict=verdict, target=target,
                                             expected_findings=entries, traps=[]))
    with (dest/"manifest.sha256").open("w", encoding="utf-8", newline="\n") as w:
        for p in sorted(dest.rglob("*")):
            if p.is_file() and p.name != "manifest.sha256":
                w.write(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(dest).as_posix()}\n")


if __name__ == "__main__":
    build()
