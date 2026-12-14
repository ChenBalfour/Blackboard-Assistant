# DeliverMate

**老师改了要求，我准备交的这一版还缺什么？**

[English](README.md) · [开发版 Skill](skills/delivermate/SKILL.md) · [技术设计](docs/implementation.md) · [协作指南](CONTRIBUTING.md)

DeliverMate 是港中深 NLP 课程 A9 小组项目。我们从 Blackboard 附件同步入手，研究如何让 Agent 在多份说明、补充公告和本地文件之间找到适用的要求，并逐条给出交付证据。

### 第一次加入项目

```sh
git clone https://github.com/ChenBalfour/DeliverMate.git
cd DeliverMate
python -m unittest discover -s tests -v
```

需要仓库访问权限和 Python 3.9 或以上版本。离线测试只用 Python 标准库，不需要 Blackboard 登录或 API Key。克隆后用浏览器打开 [docs/workflow.html](docs/workflow.html)，可以切换原型 Notebook、课程作业和企业交付三个场景。后两项使用模拟数据。

### 试用开发版

把 [skills/delivermate](skills/delivermate) 整个文件夹复制到 Agent 的技能目录。使用 Codex 时可放在目标项目下的 `.agents/skills/delivermate/`。保留 `pilot/` 下的原型用于对照。

> 用 $delivermate 比较 pilot/fixture 里的上周教师版、本周教师版和学生工作版。说明哪些单元格发生了变化，哪些需要我复核。不要修改原件。

预期能发现教师将分母从 5 改为 4，本地仍使用旧公式，并且保留了独立的个人笔记。仅凭模板有更新，不能推断学生违反了提交规定。

### 开发进度

| 部分 | 当前状态 |
| --- | --- |
| [原始 V1、V2 和示例材料](pilot/README.md) | 组员提供的原型快照，单独保留 |
| [附件管理脚本](skills/delivermate/scripts) | 支持基本格式校验、哈希比对、保留本地编辑和重复同步 |
| [开发版工作流](skills/delivermate/SKILL.md) | 通过 Agent 指令解读要求、分析冲突并核对交付证据 |
| [交付检查器](skills/delivermate/scripts/check_delivery.py) | 按规则清单核对文件与 ZIP 条目，输出带证据的结论；规则与边界见 [rules.md](skills/delivermate/references/rules.md) |
| [A9 评测套件](experiments/README.md) | 已冻结 skill v1/v2 两版条件、24 条留出任务、离线 harness 与程序化评分器 |
| [留出实验](experiments/results/exp-001/README.md) | 三条件 × 2 seed（deepseek-chat）：bare 0.375 · skill v1 **0.521** · skill v2 0.396；v1 以更少 token 胜出 |
| 历史原件快照 | 待团队开发与验证 |

离线测试覆盖 Python 脚本行为。网页演示与测试通过均不能代替正式 Agent 实验。仓库目前为私有，公开范围和许可证留待全组讨论。
