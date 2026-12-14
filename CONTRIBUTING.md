# Working together · 小组协作

Start from `main`, make a branch for one focused change, then open a pull request for review. For example, to work on the submission checker, use the following commands.

```sh
git switch main
git pull --ff-only
git switch -c feature/check-delivery
python -m unittest discover -s tests -v
```

After editing, stage the intended files, review the diff, commit, then run `git push -u origin HEAD`. In the pull request, include one repeatable example and explain the expected result.

| Area | Where to work | Good first contribution |
| --- | --- | --- |
| Source tracking | `skills/delivermate/scripts/` | Preserve a teacher snapshot even after the working copy changes |
| Requirement interpretation | `skills/delivermate/` | Distinguish a conditional amendment from a replacement for everyone |
| Verification and evaluation | `tests/` and new checker scripts | Detect a file present locally but missing from the final ZIP |

## 协作约定

- 改开发版时编辑 `skills/delivermate/`。原始 `pilot/` 留作对照。首个提交由项目维护者导入组员提供的原型，Git 提交人不代表原始代码的全部作者。署名方式由组员确认。
- 尽量使用虚构或脱敏样例。提交前检查暂存区，排除个人作业、成绩、会话凭据、原始课程下载、数据库和本机路径。
- 在 PR 中写明新增行为、复现命令以及仍存在的限制。对于模型行为，记录模型版本、实际输入范围与预算。
- 开发样例和正式留出任务分开。对照实验使用独立工作区，避免暴露其他版本或参考答案。脚本单测、演示结果与 Agent 评测分开报告。
- 公开前由全组确认作者署名、可发布素材、许可与评测数据范围。
