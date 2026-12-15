# Offline tests · 离线测试

Run from the repository root. The suite uses temporary files and mock responses. It does not need Blackboard credentials or a model key. For the PDF checks, install `requirements.txt` in your Python environment.

```sh
python -B -m unittest discover -s tests -v
```

| Suite | What it exercises | Run one suite |
| --- | --- | --- |
| [product](product/) | Scope, revisions, teacher snapshots, file checks, PDFs and notebooks | `python -B -m unittest discover -s tests/product -v` |
| [integration](integration/) | Installation, CLI behavior, ZIP replays and end-to-end checks | `python -B -m unittest discover -s tests/integration -v` |
| [research](research/) | Scoring, the mock harness, audit tables and sensitivity calculations | `python -B -m unittest discover -s tests/research -v` |

Use the [contributor checklist](../CONTRIBUTING.md) for the separate study checks, example replays and field check. Test outcomes describe the scripts. Agent performance is measured in the [experiment archive](../experiments/README.md).
