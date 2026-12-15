# Offline ZIP review demo

A synthetic assignment scenario for the read-only delivery checker: the same
working folder and ZIP are checked for section B, for section A, with the
section unknown, and again after rebuilding the ZIP with the missing file at
the root.

## Run

From the repository root (Python 3.9+, standard library only):

```sh
python -B examples/zip_review/demo.py
```

The command creates a temporary working folder and ZIPs, runs
`skills/blackboard-assistant/scripts/check_delivery.py` on each scenario, and exits 0
only when every scenario matches its expected per-rule statuses, verdict and
exit code (1 missing required file, 0 pass, 3 needs a decision). An unexpected
result is printed as `UNEXPECTED RESULT` and makes the command fail.

The sample rules include source references for use with the [full reviewer](../../docs/guide/README.md).
Successful runs write five files. Use `--out PATH` to keep the included copies
untouched. The tests compare fresh results against the recorded files.

## What is real, what is simulated

- The synthetic brief and notice have prewritten rules in `rules.json`.
  Each rule cites an exact passage. This demo performs no live extraction.
- Every verdict comes from the repository checker's actual JSON output and exit
  code; the demo only formats it.
- The checker proves that the required paths exist. It does not read the PDF,
  does not execute the archive and does not grade content.
- No Agent session, network or API key is involved, and the sample is not part
  of any held-out evaluation set. `replay/` holds the normalised output of an
  actual run (machine paths become `<demo>`); only a successful validation
  updates the replay.

## Files

- `brief.md`, `notice.md`, `rules.json` — sources and the pre-organised rules
- `demo.py` — runner and verification
- `replay/` — `b_missing.json`, `a_exempt.json`, `unknown_scope.json`,
  `b_fixed.json`, `transcript.txt`
