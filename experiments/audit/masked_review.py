"""Recompute the agreement and Cohen's kappa of the AI-assisted condition-masked review.

The input is the published aggregate table experiments/audit/masked-counts.csv
(batch, vote, program, model, n). It contains counts only: no response text,
no condition mapping and no personal data. Runs offline:

    python -B experiments/audit/masked_review.py

The reviewer was an AI assistant, not a human rater. The 34 reviewed answers
are a deliberately enriched packet (19 program/judge disagreements, 6
agreeing cases, and 3 answers each from tiers 2, 3 and 4), so the figures
describe this packet only and must not be extrapolated to the full set.
Abstentions (vote=unsure) stay outside the binary agreement and kappa and are
counted separately. For the 25 early answers the "model" column is the
original condition-masked model review; for the 9 later answers it is the
later review recorded in tables/judge-remaining.csv and matched on task,
condition and repeat.
"""

import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent
COUNTS = HERE / "masked-counts.csv"


def read_counts(path=COUNTS):
    with path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    totals = {}
    for row in rows:
        key = (row["batch"], row["vote"], int(row["program"]), int(row["model"]))
        totals[key] = totals.get(key, 0) + int(row["n"])
    return totals


def confusion(totals, batch=None, other="program"):
    """Return (agree, a, b, c, d, n) over non-abstentions."""
    a = b = c = d = 0
    for (row_batch, vote, program, model), n in totals.items():
        if batch is not None and row_batch != batch:
            continue
        if vote == "unsure":
            continue
        label = program if other == "program" else model
        review = 1 if vote == "accept" else 0
        if label and review:
            a += n
        elif label and not review:
            b += n
        elif not label and review:
            c += n
        else:
            d += n
    n = a + b + c + d
    return a + d, a, b, c, d, n


def kappa(totals, batch=None, other="program"):
    agree, a, b, c, d, n = confusion(totals, batch, other)
    if not n:
        return None
    po = agree / n
    pe = ((a + b) * (a + c) + (c + d) * (b + d)) / (n * n)
    if pe == 1:
        return None
    return (po - pe) / (1 - pe)


def main():
    totals = read_counts()
    votes = {"accept": 0, "reject": 0, "unsure": 0}
    for (_, vote, _, _), n in totals.items():
        votes[vote] += n

    program = confusion(totals, other="program")
    program_kappa = kappa(totals, other="program")
    early_model = confusion(totals, batch="early", other="model")
    early_kappa = kappa(totals, batch="early", other="model")
    later_model = confusion(totals, batch="later", other="model")
    later_kappa = kappa(totals, batch="later", other="model")
    later_program = confusion(totals, batch="later", other="program")

    print("AI-assisted condition-masked review - counts only")
    print(f"answers: {sum(votes.values())}  accept={votes['accept']}  "
          f"reject={votes['reject']}  unsure={votes['unsure']} (abstentions stay outside kappa)")
    print(f"review vs programmatic score: {program[0]}/{program[5]} agree, "
          f"kappa={program_kappa:.4f}")
    print(f"review vs early model review (25 early answers): {early_model[0]}/{early_model[5]} agree, "
          f"kappa={early_kappa:.4f}")
    print(f"review vs later model review (9 later answers): {later_model[0]}/{later_model[5]} agree, "
          f"kappa={later_kappa:.4f}")
    print(f"review vs programmatic score (later batch only): {later_program[0]}/{later_program[5]} agree")
    print("The 14 non-abstaining cases where the review accepted a program-rejected answer are the "
          "asymmetric disagreement; there is no program-accepted answer the review rejected.")

    expected = {
        "total": (34, 25, 8, 1),
        "program": (19, 33, 0.2759),
        "early": (17, 25, 0.0),
        "later": (5, 8, 0.0),
    }
    problems = []
    if (sum(votes.values()), votes["accept"], votes["reject"], votes["unsure"]) != expected["total"]:
        problems.append("vote totals do not match the published table")
    if (program[0], program[5], round(program_kappa, 4)) != expected["program"]:
        problems.append("programmatic agreement or kappa changed")
    if (early_model[0], early_model[5], round(early_kappa, 4)) != expected["early"]:
        problems.append("early-model agreement or kappa changed")
    if (later_model[0], later_model[5], round(later_kappa, 4)) != expected["later"]:
        problems.append("later-model agreement or kappa changed")
    if problems:
        for problem in problems:
            print("UNEXPECTED:", problem)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
