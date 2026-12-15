"""Draw counts from strata.csv as an offline report figure using only Python."""
import csv
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent


def render():
    with (HERE / "tables/strata.csv").open(encoding="utf-8", newline="") as f:
        data = {(r["study"],r["axis"],r["value"],r["condition"]): r for r in csv.DictReader(f)}
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="980" height="580" viewBox="0 0 980 580" role="img" aria-labelledby="head desc">',
           '<title id="head">Full passes by task group</title>',
           '<desc id="desc">Original prompt comparison and fresh tool comparison use separate tasks. Gains do not rise steadily with difficulty.</desc>',
           '<rect width="980" height="580" rx="16" fill="#f9f9fc"/>']
    ink, dim, purple, green = "#241c37", "#535268", "#512b7b", "#006d60"
    def text(x,y,label,size=17,color=ink,weight=400):
        out.append(f'<text x="{x}" y="{y}" fill="{color}" font-family="Arial, sans-serif" font-size="{size}" font-weight="{weight}">{escape(str(label))}</text>')
    def cell(x,y,w,record,color):
        k,n = int(record["success"]),int(record["attempts"])
        for width,fill in [(w,"#e3e3ec"),(w*k/n,color)]:
            out.append(f'<rect x="{x}" y="{y-14}" width="{width:.2f}" height="16" rx="4" fill="{fill}"/>')
        text(x+w+10,y,f"{k}/{n}",17,color,700)
    text(32,45,"Which tasks benefited?",30,ink,700)
    text(32,76,"Full passes / attempts. Each task was run twice per condition.",17,dim)
    text(32,124,"Original 24 tasks   /   Prompt comparison",21,purple,700)
    arms = [("bare","Bare",dim),("skill-v1","V1",green),("skill-v2","V2",purple)]
    for index,(arm,label,color) in enumerate(arms):
        x = 225 + index*246
        text(x,162,label,16,color,700)
        for j,(difficulty,n) in enumerate([("easy",4),("medium",13),("hard",7)]):
            y = 201+j*43
            if not index:
                text(32,y,f"{difficulty.title()}  ({n} tasks)")
            item = data["original","difficulty",difficulty,arm]
            assert int(item["tasks"]) == n
            cell(x,y,160,item,color)
    out.append('<path d="M32 317H948" stroke="#d3d0df" />')
    text(32,358,"New 20 tasks   /   Same V2 prompt, different checker descriptions",21,purple,700)
    for index,(arm,label,color) in enumerate([("skill-v2","Original interface",purple),("v3a","Typed interface",green)]):
        x = 225 + index*365
        text(x,395,label,16,color,700)
        for j,group in enumerate(["Brief only","Brief + notice"]):
            y=438+j*43
            item=data["transfer","notice",str(j),arm]
            if not index:
                text(32,y,group)
            cell(x,y,260,item,color)
    text(32,534,"Each track spans 0–100%. The two panels use different samples and answer different questions.",16,dim)
    text(32,559,"Exploratory analysis  /  Synthetic inputs  /  Unfinished runs count as failures.",15,dim)
    return "\n".join(out+["</svg>"])+"\n"


if __name__ == "__main__":
    (HERE/"strata.svg").write_bytes(render().encode())
