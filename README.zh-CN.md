# DeliverMate

**老师改了要求，我准备交的这一版还缺什么？**

[English](README.md) · [开发版 Skill](skills/delivermate/SKILL.md) · [A9 路线图](docs/roadmap.md) · [技术设计](docs/implementation.md) · [证据审计](experiments/audit/README.md) · [真实场景验收](docs/field-check.md) · [协作指南](CONTRIBUTING.md)

DeliverMate 是港中深 NLP 课程 A9 小组项目：一个用于需求追踪与只读交付核验的 Agent Skill。Agent 阅读获准的作业说明与后续公告，把每条义务连同原文出处记录下来，再对某一具体交付物（ZIP、文件集、PDF 或 Notebook）核验。Python 脚本只验证可观察的事实，不执行、不修改、不提交作业。

[教师原件追踪、公告时间核对与模拟客户变更](skills/delivermate/references/source_tracking.md)已提供离线回放。新增功能只做了脚本验证，没有纳入原有 Agent 成功率。

## 文件在本地，不等于已交进 ZIP

新公告只要求 B 班把 `predictions.csv` 放在 ZIP 根目录。文件在 ZIP 旁边，但压缩包里只有 `report.pdf`。

| 情形 | 判定 | 依据 |
| --- | --- | --- |
| B 班 | **FAIL** | 压缩包里缺少要求的 CSV |
| A 班 | **N/A** | 该新增要求只适用于 B 班 |
| 班别不明 | **UNKNOWN** | 仅凭公告无法确定适用范围 |

`python -B examples/zip_review/demo.py` 可端到端复现；`docs/workflow.html` 是离线演示页（含原型 Notebook 样例与两个模拟交付案例）。

## 安装与运行

环境：Python 3.9+（实际运行使用 **Python 3.11.5**）。只有可选的 PDF 检查需要第三方包 **pypdf 6.19.0**（见 `requirements.txt`），其余仅用标准库。

```sh
git clone https://github.com/ChenBalfour/DeliverMate.git
cd DeliverMate
python -B -m unittest discover -s tests -v     # 离线测试，无需 API Key 或登录
python -B examples/zip_review/demo.py          # Issue #12 回放演示
python -B examples/project_review/demo.py      # 清单、更新与历史演示
python -B docs/field-check/field_check.py      # 用真实课程要求核验本仓库
```

使用 Skill 时，把 `skills/delivermate/` 整个复制到 Agent 的技能目录（Codex 例如 `.agents/skills/delivermate/`）；该目录自包含 `SKILL.md`、`references/` 与 `scripts/`。

## 开发版 V3 已实现的功能

| 组件 | 作用 |
| --- | --- |
| `skills/delivermate/SKILL.md` | 使用/不使用边界、证据规则、按需读取的清单与内容检查说明；不提交、不修改作业 |
| `scripts/review_project.py` | 按带出处清单核验一个交付物：逐字校验引文、规则版本、适用范围、冲突、撤销、本地历史与内容检查；输出 JSON 或 `--format markdown` 中文整改报告 |
| `scripts/check_delivery.py` | 只读小检查器：`file_exists` 与 `zip_entry`（区分文件/目录条目），同一套判定语义 |
| `scripts/check_update.py` | 对同一交付物比较两个规则版本（变化、冲突、revision 规则） |
| `scripts/rule_history.py` | 本地内容寻址的规则与来源快照历史 |
| `scripts/inspect_pdf.py` / `inspect_notebook.py` | PDF 页数/尺寸/标题与 Notebook 单元格/保存输出的静态检查（无 OCR、不执行代码） |
| `examples/zip_review/` | 离线演示：缺 CSV / A 班豁免 / 重新打包后通过，附实际回放 |
| `examples/project_review/` | 离线演示：清单、更新与历史 |
| `experiments/` | 冻结的 24 条留出 + 4 条开发任务、harness、rubric、首轮与补充实验结果、审计 |
| `tests/` | 离线测试套件（脚本、检查器边界、演示、评分器、judge、field check 等） |

只读边界：PASS 只证明要求的路径存在（或所述 PDF/Notebook 事实成立），不能证明内容质量；目标不可读、范围缺失或来源矛盾时返回 UNKNOWN；复查不修改、不上传、不提交作业。使用边界见 `SKILL.md` 的 "Do not use DeliverMate when"。

## 研究问题与证据

A9 的问题：**打包成 Skill 是否改变 Agent 在留出交付核对任务上的产出，代价是什么？** 下列结果均可离线复算；第三阶段没有再运行任何付费实验。

- **首轮：24 条留出任务 × 2 次重复 × 3 个条件 = 144 次运行**（请求模型 `deepseek-chat`，2026-12-14；三组工具相同、步数预算均为 20 步）：

| 条件 | 整题成功 | 最终判定正确 / 全部 | 耗尽 20 步 | 平均 token（入+出） |
| --- | ---: | ---: | ---: | ---: |
| Bare | 18/48（37.50%） | 35/48 | 8 | 30,914 |
| Skill V1 | 25/48（52.08%） | 42/48 | 0 | 21,445 |
| Skill V2 | 19/48（39.58%） | 37/48 | 5 | 33,848 |

V1 比 Bare 高 14.58 个百分点，但描述性配对 95% 区间为 −2.08 到 +31.25，**跨零，不能宣称 V1 显著更好**；本样本中 V2 没有超过 V1。详见 [exp-001](experiments/results/exp-001/README.md) 与 [审计 README](experiments/audit/README.md)。

- **补充实验：20 道新合成题 × 2 次重复**：同一份 V2 指令文本，只把检查器工具参数的结构化描述（嵌套规则字段）改为 V3-A。整题成功从 24/40（60%）升到 **32/40（80%）**（+20 分，描述性 95% 区间 +5 到 +37.5）；每次尝试平均 token 从 33,074 降到 10,481，耗尽步数从 10/40 降到 0/40。两组都作答的 30 次里各通过 24/30，多出的 8 次来自 V2 的 10 次步数耗尽。请求模型 `deepseek-chat`；该批服务返回的模型名为 `deepseek-flash`（2026-12-15）。

**目前最清晰的科学发现是：工具接口描述显著影响任务完成能力；现有结果不足以证明完整产品 V3 的语义判断能力全面提升。**

**产品 V3 与实验 V3-A 的区别**：V3-A 是受控实验中冻结的*指令+工具参数描述*条件（同一 V2 指令文本，仅改嵌套规则字段）；产品 V3 是上面列出的可安装 Skill（完整复查流程、历史、PDF/Notebook 检查与中文报告），功能更多，但**尚未**接受同样的匹配预算对照评测。`pilot/` 是早期 Blackboard 原型；实验 V1/V2 是冻结的指令条件，不是产品 V3。

- **次级证据的边界**：34 份回答的复核是 **AI 辅助的条件掩码复核**（不是真人盲评，也不是人工金标准），与程序评分一致 19/33（Cohen's kappa 0.2759），且刻意过采样了分歧案例。见 [masked-review.md](experiments/audit/masked-review.md) 与 [spot-check.md](experiments/audit/spot-check.md)。尚无人工评审。
- **规模与成本**：全部研究共 480 条独立任务运行（首轮 144、开发 32、旧题回放 144、新题配对 80、提示词对照 80）；累计使用 4,852,764 tokens。
- **离线复算**：`python -B experiments/tasks/verify_tasks.py`、`python -B experiments/audit/check_tables.py`、`python -B experiments/audit/compare_pairs.py`、`python -B experiments/audit/masked_review.py`。

**局限**：任务为合成题（由项目助手辅助编写），虽为留出，但不是真实课程作业；只使用了一个模型端点，重复编号不保证采样确定性；首轮日志只记录请求名称，确切 API 模型版本与日期见实验 README 与审计记录。程序评分按字面匹配、粒度较粗，已知误判方向与 AI 复核已如实报告。使用边界：无可用要求来源、判断内容质量、要求提交/修改、未决冲突或无关课程浏览时不适用。

## 仓库结构

- `skills/delivermate/` — Skill 本体、参考文档与脚本
- `examples/` — 两个离线演示及回放
- `experiments/` — 题目、harness、rubric、结果、审计、补充实验协议
- `tests/` — 离线测试套件
- `docs/` — 路线图、技术设计、离线演示页、真实场景验收（含清单与报告）
- `pilot/` — 原始 V1/V2 Blackboard 原型，保持不动

## 真实场景验收与仓库状态

[真实场景验收（Issue #18）](docs/field-check.md) 用从课程指南（第 4、5、16 页）与课程官网 A9 部分整理的真实要求，对本仓库快照运行产品。课程**没有**要求 A9 仓库交 ZIP，脚本仅用 ZIP 作为只读测试载体。完整快照 13/13 条规则通过；模拟删除 `SKILL.md` 与三条件结果表时正确阻塞（`skill-md`、`three-condition-table`）；恢复后复查结果与首次完全一致。

本仓库由 A9 项目组维护，目前在 GitHub 公开；团队**尚未**选择公开许可证，因此未授予任何许可。不要上传私人材料（原始回答、条件映射、凭据、课程原始文件）。见 [CONTRIBUTING.md](CONTRIBUTING.md)。
