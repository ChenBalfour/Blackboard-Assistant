"""Render the six report figures from the portable, audited tables."""
from collections import Counter
from pathlib import Path
from check_tables import rows, trials
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from matplotlib.ticker import PercentFormatter
import numpy as np

OUT=Path(__file__).resolve().parents[2]/"docs/figures"
OUT.mkdir(exist_ok=True,parents=True)
navy="#24183A"
purple="#563585"
teal="#007561"
amber="#B4611F"
gray="#4C586D"
soft="#E5E7EF"
colors=[purple,teal,amber]
names=["Bare","V1","V2"]
groups=["bare","skill-v1","skill-v2"]
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":11,"text.color":navy,
                     "axes.labelcolor":gray,"xtick.color":gray,"ytick.color":gray})


def frame(label,title,caption,bottom=.19,top=.76):
    fig,ax=plt.subplots(figsize=(10,5.35))
    fig.subplots_adjust(left=.105,right=.96,bottom=bottom,top=top)
    fig.text(.055,.93,label,fontsize=10,color=teal,fontweight="bold")
    fig.text(.055,.835,title,fontsize=17.7,fontweight="bold")
    fig.text(.055,.04,caption,fontsize=10,color=gray)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(length=0,pad=7)
    ax.grid(axis="y",color=soft)
    ax.set_axisbelow(True)
    return fig,ax


def save(fig,name):
    fig.savefig(OUT/(name+".png"),dpi=185,facecolor="white")
    plt.close(fig)


def percent(ax):
    ax.set_ylim(0,1.08)
    ax.set_yticks(np.arange(0,1.01,.25))
    ax.yaxis.set_major_formatter(PercentFormatter(1,0))


def cluster(ax,labels,series,legend,labels_on=True,palette=colors):
    x=np.arange(len(labels))
    width=.75/len(series)
    for i,vals in enumerate(series):
        bars=ax.bar(x+width*(i-(len(series)-1)/2),vals,width*.88,color=palette[i],label=legend[i])
        if labels_on:
            ax.bar_label(bars,labels=[f"{v:.1%}" for v in vals],padding=3,fontsize=10)
    ax.set_xticks(x,labels)
    ax.legend(frameon=False,loc="lower center",bbox_to_anchor=(.5,1.008),ncol=len(series),fontsize=10)
    ax.set_xlim(-.55,len(x)-.45)


def main():
    orig=rows("summary")
    old=trials("")
    fig,ax=frame("01     BLACKBOARD ASSISTANT    /    WORKFLOW","From a changed brief to a verified submission",
                 "Illustrative scenario. The check establishes file presence at the requested path only.")
    ax.set(xlim=(0,1),ylim=(0,1))
    ax.axis("off")
    for i,(head,body,detail) in enumerate([
        ("01   Read","Original brief","All sections submit\nreport.pdf at the root."),
        ("02   Scope","New notice","Only section B adds\npredictions.csv."),
        ("03   Inspect","Final archive","The CSV is beside the\nZIP, but absent inside."),
        ("04   Act","Section B","Repack the existing\nCSV and recheck.")]):
        left=-.05+i*.272
        ax.add_patch(FancyBboxPatch((left,.32),.223,.56,boxstyle="round,pad=0.012,rounding_size=.02",
                  facecolor="#E1F3EF" if i==3 else "#F1EDF6",edgecolor="none",clip_on=False))
        ax.text(left+.01,.78,head,color=teal,fontsize=11,fontweight="bold")
        ax.text(left+.01,.62,body,fontsize=12.5,fontweight="bold")
        ax.text(left+.01,.44,detail,fontsize=10,linespacing=1.5)
        if i<3:
            ax.annotate("",(left+.26,.595),(left+.235,.595),arrowprops={"arrowstyle":"->","color":purple,"lw":1.5})
    ax.text(.48,.11,"Section A is exempt. If the section is unknown, keep the requirement unresolved.",
            ha="center",fontsize=12,color=purple)
    save(fig,"01-workflow")

    fig,ax=frame("02     ORIGINAL STUDY    /    24 TASKS","V1 had the highest observed full-review success",
                 "Bars show the mean across two repeats. White dots mark individual repeats. Each condition had 48 reviews.")
    percent(ax)
    rates=[float(r["success_rate"]) for r in orig]
    bars=ax.bar(names,rates,color=colors,width=.55)
    for i,c in enumerate(groups):
        per=[sum(r["success"] for r in old if r["condition"]==c and r["repeat"]==s)/24 for s in (0,1)]
        ax.scatter([i-.045,i+.045],per,s=48,c="white",edgecolor=navy,zorder=3)
        ax.text(i,max(per)+.062,f"{rates[i]:.1%}",ha="center",fontweight="bold",fontsize=14)
    save(fig,"02-success")

    fig,ax=frame("03     ORIGINAL STUDY    /    BY EXPECTED VERDICT","V1 gained most on submissions that already met the brief",
                "Full-review success requires a correct verdict and evidence for the individual findings. Counts include both repeats.",top=.69)
    percent(ax)
    cluster(ax,["Missing required files\n24 reviews per arm","Compliant submission\n16 reviews per arm","Insufficient evidence\n8 reviews per arm"],
            [[int(r[k+"_successes"])/int(r[k+"_count"]) for k in ("fail","pass","unknown")] for r in orig],names)
    save(fig,"03-verdict")

    fig,ax=frame("04     ORIGINAL STUDY    /    FIRST FAILURE","All 13 missing final answers exhausted the step budget",
                "Each failed review contributes its first scoring failure only. Several errors may coexist in one response.",top=.69)
    cases=["parse_error","wrong_verdict","wrong_status","missing_evidence","false_positive","trap_violation"]
    cluster(ax,["No final\nanswer","Wrong\nverdict","Wrong item\nstatus","Missing\nevidence","Extra\nfailure","Trap\nviolation"],
            [[sum(r["condition"]==c and r["failure"]==t for r in old) for t in cases] for c in groups],names,False)
    ax.set_ylabel("Reviews")
    ax.set_ylim(0,9)
    save(fig,"04-failures")

    fig,ax=frame("05     COST    /    ENTIRE REVIEW","The typed interface reduced the cost of a complete attempt",
                "Mean input plus output tokens across all attempts, including cutoffs. Compare conditions within the same study.",bottom=.22)
    data=orig+rows("transfer-summary")
    costs=[float(r["mean_tokens"])/1000 for r in data]
    ax.bar([0,1,2,3.6,4.6],costs,width=.68,color=colors+[amber,teal])
    ax.set_xticks([0,1,2,3.6,4.6],["Bare","V1","V2","V2","V3-A"])
    ax.set_ylim(0,42)
    ax.set_ylabel("Thousands of tokens")
    for x,v in zip([0,1,2,3.6,4.6],costs):
        ax.text(x,v+1.3,f"{v:.1f}k",ha="center",fontweight="bold",fontsize=12)
    ax.axvline(2.8,color=soft)
    ax.text(1,-7.5,"Original study",ha="center",color=purple)
    ax.text(4.1,-7.5,"Fresh tasks",ha="center",color=purple)
    save(fig,"05-cost")

    fig,ax=frame("06     PAIRED EFFECTS    /    PERCENTAGE POINTS","The clearest gain came from specifying the tool inputs",
                  "95% paired percentile intervals use 20,000 resamples of tasks. Prompt-only results are exploratory.",bottom=.22)
    fig.subplots_adjust(left=.37,right=.91)
    pairs=[rows("paired")[0],*rows("replay-paired"),rows("transfer-paired")[0],rows("extension-paired")[2]]
    labels=["V1 vs Bare · original","Cache vs schema · replay","Stop vs cache · replay","Schema vs V2 · fresh","V2 vs Bare · both typed"]
    ax.axvline(0,color=gray,ls="--",lw=1)
    ax.grid(False,axis="y")
    ax.grid(True,axis="x",color=soft)
    for i,row in enumerate(pairs):
        lo,mid,hi=map(float,(row["lower_pp"],row["delta_pp"],row["upper_pp"]))
        c=teal if i==3 else purple
        ax.plot([lo,hi],[i,i],lw=3,color=c,solid_capstyle="round")
        ax.scatter(mid,i,s=66,color=c,edgecolor="white",zorder=3)
        ax.text(hi+1.3,i,f"{mid:+.1f}",va="center",fontsize=10,fontweight="bold",color=c)
    ax.set_yticks(range(5),labels)
    ax.set(xlim=(-20,48),ylim=(4.6,-.55),xlabel="Change in full-review success (percentage points)")
    save(fig,"06-effects")


if __name__=="__main__":
    main()
