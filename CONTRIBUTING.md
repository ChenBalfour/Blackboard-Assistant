# Working together · 小组协作

Start from `main`, make a branch for one focused change, then open a pull
request for review. After editing, stage the intended files, review the diff,
commit, push the branch and open the pull request; include one repeatable
example and explain the expected result. Never force-push or delete another
member's branch.

```sh
git switch main
git pull --ff-only
git switch -c feature/<short-name>
python -B -m unittest discover -s tests -v
```

Environment: Python 3.9+ (reported runs used Python 3.11.5); only the optional
PDF checks need `pypdf 6.19.0` (`requirements.txt`).

Before opening a pull request, run the offline checks that apply to your
change:

```sh
python -B -m unittest discover -s tests -v
python -B experiments/tasks/verify_tasks.py       # frozen task keys vs the pinned checker
python -B experiments/audit/check_tables.py       # 480 trial rows and summaries
python -B experiments/audit/compare_pairs.py      # paired rows and failure types
python -B experiments/audit/masked_review.py      # AI-assisted review counts
python -B examples/zip_review/demo.py             # offline ZIP replay
python -B examples/notice_review/demo.py
python -B examples/project_review/demo.py
python -B docs/field-check/field_check.py         # real-scenario check of this repository
```

| Area | Where to work | Good first contribution |
| --- | --- | --- |
| Source tracking | `skills/blackboard-assistant/scripts/` | Preserve a teacher snapshot even after the working copy changes |
| Requirement interpretation | `skills/blackboard-assistant/` | Distinguish a conditional amendment from a replacement for everyone |
| Verification and evaluation | `tests/` and new checker scripts | Detect a file present locally but missing from the final ZIP |

## 协作约定

- 改开发版时编辑 `skills/blackboard-assistant/`；原始 `experiments/pilot/` 留作对照。首个提交由项目维护者导入组员提供的原型，Git 提交人不代表原始代码的全部作者；署名方式由组员确认。
- 仓库现在已经公开。**不要提交**：`private/` 下的原始回答、条件映射、人工评审包；`experiments/runs/` 原始日志；课程原始 PDF/LaTeX 文件；个人作业、成绩、数据库、会话凭据、`.env`、密钥与本机绝对路径。提交前检查暂存区与差异。
- **冻结数据不得修改**：`experiments/tasks/` 的题目与答案、`experiments/results/exp-001/` 的主表、`experiments/audit/tables/` 的审计表、`experiments/skills/skill-v2/` 的冻结 checker（SHA-256 `ee07beada66c714d5125429cf8dd23b5c8d1b6ab2aaee8969126f1400f6d62e0`）。产品 V3 的改动只进 `skills/blackboard-assistant/`；不要再跑历史正式实验或新增大规模付费调用。
- 在 PR 中写明新增行为、复现命令以及仍存在的限制。对于模型行为，记录请求的模型名、服务返回的模型名（如已记录）、实际输入范围与预算。
- 开发样例与正式留出任务分开；脚本单测、演示结果与 Agent 评测分开报告。AI 辅助复核必须写明 AI 身份与局限，不得写成真人盲评或人工金标准。
- 项目代码采用 [MIT 许可证](LICENSE)。仅提交你有权按 MIT 分享的原创代码。外部课程材料和第三方依赖保留各自的权利与条款。
