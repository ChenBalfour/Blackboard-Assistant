# Blackboard Assistant

**组员项目** · [sophia-yisio/bb-assistant](https://github.com/sophia-yisio/bb-assistant)

[English](README.md) · [使用指南](docs/guide/README.zh-CN.md) · [离线示例](examples/README.md) · [研究复现](experiments/README.md) · [MIT 许可证](LICENSE)

**老师改了要求，你准备交的 ZIP 里还缺什么？** Blackboard Assistant 可以读作业说明、跟进补充公告，再检查你选中的提交包。它包含一个 Agent Skill 和一套可独立运行的 Python 工具，源自香港中文大学（深圳）NLP 课程 A9 小组项目。

假设老师发公告，要求 B 班加交 `predictions.csv`。你在电脑上看到了这个文件，但它和 `submission.zip` 并排放着。检查器会打开 ZIP 的文件目录，按班别给出结论。

| 场景 | 结果 | 下一步 |
| --- | --- | --- |
| B 班，包里只有 `report.pdf` | **FAIL** | 把 `predictions.csv` 放进 ZIP 根目录再检查 |
| A 班，同一个包 | **PASS** | 新公告对 A 班不适用 |
| 班别不明，同一个包 | **UNKNOWN** | 确认公告适用的班别 |
| B 班，两个文件都在 ZIP 根目录 | **PASS** | 继续核对清单没覆盖的要求 |

## 先跑一个例子

安装 Python 3.9 或更高版本。运行下面三行即可复现上表，无需登录、配置 API 密钥或安装第三方库。

```sh
git clone https://github.com/ChenBalfour/Blackboard-Assistant.git
cd Blackboard-Assistant
python -B examples/zip_review/demo.py
```

演示会依次检查四种情况。第一种故意漏交文件，四次判定都符合预期时，演示才会成功退出。[查看完整示例输出](examples/zip_review/replay/transcript.txt)。

## 检查自己的作业

**用 Agent 检查**　把 [`skills/blackboard-assistant/`](skills/blackboard-assistant/) 整个目录复制到 Agent 的技能目录。以 Codex 项目为例，复制后应能找到 `.agents/skills/blackboard-assistant/SKILL.md`。在项目里开启新会话，试着这样说。

> $blackboard-assistant 我是 B 班学生。请读 brief.md 和 notice.md，核对 submission.zip。每个缺件都附上公告原文和位置，列出还需要我确认的事项，再告诉我哪些文件要重新打包。不要改动文件或提交作业。

**用 Python 检查**　如果你的包遵循[示例作业说明](examples/zip_review/brief.md)和[示例公告](examples/zip_review/notice.md)，可把下面的 `submission.zip` 换成实际路径运行。

```sh
python -B skills/blackboard-assistant/scripts/review_project.py --manifest examples/zip_review/rules.json --target submission.zip --scope section=B --format markdown
```

这个样例只核对表里的两条文件要求。换一门课时，请先[按自己的作业说明建清单](docs/guide/README.zh-CN.md#按自己的作业说明建清单)。去掉 `--format markdown` 可输出 JSON。只有检查 PDF 内容时才需要[额外依赖](requirements.txt)。

## 能帮你核对什么

- **作业公告**　保留原文和行号，比较新旧要求，区分发布时间、生效时间、截止时间和迟交窗口。[查看来源追踪方法](skills/blackboard-assistant/references/source_tracking.md)
- **文件与压缩包**　核对文件名、目录层级和班别，找出放错位置的文件，修复后可用同一份清单复查。
- **PDF 与 Notebook**　核对页数等明确约束，检查已保存的单元格和输出，不运行代码。[查看支持的规则](skills/blackboard-assistant/references/project_review.md)
- **Blackboard 课程资料**　有浏览器能力的 Agent 可在获授权的课程里查找公告。按需保留教师原件，和个人笔记分开比对。[查看课程操作指南](skills/blackboard-assistant/references/blackboard.md)

### 哪些情况需要人工确认

通过只代表清单中适用的检查项已满足。检查器无法判断答案是否正确、是否上传成功或是否按时提交。原文拿不到、公告冲突或适用范围不明时，先向老师确认。复查工具不会代交作业，也不会运行压缩包里的程序。Python 演示完全离线，使用 Agent 时的数据处理方式取决于所选工具。

## 仓库导航

| 想做什么 | 从这里开始 |
| --- | --- |
| 安装、从 DeliverMate 迁移或读懂检查结果 | [使用指南](docs/guide/README.zh-CN.md) |
| 运行三个离线例子 | [示例目录](examples/README.md) |
| 查看可安装的 Skill | [SKILL.md](skills/blackboard-assistant/SKILL.md) |
| 了解实现和真实场景验收 | [文档索引](docs/README.md) |
| 复现实验或查看早期原型 | [研究复现](experiments/README.md) · [原型存档](experiments/pilot/README.md) |
| 运行测试或提交改进 | [测试目录](tests/README.md) · [贡献指南](CONTRIBUTING.md) |

## A9 研究结果

同一组工具下，Skill 能让 Agent 更准确地核对交付物吗？首轮使用 24 道合成留出题，每题重复两次，三组均可使用相同的四个工具，最多执行 20 步。

| 条件 | 整题成功 | 判定正确 | 步数耗尽 | 平均 token |
| --- | ---: | ---: | ---: | ---: |
| Bare | 18/48 | 35/48 | 8/48 | 30,914 |
| Skill V1 | 25/48 | 42/48 | 0/48 | 21,445 |
| Skill V2 | 19/48 | 37/48 | 5/48 | 33,848 |

V1 比 Bare 高 14.58 个百分点，配对 95% 区间为 −2.08 至 +31.25，跨过零，暂时无法确认增益稳定。[查看首轮实验](experiments/results/exp-001/README.md)

另取 **20 道新合成题**，固定 V2 指令，只补充工具参数的嵌套结构说明，整题成功从 24/40 升至 32/40。V2 有 10 次耗尽步数，其中 8 次在 V3-A 下成功。这个结果只适用于 **V3-A 接口改动**。完整产品尚未做同口径评测。实验只用一个模型端点，程序评分依赖字面匹配，已有复核由 AI 辅助完成，独立人评仍待完成。

[复算 480 次历史运行](experiments/audit/README.md) · [查看 13 条仓库验收规则](docs/field-check/README.md) · [阅读复核局限](experiments/audit/masked-review.md)

## 许可证

项目代码和原始原型均采用 [MIT 许可证](LICENSE)。第三方依赖及课程引文保留各自的权利与适用条款。本项目由学生团队独立开发。
