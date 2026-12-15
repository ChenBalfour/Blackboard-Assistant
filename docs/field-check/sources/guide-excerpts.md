# Course guide excerpts used by the field check

Sanitized excerpt. Source: NLP-Final-Project-Guide-2026.pdf (57 pages, version of November 10, 2026), text extracted with pypdf 6.19.0. The original PDF and its LaTeX source are course materials and are not redistributed here. Page numbers follow the printed guide; only the requirement sentences used by manifest.json are copied.

## Page 4 - Deliverables - final report (45)

Final report (45). At most six pages of main text in the course report template : motivation, re-

## Page 5 - Research playbook - reproducibility checklist

• Public GitHub repository with a README that states the question and the headline number.
• Environment file and exact model versions (checkpoint hashes or API model IDs and dates).
• Evaluation inputs, or a script that downloads them, plus the frozen held-out split.
• The commands that reproduce the main table, and the replay script for any trace-based
metric.

## Page 16 - Track A - brief A9

Compare. the bare agent · skill v1 · skill v2 after eval-driven revision, on 20 –40 held-out task
prompts; same model, same budget. Bonus condition: the skill in a second agent (Codex or Cursor).

Deliver. the skill repository (SKILL.md, scripts, examples), the eval suite, the three-condition table,
and a short ”when not to use it” section.
