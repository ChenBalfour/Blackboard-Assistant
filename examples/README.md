# Offline examples · 离线示例

[User guide](../docs/guide/README.md) · [中文使用指南](../docs/guide/README.zh-CN.md) · [Project home](../README.md)

Run from the repository root with Python 3.9+. All examples use synthetic inputs and the standard library. No Blackboard account, paid API or model is needed.

| Example | Question | Expected behavior |
| --- | --- | --- |
| [ZIP review](zip_review/README.md) | Is the required CSV actually in the ZIP? | Missing for B, exempt for A, uncertain without a section, then fixed |
| [Project review](project_review/demo.py) | Does a change in requirements affect my package? | Compare versions, locate the missing file and recheck a rebuilt archive |
| [Notice review](notice_review/demo.py) | Can the same checker handle section and client updates? | In both cases the results are pass, fail, pass, unknown and pass |

```sh
python -B examples/zip_review/demo.py
python -B examples/project_review/demo.py
python -B examples/notice_review/demo.py --verbose
```

The ZIP example refreshes the [recorded replay](zip_review/replay/transcript.txt). Add `--out private/replay` to the first command to write a separate copy instead. The other examples use temporary directories. A deliberately failing check is part of each demonstration.

## 用自己的文件复查

先看[作业原文](zip_review/brief.md)、[补充公告](zip_review/notice.md)和[对应的清单](zip_review/rules.json)。示例里只有 B 班要交 CSV。换成你自己的作业时，按[中文使用指南](../docs/guide/README.zh-CN.md)重新核对原文和班别，再检查实际提交包。不要把个人作业放进示例目录。
