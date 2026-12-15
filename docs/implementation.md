# Blackboard Assistant · A9 技术设计与实现

**要回答的问题**　最新要求中，哪些适用于我？这次准备交的具体版本还有哪些遗漏，依据在哪里？

[离线演示页](workflow.html) · [课程 A9 要求](https://nlp-course-cuhksz.github.io/final-project.html#trackA) · [真实场景验收](field-check/README.md) · [证据审计](../experiments/audit/README.md)

原型快照见 [pilot](../experiments/pilot/README.md)；当前开发入口是 [skills/blackboard-assistant](../skills/blackboard-assistant/SKILL.md)。本文描述 V3 的实际实现与边界。`experiments/pilot/` 中的 `blackboard-study` v1/v2 是早期原型（只做附件校验与同步）；A9 实验的 V1/V2 是 2026-12 冻结的指令条件；V3-A 是同一 V2 指令下仅改工具参数描述的条件（见 [audit README](../experiments/audit/README.md)）。产品 V3 是本文描述的完整 Skill。

## 1. 同一个 Skill，三个入口

| 用户意图 | 最少输入 | 输出 |
| --- | --- | --- |
| 建档 · “把这次作业要交什么整理好” | 作业标识与获准读取的说明/公告 | 带原文出处的规则清单（可写入本地历史） |
| 追更 · “上次之后改了什么，影响我吗” | 上一版规则、本次材料、适用范围 | 只列适用的新增/修改/撤销/未确认项，保留未受影响的旧要求 |
| 验收 · “查一下我准备交的这个包” | 当前规则清单与明确的文件/ZIP/仓库版本 | 逐项 PASS/FAIL/UNKNOWN/N/A、出处、观察证据与修复动作（JSON 或中文 Markdown） |

三者可独立进入。Agent 负责阅读授权材料、抽取并解释要求、判断冲突与适用范围；Python 脚本只按清单验证可观察的事实。只给旧材料时按该版本检查并标明来源时间，不宣称已核实最新公告。

## 2. 清单、来源与历史（`review_project.py` / `rule_history.py`）

- **清单（manifest）**：`schema: 1`，含 `course`、`assignment`、来源映射 `sources`（本地 `.md`/`.txt` 快照）与 `rules` / 可选 `withdrawn`。每条规则有稳定 `id`、正整数 `revision`、`deliverable`、`strength`（`required`/`suggested`/`bonus`）、可选 `applies_if`、`evidence`（`source_id`、`quote`；可加 `location`）、`check`。`conflict` 字段引用第二条来源。
- **出处校验**：`evidence_bundle` 在清单同目录读取来源快照，逐字验证 `quote`，定位起始行并记录来源哈希。定位不到、引文重复但未给 `line`、缺来源快照都会报错（退出码 2）。
- **路径与版本**：规则路径必须是项目相对路径（拒绝绝对路径、盘符、`..` 与空段）；修改一条规则（`check`/`strength`/`applies_if`/`deliverable`/`conflict`）必须递增 `revision`，回退或重复会被拒绝；重复 `id`、重复 scope 键被拒绝。
- **历史**：`History` 按 `course + assignment + scope` 分头，对象按内容哈希存储、`HEAD` 指向最新快照；同一规则集（忽略规则呈现顺序）重复写入返回 `unchanged`，否则返回 `recorded`。存在未确认的遗漏（omitted）或冲突时不推进历史头（`held_for_review`）。`--history` 默认只读；`--record` 才写入。无历史时视为首次 baseline。
- **复查语义**：同一份当前目标同时按新旧规则检查；输出每条的 `change`（baseline/added/modified/unchanged/omitted/withdrawn/conflict）、`fields`、`previous_status` 与旧证据；目标哈希在复查前后必须一致，否则报错。
- **聚合**：任一适用必交项 FAIL → `fail`；无已证实失败但有未决必交项（UNKNOWN）→ `unknown`；至少一项适用且全部必交项 PASS 且范围已核实 → `pass`（只写“本次检查范围内通过”）；全部不适用 → `na`。`suggested`/`bonus` 只进 `advisory`，不阻塞。退出码：0 通过/不适用，1 确认缺件，2 输入或历史错误，3 待确认。

```json
{
  "schema": 1, "course": "DATA3020", "assignment": "a3",
  "sources": {"brief": "brief.md", "notice": "notice.md"},
  "rules": [
    {"id": "report", "revision": 1, "strength": "required", "deliverable": "submission",
     "check": {"type": "zip_entry", "path": "report.pdf"},
     "evidence": {"source_id": "brief", "location": "Section 2", "quote": "Submit report.pdf at the ZIP root."}},
    {"id": "predictions", "revision": 2, "strength": "required", "deliverable": "submission",
     "applies_if": {"section": "B"},
     "check": {"type": "zip_entry", "path": "predictions.csv"},
     "evidence": {"source_id": "notice", "location": "paragraph 2", "quote": "Section B must include predictions.csv."}}
  ]
}
```

## 3. 检查器（只读、不执行交付物）

**`check_delivery.py`**（简单文件清单；也是实验 harness 的 `run_checker` 后端）：

- `file_exists`：相对 `--workdir` 的真实文件（同名目录不满足）；解析后必须仍在工作目录内。
- `zip_entry`：比较归一化条目名（`\`→`/`、去开头 `./`）。路径**不带**结尾 `/` 时要求真实文件条目：目录条目 `x/`、`x` 下的嵌套文件、工作目录里的同名文件都不满足；路径**带**结尾 `/` 时要求目录，可由显式目录条目或任意嵌套条目隐含满足（合法 ZIP 可以没有目录条目）。
- 读取失败/目标缺失 → UNKNOWN；规则引用冲突来源 → UNKNOWN；不可读 ZIP 不会变成 FAIL。
- 兼容与安全：CLI、JSON 字段、状态、退出码与适用范围逻辑保持；拒绝重复规则 ID、重复 scope 键、绝对或越界的检查路径。

**`check_update.py`**：对同一目标比较 `--previous` 与 `--rules` 两份清单，输出变化与冲突；改规则须递增 revision；冲突规则不直接放行；路径校验与 `check_delivery` 共用规则。

**内容检查**（`review_project.py` 的 `check.type`；在 ZIP 内默认按条目读取，`"in": "workdir"` 读取工作目录文件；单文件最多 32 MiB，不把条目解压到磁盘）：

| 检查 | 参数与限制 | 不证明 |
| --- | --- | --- |
| `pdf_pages` | `max_pages`（含附录）；`exclude_appendix` 需人工确认 | 内容质量 |
| `pdf_size` | `width_mm`、`height_mm`、`tolerance_mm`（默认 1）、`orientation` | 内容质量；PDF 可用但布局美观 |
| `pdf_heading` | `heading` 须是空白归一化后的完整抽取行；无 OCR | 版式/质量；不可读页使“未找到”变为不确定 |
| `notebook_cell` | `cell_id`/`tag`/`heading` 三选一；标题为大小写敏感的 Markdown ATX；`require_output`/`forbid_errors` 需唯一代码单元格 | 执行正确性；保存过的输出可能是旧运行 |

重复或不唯一的单元格标识返回 UNKNOWN。缺少 `pypdf`、加密 PDF、超过大小限制、条目不唯一或读不出内容都返回 UNKNOWN 并说明原因。**任何检查都不执行单元格、不运行附件、不提交。**

**中文报告（`project_report.py`）**：同一结构化结果渲染为 Markdown，按“必须处理 / 需要确认 / 建议与加分项 / 已通过 / 不适用或已撤销”分组；逐项列出变更类型、状态、当前/旧/冲突出处（来源 ID、行号、原文）、观察与下一步；引文按字面代码格式渲染，避免伪造标题/链接；末尾注明只覆盖所列规则、不证明内容质量、未执行代码或代为提交。

**范围与冲突**：`applies_if` 为键值（值可为字符串或数组）；缺少范围键 → UNKNOWN；明确排除 → N/A；来源冲突的规则保留在清单中，状态为 UNKNOWN，冲突证据随报告输出，历史不前进。撤回必须完整撤回（写在 `withdrawn` 并带证据）；部分豁免用修改后的 `applies_if`。

## 4. 离线演示与真实场景验收

- [examples/zip_review](../examples/zip_review)：真实调用 `check_delivery.py`，演示 B 班缺 CSV（文件在工作目录）、A 班豁免、班别未知、重新打包后复查；回放文件由真实运行生成并归一化路径；规则是人预先整理的。
- [examples/project_review](../examples/project_review)：用 `review_project` 演示带出处的基线、补充公告更新、A/B 班范围、缺班别、重新打包后复查与历史跟随。
- [真实场景验收（Issue #18）](field-check/README.md)：从课程指南第 4/5/16 页与官网 A9 摘取要求，生成 13 条带引文的仓库检查清单；对仓库快照（ZIP 仅作只读测试载体）完整通过；模拟删除 `SKILL.md` 与三条件表时正确阻塞，恢复后与首次一致；历史重复写入稳定、输入文件哈希不变。

## 5. 实验与证据边界

- 首轮 exp-001（24 道留出 × 2 次重复，2026-12-14）：Bare 18/48、V1 25/48、V2 19/48；V1 的配对区间跨零，不能宣称显著；V2 未超过 V1。三组工具相同、步数预算相同（20 步），差异只在注入的 Skill 文本。见 [exp-001](../experiments/results/exp-001/README.md)。
- 补充实验（20 道新合成题 × 2 次重复，2026-12-15）：同 V2 指令，只改检查器工具参数的嵌套字段描述（V3-A）：24/40 → 32/40；同技能共同完成 30 次各 24/30，额外 8 次来自 V2 的 10 次步数耗尽；平均 token 33,074 → 10,481。请求模型 `deepseek-chat`，服务返回 `deepseek-flash`（见 [audit README](../experiments/audit/README.md)）。
- 次级证据：34 份回答的 **AI 辅助条件掩码复核**（非人工、非金标准；一致 19/33，kappa 0.2759；过采样分歧）与 8 道冻结题抽查；**人工评审尚未完成**。见 [masked-review.md](../experiments/audit/masked-review.md)、[spot-check.md](../experiments/audit/spot-check.md)。
- 总规模：480 条独立运行，累计 4,852,764 tokens；第三阶段未再调用付费 API。
- **产品 V3 与实验 V3-A 的区别**：V3-A 是受控实验中冻结的“V2 指令 + 工具参数描述”；产品 V3 是完整的可安装 Skill（含出处校验、历史、冲突/撤销、PDF/Notebook 检查、中文报告与真实场景验收），功能更多，**尚未**接受同样的匹配预算对照评测。现有证据不足以证明 V3 的语义判断能力全面提升。
- 边界：任务为合成题（项目助手辅助编写），只用一个模型端点；重复编号不保证采样确定性；程序评分按字面匹配（已知误判方向在审计中记录）；没有真人盲评、没有第二 Agent/模型条件、没有安装量数据。

## 6. 未实现或明确不做

- [公告导入器](../skills/blackboard-assistant/references/source_tracking.md) 可解析限定格式的英文条款。自由文本、复杂撤销和适用范围仍需逐项核对。
- 语义复核与第二个 Agent 的评估仍在[计划中](roadmap.md)。企业变更单已用[模拟案例](../examples/notice_review/demo.py)回放，尚无真实客户验证。
- 无 OCR、不执行 Notebook 单元格、不检查压缩包 CRC/内容质量；跨版本历史只保存规则与来源快照，不保存旧交付物本身。
