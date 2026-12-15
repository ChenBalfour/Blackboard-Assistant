"""Run a synthetic baseline, an update and a fixed package without contacting a service."""
import json
from pathlib import Path
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"skills/blackboard-assistant/scripts"))
from review_project import review


def run():
    with tempfile.TemporaryDirectory() as space:
        folder = Path(space)
        history = folder/".delivery/history"
        manifest = folder/"rules.json"
        target = folder/"submission.zip"
        fixed = folder/"corrected.zip"
        brief = "Submit analysis.ipynb with a saved output for the cell tagged metrics."
        notice = "Section B must also include predictions.csv at the root of the ZIP."
        (folder/"brief.txt").write_text(brief, encoding="utf8")
        (folder/"notice.txt").write_text(notice, encoding="utf8")
        (folder/"predictions.csv").write_text("id,value\n1,0.7\n", encoding="utf8")
        notebook = dict(nbformat=4,nbformat_minor=5,metadata={},cells=[dict(
            id="scores",cell_type="code",metadata={"tags":["metrics"]},
            source="print(0.7)",execution_count=1,
            outputs=[dict(output_type="stream",name="stdout",text=["0.7\n"])])])
        for file in (target,fixed):
            with zipfile.ZipFile(file,"w") as z:
                z.writestr("analysis.ipynb",json.dumps(notebook))
                if file==fixed:
                    z.write(folder/"predictions.csv","predictions.csv")
        data=dict(schema=1,course="Synthetic NLP",assignment="A3",sources={"brief":"brief.txt"},
                  rules=[dict(id="metrics",strength="required",revision=1,deliverable="submission",
                              check=dict(type="notebook_cell",path="analysis.ipynb",
                                         tag="metrics",require_output=True),
                              evidence=dict(source_id="brief",quote=brief))])
        def check(label,scope,artifact,expected):
            manifest.write_text(json.dumps(data),encoding="utf8")
            out=review(manifest,artifact,scope,folder,history,record=True)
            actual=out["summary"]["verdict"]
            print(label, "->", actual, "/", out["history_status"])
            for item in out["rules"]:
                print(" ",item["rule_id"],item["change"],item["status"],item.get("action",""))
            if actual!=expected:
                raise RuntimeError("Unexpected outcome")
            return out
        b={"section":"B"}
        check("Original brief",b,target,"pass")
        data["sources"]["notice"]="notice.txt"
        data["rules"].append(dict(id="csv",strength="required",revision=1,deliverable="submission",
                                  applies_if=b,check=dict(type="zip_entry",path="predictions.csv"),
                                  evidence=dict(source_id="notice",quote=notice)))
        changed=check("New notice, B",b,target,"fail")
        assert changed["rules"][1]["in_workdir"]
        check("New notice, A",{"section":"A"},target,"pass")
        check("Section missing",{},target,"unknown")
        fixed_out=check("Repacked, B",b,fixed,"pass")
        assert changed["recorded_snapshot"]==fixed_out["recorded_snapshot"]


if __name__=="__main__":
    run()
