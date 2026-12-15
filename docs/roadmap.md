# Blackboard Assistant · A9 路线图

**An Evidence-Grounded Agent Skill for Requirement Tracking and Delivery Verification**

> 老师改了要求，我这一份提交包到底还要改哪里？

开发一套可安装的 Agent Skill，让用户看清哪些要求对自己生效、证据在哪里、手上的文件还缺什么。配套实验研究哪些改进有用、成本如何、什么时候应保留判断。

[任务总览](https://github.com/ChenBalfour/Blackboard-Assistant/issues/1) · [里程碑](https://github.com/ChenBalfour/Blackboard-Assistant/milestones) · [课程要求](https://nlp-course-cuhksz.github.io/final-project.html#trackA) · [协作约定](../CONTRIBUTING.md)

## 近期交付

日期为 2026 年深圳时间。一个人推进时，先核实结果、准备海报与演示，再补全报告复现材料。盲评可独立进行。产品增强按下一节的依赖推进，无需赶在海报前全部完成。

| 节点 | 要交付的成果 | 对应工作 |
| --- | --- | --- |
| 12 月 17 日 17:00 前 | 英文海报，标出基线、主要发现、失败案例和局限 | [版本时间线](https://github.com/ChenBalfour/Blackboard-Assistant/issues/6) · [人工抽检](https://github.com/ChenBalfour/Blackboard-Assistant/issues/8) · [复算主表](https://github.com/ChenBalfour/Blackboard-Assistant/issues/10) · [海报定稿](https://github.com/ChenBalfour/Blackboard-Assistant/issues/11) |
| 12 月 18 日 | 四分钟展示，演示一个文件在工作目录中存在却漏打包的案例 | [离线演示](https://github.com/ChenBalfour/Blackboard-Assistant/issues/12) · [计时讲稿](https://github.com/ChenBalfour/Blackboard-Assistant/issues/11) |
| 12 月 25 日 23:59 前 | 六页以内的英文报告正文、贡献与 AI 使用说明、可复现交付清单 | [题库复核](https://github.com/ChenBalfour/Blackboard-Assistant/issues/4) · [运行环境](https://github.com/ChenBalfour/Blackboard-Assistant/issues/5) · [报告与复现](https://github.com/ChenBalfour/Blackboard-Assistant/issues/13) |

如果人评尚未完成，注明已复核的数量与样本选择方法。模型复评和程序打分分列。海报前优先使用已经核实的证据。

## 当前状态（2026-12-16）

- [教师原件与公告核对](../skills/blackboard-assistant/references/source_tracking.md) 支持原件版本留存、逐行引用和时间核对。限定格式的抽取已通过合成样例，独立人工核对仍待完成。
- [课程与模拟客户演示](../examples/notice_review/demo.py) 共用同一套检查逻辑。真实客户验收仍需独立证据。

- **产品 V3 已实现并进入公开仓库**：`review_project.py`（逐字校验出处、规则版本与 revision、适用范围、冲突、撤销、本地历史、`--format markdown` 中文整改报告）、ZIP/PDF/Notebook 静态检查、两个离线演示、真实场景验收（[field-check/README.md](field-check/README.md)）与 130+ 项离线测试。按第三阶段安排，暂不制作海报、最终报告或新的付费实验。
- **首轮 exp-001 冻结结果**：24 道留出题 × 2 次重复，Bare 18/48、V1 25/48、V2 19/48；V1−Bare 为 +14.58 个百分点，但描述性配对区间跨零，不能宣称显著。详见 [exp-001](../experiments/results/exp-001/README.md)。
- **补充实验（20 道新题 × 2 次重复）**：同一 V2 指令文本、仅改检查器工具参数的嵌套字段描述（V3-A），整题成功从 24/40 到 32/40；同技能的 30 次双方都作答时各为 24/30，多出的 8 次来自 V2 的 10 次步数耗尽；平均 token 33,074 → 10,481。**目前最清晰的发现是工具接口描述影响任务完成能力，而不是产品 V3 的语义能力已被证明提升。**
- **次级证据现状**：34 份回答的复核是 AI 辅助的条件掩码复核（非真人盲评、非人工金标准），与程序评分一致 19/33（Cohen's kappa 0.2759），并刻意过采样分歧案例；8 道冻结题的抽样复核见 [spot-check.md](../experiments/audit/spot-check.md)。**人工评审仍未完成。**
- **审计与复算**：480 条独立任务运行，累计 4,852,764 tokens；离线复算命令与边界见 [audit README](../experiments/audit/README.md)。

## 产品路线

沿用原生 `SKILL.md` 和 Python 脚本。Agent 阅读授权材料、理解适用对象、关联来源和解释冲突。脚本只对指定交付物验证可观察的事实。由用户决定是否修改和提交。

| 顺序 | 产物 | 如何判断完成 |
| --- | --- | --- |
| 1 | [规则与出处](https://github.com/ChenBalfour/Blackboard-Assistant/issues/2) + [教师快照](https://github.com/ChenBalfour/Blackboard-Assistant/issues/9) | 一条规则有稳定 ID、范围、版本、原文位置和强制程度。更新教师原件时保留学生副本。 |
| 2 | [变更追踪](https://github.com/ChenBalfour/Blackboard-Assistant/issues/14) | 能指出新增、修改、明确撤销和未确认的条款，保留未受影响的旧要求。缺历史时说明证据不足。 |
| 3 | [文件与 ZIP](https://github.com/ChenBalfour/Blackboard-Assistant/issues/3) · [PDF](https://github.com/ChenBalfour/Blackboard-Assistant/issues/15) · [Notebook](https://github.com/ChenBalfour/Blackboard-Assistant/issues/16) | 检查准确路径、明确要求的尺寸、页数、章节、单元格或已保存输出。只读，不执行提交物。 |
| 4 | [整改报告与安装包](https://github.com/ChenBalfour/Blackboard-Assistant/issues/17) | 指出必改、待确认、建议和不适用项，逐项给出来源、观察与复查方法。在干净目录试装。 |
| 5 | [真实作业验收](https://github.com/ChenBalfour/Blackboard-Assistant/issues/18) | 用授权的本组材料检查一次，再在副本上模拟缺件、修复并复查。只记录脱敏结果，区分真实与模拟。 |

**贯穿示例**　新公告只要求 B 班把 `predictions.csv` 放在 ZIP 根目录。文件在本地、包里没有时，B 班应收到重新打包建议。A 班不适用。班别未知时先问清。重新打包后，应以新 ZIP 为准复查。找到文件或标题只能证明它存在。

## 研究问题与证据

首轮记录见 [exp-001](https://github.com/ChenBalfour/Blackboard-Assistant/tree/a36206847b94b1d2609c4716a0af200a684ab32a/experiments/results/exp-001) 和 [运行覆盖](https://github.com/ChenBalfour/Blackboard-Assistant/issues/7)。下面是规划时的证据快照。后续脱敏材料的发布与复算由 [实验复算任务](https://github.com/ChenBalfour/Blackboard-Assistant/issues/10) 跟踪。

| 问题 | 对照与现有证据 | 可以得出的结论 |
| --- | --- | --- |
| RQ1　加载 Skill 有帮助吗？ | 首轮 24 道留出题，每组各跑两次。Bare 18/48，V1 25/48，V2 19/48。三组工具相同。 | V1 在这组题上得分较高，配对区间包含零，优势仍不确定。 |
| RQ2　增加操作指令能改善表现吗？ | [版本核对](https://github.com/ChenBalfour/Blackboard-Assistant/issues/6)区分冻结的 V1、V2 和后续评估驱动的改动。 | 样本中 V2 没超过 V1。还不能把变化归因于指令长度。 |
| RQ3　检查器参数说明影响什么？ | 另取 20 道新合成题，固定 V2 指令。明确字段后，整题成功从 24/40 到 32/40，耗尽步数从 10 次到 0 次，平均 token 下降约 68%。 | 有最终答复时分别为 24/30 和 32/40，两者都是 80%，样本构成不同。最清晰的改善是更多任务能完成。 |
| RQ4　哪些任务获益？ | 已有[分层探索](../experiments/audit/subgroups.md)（描述性，事后分组）：结果不支持“难度越高收益越大”；原始难度分组与冻结 tier 分组需分开看。是否做[新配对实验](https://github.com/ChenBalfour/Blackboard-Assistant/issues/20)待定。 | “越复杂越有用”仍是假设。保留无收益与反例，不把事后分组写成预先假设检验。 |

**统计口径**　全样本整题成功率是主指标，未答复计失败。记录错放行、误阻塞、证据错误、失败类型、每题 token 和耗时。首请求加载增量已计入正常用量。以任务为配对单位保留两次重复。不同题池分别报告，复用对照不重复计数。

**实验边界**　`experiments/pilot/` 的同名版本是早期原型。实验 V1/V2 是冻结指令条件，V3-A 仅指工具参数描述改动。完整 V3 产品（规则出处、历史、内容检查与报告）已在真实场景验收中使用，但仍未经同口径对照评测。新题由项目助手合成，真实课程表现需单独验证。优先复用已完成的数据，另行确定预算后再做付费扩展。

## 后续探索

- [语义复核](https://github.com/ChenBalfour/Blackboard-Assistant/issues/21)只做带证据的建议，保留人工判断。
- [第二个 Agent 或模型](https://github.com/ChenBalfour/Blackboard-Assistant/issues/22)一次只替换一个变量，记录安装和实际加载情况。
- [企业迁移](https://github.com/ChenBalfour/Blackboard-Assistant/issues/23)已完成虚构客户批次和变更单回放。真实业务中的签收与延期需要另外验证。

进度与认领以 [#1](https://github.com/ChenBalfour/Blackboard-Assistant/issues/1) 及各子任务为准。只共享可发布的脱敏证据，原始作业、快照、盲评映射、模型会话和凭据保留在本地。
