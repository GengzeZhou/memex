# Memex · 研究项目模板

[查看完整模板](templates/research/) · [项目指引](templates/research/AGENTS.md) · [每日记录模板](templates/research/.claude/templates/daily.md)

**一个研究项目一个根目录。** 直接在这个目录打开 Codex 或 Claude Code，两者共用同一份项目记忆。不需要采集聊天记录、安装插件、登记项目或同步 GitHub。

```text
my-study/
├── AGENTS.md                    工作规则、开工顺序、验证和收尾
├── CLAUDE.md                    项目简报、关键入口和源文件归属
├── papers/<paper>/              论文仓库和投稿资源
├── code/
│   ├── README.md                组件、版本、环境、运行命令和检查方法
│   └── <component>/             项目自己的代码和测试
├── resources/                   接收的原始材料和输入来源
├── output/
│   ├── README.md                唯一的当前交付物索引
│   └── <artifact>/              成品、可编辑源文件、证据和复现步骤
└── .claude/
    ├── memory/
    │   ├── current-state.md     当前目标、已验证事实、阻塞项、下一步
    │   ├── decisions.md         带日期的决定与理由
    │   ├── glossary.md          术语、缩写和固定路径
    │   └── projects/<topic>.md  按需建立的专题笔记
    ├── daily/YYYY-MM-DD.md      每个实质任务追加一条
    ├── agent/CHANGELOG.md       工具、技能、工作规则变更
    └── templates/daily.md       每日记录格式
```

上面是**你的项目目录**。Memex 仓库自己的 `scripts/`、`tests/` 和 `.claude/skills/` 分别放框架代码、测试和可选插件。无需把框架复制到每个项目。

## 从零开始

在 Memex 根目录使用 Python 3.9 或更新版本运行

```sh
python3 scripts/init.py ../my-study --code --resources
python3 scripts/project.py --root ../my-study --check
```

目标必须是新目录或空目录。没有自管代码或原始材料时可以省略相应选项。初始化不建 Git 仓库，不修改登记表。新目录的 `.gitignore` 默认忽略工作内容，论文仓库和代码仓库各自管理。忽略规则无法保护已经跟踪或强制添加的文件。

打开 `../my-study`，填好[简报](templates/research/CLAUDE.md)和[当前状态](templates/research/.claude/memory/current-state.md)。如果已有项目，直接查看原有指引和文件，按需补缺，保留已有记忆的唯一位置。

## 一次实验如何落地

假设验证集应有三个样本，结果只覆盖两个。

1. 原始清单放 `resources/`。通用检查程序放 `code/audit/check.py`，测试随代码保存，运行方法写进 [code/README.md](templates/research/code/README.md)。其他仓库维护的代码只在简报记入口、版本和权限边界，保留在原处。
2. 把检查结果放 `output/coverage/`，在[输出索引](templates/research/output/README.md)登记文件、输入版本、生成脚本、复现命令、状态和核实日期。只用于一幅图的绘图脚本可放在该图旁边。
3. 论文在 `papers/<paper>/` 中编辑。只报告覆盖了 2/3，完整指标留空。独立论文在自己的项目下维护科学状态，避免混入同一目录下其他论文的结论。
4. 当天的日志追加这次核查和限制。缺失样本成为阻塞项时才改当前状态。评测口径改变时记录决策和理由。助手工具改变时更新 agent 变更记录。记忆里放结论和证据路径，原始数据、日志和成品留在所属位置。

## 复现与交接

```sh
python3 examples/demo.py
python3 -B -m unittest discover -s tests -v
python3 scripts/project.py --root ../my-study --current --latest
```

演示在临时目录里生成虚构输入，运行检查代码，写入并读回交接。普通查询只读。`--check` 检查入口和路径，结论仍需核对原件。`--entry` 从标准输入接收[任务对象](examples/entry.json)，输出 Markdown 草稿。把证据路径换成项目内的实际文件，核实后再追加到当天日志。

管理多个项目时可选用本机的 `projects/routes.json`。此模板使用 `collection` 布局，例如 `{"Study": {"root": "../my-study", "layout": "collection"}}`。已有 `standard` 项目继续使用 `README.md` 和 `memory/current.md`。从旧版升级时保留旧工作区，避免批量导入历史。
