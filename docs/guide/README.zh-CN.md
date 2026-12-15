# Blackboard Assistant 使用指南

[项目首页](../../README.zh-CN.md) · [English](README.md) · [离线示例](../../examples/README.md)

作业说明是一段自然语言，或者需要打开课程网站时，可以让 Agent 帮你梳理要求。手上已有明确清单和提交包时，直接用 Python 检查即可。

## 1. 下载并试跑

准备 Git 和 Python 3.9 或更高版本。在终端运行以下命令。Windows 找不到 `python` 时可试用 `py -3`，macOS 和 Linux 可用 `python3`。

```sh
git clone https://github.com/ChenBalfour/Blackboard-Assistant.git
cd Blackboard-Assistant
python -B examples/zip_review/demo.py
```

如果从 GitHub 下载源码 ZIP，解压后进入包含 `skills/` 的目录，直接执行最后一行。预期结果依次是 `fail → pass → unknown → pass`。演示使用合成材料，无需账号或 API 密钥。

只有检查 PDF 内容时才需要 `pypdf`。请在仓库根目录、你打算使用的 Python 环境中运行 `python -m pip install -r requirements.txt`。单纯核对 ZIP 中有没有 `report.pdf` 不需要安装依赖。

## 2. 把 Skill 装到 Agent

以 Codex 项目为例，把[整个技能目录](../../skills/blackboard-assistant/)复制到你要检查的项目下的 `.agents/skills/` 里。也可以在仓库根目录运行下面这行，把 `../my-course` 换成你的项目目录。如果已有同名安装，复制会停止，避免覆盖已有文件。

```sh
python -c "import shutil; shutil.copytree('skills/blackboard-assistant', '../my-course/.agents/skills/blackboard-assistant')"
```

确认能找到 `my-course/.agents/skills/blackboard-assistant/SKILL.md`。在课程项目中开启新会话。如果使用其他 Agent，请按该工具的技能目录规则安装，保留 `references/`、`scripts/`、`agents/` 和 `LICENSE`。

> $blackboard-assistant 请阅读作业说明和最新公告，按 B 班的要求核对 submission.zip。每个问题都附上原文和位置，区分必改项、建议项和待确认项。不要改动或上传任何文件。

查 Blackboard 时，提供具体课程链接和作业名称。Agent 需要能访问你已获授权的浏览器会话。遇到登录页时，请自己在浏览器里登录。请勿把账号密码、Cookie 或带登录凭据的链接写进清单。涉及个人作业时，先确认所用 Agent 会向模型服务发送哪些资料。[课程操作说明](../../skills/blackboard-assistant/references/blackboard.md)

## 按自己的作业说明建清单

把个人课程资料放在仓库外。以下例子用 `my-course` 存放作业，与仓库放在同一级目录。除明确要求切换目录的步骤外，均从仓库根目录开始。

```text
workspace/
├── Blackboard-Assistant/
└── my-course/
    ├── brief.md
    ├── notice.md
    └── submission.zip
```

### 第一步　生成并核对清单

普通中文、英文作业说明和 PDF 可以让 Agent 阅读原件，在原文旁生成 `manifest.json`。逐条确认原文、位置、班别和修订版本。[完整清单示例](../../examples/zip_review/rules.json)展示了文件要求如何对应到原文。[清单格式说明](../../skills/blackboard-assistant/references/project_review.md)还涵盖撤销、冲突、PDF 和 Notebook。

如果原文符合以下**限定英文格式**，也能直接使用离线导入器。每行写一条，文件名两侧的反引号需要保留。下面是练习材料，请在单独目录里试用，不要覆盖真实原件。两个文件都应使用 UTF-8 编码。

`brief.md`

```text
Required at the ZIP root: `report.pdf`.
```

`notice.md`

```text
Section B only: Required at the ZIP root: `predictions.csv`.
Section B only: Due: 2026-12-17 17:00+08:00
```

按自己的终端选择一组命令，切换到 `my-course` 后生成清单。若 `manifest.json` 已有手动修改，请使用新的输出文件名。

**Windows PowerShell**

```powershell
Set-Location ../my-course
python -B ../Blackboard-Assistant/skills/blackboard-assistant/scripts/extract_brief.py --course DATA3020 --assignment A3 brief.md notice.md | Set-Content -Encoding utf8 manifest.json
```

**Bash 或 zsh**

```sh
cd ../my-course
python -B ../Blackboard-Assistant/skills/blackboard-assistant/scripts/extract_brief.py --course DATA3020 --assignment A3 brief.md notice.md > manifest.json
```

打开 `manifest.json`。本例应有两条文件规则、一条截止时间，`unresolved` 为空。若有没识别的句子，请对照原文补充。遇到自由文本或复杂修订，先人工确认再核验。[查看可识别的格式](../../skills/blackboard-assistant/references/source_tracking.md)

### 第二步　检查要交的 ZIP

留在 `my-course` 目录运行。把班别换成你的真实班别。若暂时不确定，去掉整段 `--scope section=B`。原文文件要和清单保存在一起。

```sh
python -B ../Blackboard-Assistant/skills/blackboard-assistant/scripts/review_project.py --manifest manifest.json --target submission.zip --scope section=B --format markdown
```

Markdown 输出中文报告，包含文件摘要、原文依据和下一步建议。去掉 `--format markdown` 可获得 JSON，查看 `summary.verdict` 与每条规则的状态。

| 判定 | 退出码 | 下一步 |
| --- | ---: | --- |
| `pass` | 0 | 已核对的必交项通过，继续确认清单外的要求 |
| `na` | 0 | 没有适用的必交项，需要核对适用范围 |
| `fail` | 1 | 修复明确缺件或路径问题，再检查 |
| 输入错误 | 2 | 核对文件路径、引文、JSON 格式和历史记录 |
| `unknown` | 3 | 补充班别、处理公告冲突或提供可读的文件 |

### 第三步　修复后复查

如果 `predictions.csv` 在 ZIP 旁边或包内子文件夹里，请自己把它放在 ZIP 根目录，重新打包并再次运行命令。报告中的 SHA-256 可区分两次核对的文件。公告里显示截止时间并不能证明实际提交时间。

默认不保存历史。确实需要保留一版规则和来源时，追加 `--history .delivery/history --record`。以后对比时只写 `--history .delivery/history`，即可读取上一版。该目录可能含有课程原文，请留在本地。[版本与来源追踪](../../skills/blackboard-assistant/references/source_tracking.md)

## 从 DeliverMate 迁移

原有本地目录可以保留。在原仓库根目录运行 `git remote set-url origin https://github.com/ChenBalfour/Blackboard-Assistant.git` 更新地址。脚本引用改用 `skills/blackboard-assistant/`，提示词改用 `$blackboard-assistant`。脚本名称、检查参数与判定规则保持不变。替换旧版安装时请保留个人文件和历史。冻结实验快照仍沿用当时的名称。
