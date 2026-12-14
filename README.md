# DeliverMate

**Check what you are about to submit against what was actually requested.**

[中文说明](README.zh-CN.md) · [Working skill](skills/delivermate/SKILL.md) · [Design notes](docs/implementation.md) · [Contributing](CONTRIBUTING.md)

DeliverMate is a prototype agent skill for coursework and project handoffs. It grew out of a CUHK-Shenzhen NLP group project on Blackboard attachments. The team is investigating whether a reusable workflow helps an agent catch mistakes when requirements change.

## A file can exist and still be missing

Suppose a new notice asks Section B to include `predictions.csv` at the root of a ZIP. The file sits next to the ZIP, but the archive contains only `report.pdf`.

| Case | Expected verdict | Evidence |
| --- | --- | --- |
| Section B | **FAIL** | The required CSV is absent from the archive |
| Section A | **N/A** for the CSV | The additional requirement applies only to Section B |
| Unknown section | **UNKNOWN** | The notice alone cannot establish applicability |

Open [docs/workflow.html](docs/workflow.html) locally after cloning to try this scenario. The interactive walkthrough includes the original notebook example and two simulated delivery cases. It runs offline.

## What works today

| Component | Status |
| --- | --- |
| [Attachment helpers](skills/delivermate/scripts) | Python routines check common download formats, track the latest instructor hash and preserve local edits |
| [Agent workflow](skills/delivermate/SKILL.md) | Instructions for reading a brief, comparing updates and reporting evidence. The host agent supplies reasoning and authorized file or browser tools |
| [Pilot](pilot/README.md) | Original V1 and V2 skill snapshots and shared notebook inputs |
| [Delivery checker](skills/delivermate/scripts/check_delivery.py) | First-pass `file_exists` and `zip_entry` checks with rule scope and evidence, documented in [rules.md](skills/delivermate/references/rules.md) |
| [A9 evaluation suite](experiments/README.md) | Frozen skill v1/v2 conditions, 24 held-out + 4 dev tasks, offline harness and programmatic scorer |
| [Held-out experiment](experiments/results/exp-001/README.md) | Three conditions × 2 seeds on `deepseek-chat`: bare 0.375 · skill v1 **0.521** · skill v2 0.396 task success; v1 wins at −32% tokens |
| Immutable revision history | Planned. See the [design](docs/implementation.md) |

## Run the offline tests

With repository access and Python 3.9+ you can run the tests without a Blackboard login, API key or third-party Python packages.

```sh
git clone https://github.com/ChenBalfour/DeliverMate.git
cd DeliverMate
python -m unittest discover -s tests -v
```

Each test creates a disposable course directory. The tests exercise the attachment scripts. They do not measure agent success.

## Try the skill

Copy only [skills/delivermate](skills/delivermate) into the skill directory of your agent. For a Codex project, a typical destination is `.agents/skills/delivermate/`. Keep the original pilot copies out of that directory.

> Use $delivermate to compare the previous instructor notebook, its revision and my working copy in pilot/fixture. Identify the changed cell and any overlapping edits. Leave the files unchanged.

The instructor changed the denominator from 5 to 4. The student kept the old formula and added a separate note. A useful review flags the formula and preserves the note.

## Limits and project status

- A file hash alone cannot recover an old version or establish which requirement changed.
- Live Blackboard access depends on an authorized session. A review does not upload or submit work.
- A file-presence check cannot establish content quality. Flag missing evidence for human review.
- This is a private team workspace. The team has not selected a public license. See [contributing](CONTRIBUTING.md) before sharing material.
