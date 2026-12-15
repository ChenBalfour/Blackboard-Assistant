# 真实场景验收 · 用 Blackboard Assistant 检查本组 A9 项目（Issue #18）

初验于 2026-12-15，项目更名和目录调整后于 2026-12-16 在深圳时间复测。执行者：项目 AI 助手（A9 项目协作助手），依据课程公开指南与课程官网，使用本仓库的 V3 规则清单复核流程。**这不是人工验收，也不是教师评审**；不改变任何冻结题目、答案、评分口径或实验主表，不调用模型 API，也不制作海报或报告。

## 1. 检查对象与材料

- **被检查对象**：本仓库当前快照（`git ls-files` 列出的工作树文件）。检查脚本把快照装进一个**测试用 ZIP 载体**，用只读的 `review_project.py` 核对清单中列出的路径。**课程没有规定 A9 仓库必须交 ZIP**；ZIP 只是检查器的载体，不是要求。
- **课程材料**：
  - 《NLP Final Project Guide 2026》PDF，共 57 页（2026-11-10 版）。读取第 4、5、16 页（交付物、研究手册可复现清单、A9 简报），并用 pypdf 6.19.0 抽取文本。
  - 课程官网 Track A 的 A9 段落（`final-project.html#trackA`，2026-12-15 抓取）。
  - 本地 LaTeX 源码 ZIP（`NLP-Final-Project-Guide-2026-LaTeX.zip`）：其 `README.txt` 写明它是指南的 XeLaTeX 源码（guide 各节 `.tex`、`references.bib`、`neurips_2026.sty`），**不是最终报告模板**；最终报告模板是课程页面上单独的 Overleaf 链接。因此没有把它当作报告模板使用。
- **公开材料**：为可复核，仓库只保留**脱敏短引文** `docs/field-check/sources/guide-excerpts.md`（PDF 第 4/5/16 页的若干句子）与 `docs/field-check/sources/course-a9.md`（官网 A9 的 Compare/Measure/Deliver 句）。原始 PDF、LaTeX 源码和官网全文不上传。引文由 `review_project` 的 `evidence_bundle` 逐字符校验并记录行号与哈希。
- **模拟声明**：没有真实教师改版。下文"删除 SKILL.md"只是对**干净副本**的**模拟**，不代表教师或课程的变化。

## 2. 要求清单：明确、建议与无法自动核验

**明确规定（有原文，可引用）**

| 项目 | 原文依据 |
| --- | --- |
| A9 交付物：skill 仓库（SKILL.md、scripts、examples）、评测套件、三条件结果表、简短的 "when not to use it" 小节 | Guide 第 16 页 A9 "Deliver…" |
| A9 对照：裸 Agent · skill v1 · 经评估修订的 skill v2，在 20–40 条留出任务上；同模型、同预算 | Guide 第 16 页 A9 "Compare…" |
| A9 指标：盲评 rubric 的任务成功、每题 tokens 与墙钟、失败类型、加载成本；安装/星标/同学重复使用仅作次级信号 | Guide 第 16 页 A9 "Measure…"；官网 A9 |
| 公开 GitHub 仓库，README 说明研究问题与头条数字 | Guide 第 5 页可复现清单 |
| 环境文件与确切模型版本（checkpoint 哈希或 API 模型 ID 与日期） | Guide 第 5 页可复现清单 |
| 评测输入（或获取脚本）与冻结的留出划分 | Guide 第 5 页可复现清单 |
| 可复现主表的命令，以及任何基于轨迹指标的 replay 脚本 | Guide 第 5 页可复现清单 |
| 最终报告：正文至多 6 页，含贡献声明与生成式 AI 使用声明 | Guide 第 4 页 / 官网 Deliverables |

**建议或可选**（不是阻塞项）

- A9 加分条件：把 skill 装进第二个 Agent（Codex 或 Cursor）——本组未做，不加分也不宣称完成。
- 安装量、星标、同学重复使用——次级信号；没有采集数据。
- 可选的一页 proposal、备用回退实验、四分钟展示与海报（海报 12 月 17 日、展示 12 月 18 日、报告 12 月 25 日截止；本轮明确不做海报与报告）。

**无法由检查器自动核验（需要进一步阅读或尚未完成）**

- "when not to use it" 的文字是否存在、是否清楚（AI 辅助阅读 `SKILL.md` 的 "Do not use Blackboard Assistant when" 节确认存在）。
- README 是否确实写出研究问题与头条数字（AI 辅助阅读；有 18/48、25/48、19/48 与 24/40、32/40 等数字）。
- 模型版本声明、20–40 条留出题的计数、同预算与盲评方法是否属实——检查器只证明文件存在。
- 报告与海报的完成度和质量、人评与盲评是否真的无偏、replay 脚本能否从仓库内记录重放原始轨迹（原始日志不在公开仓库）。
- 加分条件与安装量等次级信号。

## 3. 清单与本次机器核验（13 条，全部 required）

清单 `docs/field-check/manifest.json` 由 AI 从上述原文整理：每条有稳定 ID、`revision`、`strength`、`deliverable`、原文 `quote`（含行号/哈希校验）和 `zip_entry` 路径。**只做路径存在性检查**；不读取 README 文字、不核对数字、不评价内容。

| 规则 ID | 检查路径（仓库内相对路径） | 原文来源 |
| --- | --- | --- |
| `skill-md` | `skills/blackboard-assistant/SKILL.md` | Guide p.16 A9 Deliver |
| `skill-scripts` | `skills/blackboard-assistant/scripts/review_project.py` | Guide p.16 |
| `skill-examples` | `examples/zip_review/demo.py` | Guide p.16 |
| `eval-suite` | `experiments/tasks/README.md` | 官网 A9 Deliver |
| `eval-harness` | `experiments/harness/run_experiment.py` | 官网 A9 Deliver |
| `eval-rubric` | `experiments/rubric/score.py` | 官网 A9 Deliver |
| `three-condition-table` | `experiments/results/exp-001/README.md` | Guide p.16 |
| `eval-held-out-split` | `experiments/tasks/answers/h01.json` | Guide p.5 |
| `eval-inputs` | `experiments/tasks/heldout/h01/submission.zip` | Guide p.5 |
| `repo-readme` | `README.md` | Guide p.5 |
| `env-file` | `requirements.txt` | Guide p.5 |
| `model-versions-record` | `experiments/audit/README.md` | Guide p.5 |
| `reproduce-commands` | `experiments/audit/README.md` | Guide p.5 |

## 4. 实际运行结果

命令（仓库根目录，离线、仅标准库）：

```sh
python -B docs/field-check/field_check.py
```

脚本（`docs/field-check/field_check.py`）把快照装进测试 ZIP，调用 `skills/blackboard-assistant/scripts/review_project.py` 的真实 CLI，写出实际 JSON 与 Markdown 报告，并做下列断言。实际输出（摘要）：

- **[1] 完整快照**：`verdict = pass`，13/13 条 required 规则 PASS；退出码 0。报告：`docs/field-check/reports/baseline.json`、`baseline.md`。
- **[2] 模拟删除**：在副本 ZIP 中移除 `skills/blackboard-assistant/SKILL.md` 与 `experiments/results/exp-001/README.md`（**模拟**，非教师改版）；`verdict = fail`，阻塞项恰为 `skill-md` 与 `three-condition-table`，两项 `missing_entry` 指向被删路径；退出码 1。报告：`reports/missing.json`、`missing.md`。
- **[3] 恢复后复查**：用完整快照重跑，`verdict = pass`，JSON 与第一次运行**逐字段一致**（含 `target_sha256`）。报告：`reports/restored.json`。
- **[4] 重复运行与历史**：同一快照重复运行结果稳定；在临时 history 目录 `--record` 第一次为 `recorded`，第二次为 `unchanged` 且快照哈希不变。报告：`reports/history-first.json`、`history-second.json`。
- **哈希稳定性**：运行前后监视的仓库文件（README、requirements、SKILL.md、三条件 README、manifest）SHA-256 全部一致；两次重建 ZIP 的哈希一致。脚本还把 ZIP 的哈希与报告中的 `target_sha256` 对齐。
- 完整哈希、行号、逐条状态见上述报告文件；脚本任何断言不成立都会打印 `UNEXPECTED RESULT` 并退出非零。

## 5. AI 辅助复核（脚本外）

- 读到 `SKILL.md` 有 "Do not use Blackboard Assistant when" 节；读到 README 的研究问题、三条件结果与 V3-A 补充实验数字；读到 `experiments/audit/README.md` 的模型名与命令；`requirements.txt` 列出可选 PDF 依赖（Python 3.11.5、pypdf 6.19.0）。
- LaTeX ZIP 的 `README.txt` 与文件清单确认它是指南源码；`README.txt` 指向的编译 PDF 与官网一致，报告中**不使用**它作为报告模板。
- 评测套件的离线计数核对（不是机器规则）：24 条留出 + 4 条开发任务；`experiments/audit/check_tables.py` 验证 480 条独立运行、`compare_pairs.py` 验证 176 条配对与 67 条失败类型；`experiments/tasks/verify_tasks.py` 验证 28 份答案。这些命令在整合仓库与干净克隆中另行运行（见交接记录）。
- 课程官网 A9 的 Compare/Measure/Deliver 句已保存为快照；AI 助手逐项对照 20–40 条、同模型同预算、三类指标与交付物。

## 6. 误报、漏报与仍无法判断

- **自动误报**：无（完整快照 13/13 通过，未对合规文件报缺）。
- **自动漏报风险**：清单只检查路径存在；文件存在但内容被替换（例如 README 无头条数字、SKILL.md 删掉使用边界）不会被发现——需要人工或后续内容检查；`20–40` 条任务、同预算、盲评、replay 轨迹、安装量等没有进入清单，因为它们无法由现有只读检查器自动验证。
- **脚本外步骤**：从 PDF/官网抽取并逐字核对引文，生成脱敏快照；判断 LaTeX ZIP 用途；在副本中模拟删除并重建 ZIP；阅读报告与关键文档；核对计数与命令（AI 辅助阅读与脚本交叉核对）。
- **仍无法判断**：报告/海报是否达到课程评分要求（不在文件检查范围）；是否真正盲评与独立标注（记录称条件掩码，但无人工复核）；模型版本声明的真实性（以仓库记录为准）；安装/星标等外部信号。
- **边界**：检查器不执行 ZIP 内容、不打开 PDF/Notebook 内容（本清单没有内容规则）、不判断内容质量；不存在真实教师改版，删除 SKILL.md 仅为模拟。

## 7. 重跑与清理

```sh
python -B docs/field-check/field_check.py
```

脚本每次用临时目录重建副本与 ZIP，只写 `docs/field-check/reports/` 下的报告；不改仓库文件。`reports/` 中的 JSON/Markdown 是实际运行输出（机器路径不会写入；只出现 `project.zip` 等相对名称）。本报告与清单的引文快照只含课程要求句，不含原始 PDF/LaTeX 源码/官网全文。
