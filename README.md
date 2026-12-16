# AgentSkillsEvolutive

> 一个**持续进化**的 Agent Skills 仓库。主干只放目录与契约，每个技能在自己的分支上迭代、叠加、留痕。

本仓库不是一堆脚本的堆放处，而是一份**可被机器读取的技能目录**：任何 Agent / 模型进入后，先读这份 README 和 `skills.json`，按「输入格式 → 技能 → 分支 → SKILL.md」四步找到该用的工具，再按契约执行。

---

## 30 秒上手

| 步骤 | 动作 | 落点 |
| --- | --- | --- |
| 1 | 读本 README 的「技能目录」 | 本文件 |
| 2 | 读 `skills.json` 取机器可读元数据 | `skills.json` |
| 3 | 按输入格式选定一个技能 | 见下方决策表 |
| 4 | 切到该技能分支，读它的 `SKILL.md` | `skill/<name>` 分支 |
| 5 | 按 `SKILL.md` 的命令执行，按契约交付 | 分支内 `scripts/` 或根目录、`references/` |

一句话：**主干给目录，分支给工具，`SKILL.md` 给做法。**

---

## 技能目录（Catalog）

| # | 技能 | 一句话作用 | 吃进去 | 吐出来 | 分支 | 入口 | 状态 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `demo-video-director` | 把真实页面录屏剪成带红框箭头、鼠标轨迹、点击环、章节卡、配音与烧录字幕的展示片 | `storyboard.json` + 录屏 webm / 静帧 + 旁白 | 1920x1080 / 30fps MP4 + `render-report.json` | `skill/demo-video-director` | `scripts/composite.py` | v1.0.0 稳定 |
| 2 | `nba-cv-pipeline` | NBA 比赛视频的证据链：骨骼/身份/在场证据 → 数据审计 → 训练派发 → 训练监督哨兵 | 比赛视频 / 标注 JSON / 训练脚本 | `evidence.jsonl`、`trajectories.json`、`presence.jsonl`、训练任务、监督报告 | `skill/nba-cv-pipeline` | `run_cv_tools.py` | v1.1.0 稳定 |

> 每个技能的详细摘要卡在 `skills/<name>/README.md`，机器可读字段在 `skills/<name>/skill.json`。

---

## 按输入格式选技能

| 你手上的东西 | 该用哪个 | 为什么 |
| --- | --- | --- |
| 一份分镜 JSON，想产出带标注的成片 | `demo-video-director` | 它把分镜/旁白/标注当唯一事实来源，用 ffmpeg 确定性渲染，不靠手剪 |
| 一段产品页面录屏，想加红框、箭头、点击环、字幕 | `demo-video-director` | 录制事件 + 合成器一起完成，标注可复现、可改版 |
| NBA 比赛视频，要做人物/号码/在场证据 | `nba-cv-pipeline` | 有身份证据分级、unknown 优先、复核队列 |
| 一批 LabelMe / pose17 / tracks 标注，要规范化与门禁 | `nba-cv-pipeline` | 骨骼 schema `nba.pose17.v2`、速度门禁、断档感知 |
| 要批量提交训练脚本到本地 / 4090 / AWS | `nba-cv-pipeline` | 训练派发服务，local / aws-batch / sagemaker 三种后端 |
| 训练跑起来了，要第三方模型逐行审查 | `nba-cv-pipeline` | 监督哨兵输出 pass / suspicious / fail / unverifiable |
| 纯素材剪辑、短视频混剪、字幕搬运 | 都不合适 | 现有技能不做纯素材剪辑，`demo-video-director` 明确排除 |

选不出来时：先看 `skills.json` 里每个技能的 `input_formats` 与 `output_formats`，格式对不上就不要硬套。

---

## 仓库结构

```text
AgentSkillsEvolutive/
├── README.md                  # 本文件：总目录 + 选择逻辑（Agent 先读这里）
├── skills.json                # 机器可读目录：name / branch / formats / entrypoint / requires
├── docs/
│   ├── ADOPTION.md            # 给 Agent / 模型的调用契约（怎么读、怎么调、怎么交）
│   └── EVOLUTION.md           # 分支进化协议：什么时候开分支、怎么叠加、怎么回主干
└── skills/
    ├── demo-video-director/   # 摘要卡 + skill.json（完整代码在同名分支）
    │   ├── README.md
    │   └── skill.json
    └── nba-cv-pipeline/
        ├── README.md
        └── skill.json
```

技能分支内部结构（以各分支 `SKILL.md` 为准；脚本放 `scripts/` 或根目录均可）：

```text
skills/<name>/
├── SKILL.md            # 做法：什么时候用、命令、参数、坑
├── README.md           # 这个技能是什么、能力边界、进化记录
├── CHANGELOG.md        # 版本与迁移
├── scripts/ 或 *.py    # 可执行脚本（入口见 SKILL.md）
├── references/         # 背景文档、案例拆解、规范
├── assets/             # 模板、示例输入
├── data/               # 训练数据清单与可公开样本（大文件只留指针）
├── modules/            # 子模块（如训练服务、C# 组件）
└── tests/              # 自检（有则写）
```

---

## 分支与进化

主干 `main` 是**目录与契约**，不是开发现场。技能在各自分支上演进：

| 分支 | 内容 | 进化方式 |
| --- | --- | --- |
| `main` | 目录、`skills.json`、文档、各技能摘要卡 | 只登记与合并，不放实验代码 |
| `skill/demo-video-director` | 视频剪辑技能完整包 | 每次迭代加一条 CHANGELOG，改 `SKILL.md` 后同步版本号 |
| `skill/nba-cv-pipeline` | NBA CV 综合技能完整包 | 同上；新增模块先加 `references/` 说明再加代码 |

进化规则（详见 `docs/EVOLUTION.md`）：

1. **一个技能一条分支**，不跨技能混提。
2. **叠加不覆盖**：新能力以新增脚本 / 新增参数进入，旧参数保持可用，弃用要显式标注。
3. **版本号跟着行为走**：改命令行为 → minor；修文档与默认值 → patch；破坏性改动 → major 并在 CHANGELOG 写迁移。
4. **成熟后回主干**：分支稳定后，把摘要卡与 `skills.json` 的版本、入口同步到 `main`。
5. **每个分支必须有自己的 README**，说清这个技能干什么、边界在哪、怎么跑。

---

## 新增一个技能

1. 在 `skills/<name>/` 放 `README.md` 与 `skill.json`（字段照抄现有两个）。
2. 开分支 `skill/<name>`，放 `SKILL.md` + 脚本 + `references/`。
3. 在 `main` 的「技能目录」表与 `skills.json` 里登记，版本从 `v0.1.0` 起。
4. 分支 README 写清「不适用场景」——边界比能力更能防止误用。

---

## 通用契约

所有技能共享四条硬约束，写进各自的 `SKILL.md`：

- **unknown 优先**：证据不足就输出 `unknown` / `unverifiable`，不猜、不补、不四舍五入。
- **证据可追溯**：每条结论带来源（视频 SHA、帧号、时间戳、模型、置信度），分数不得写成校准概率。
- **不覆盖原始资产**：原始视频、帧、标注、权重只读；新产物写独立运行目录。
- **演示不等于真实**：演示数据、模拟帧、未接真机的部分，必须在画面或报告里保留标识。

---

## 快速开始（本地）

```bash
git clone https://github.com/unknowfish-azy/AgentSkillsEvolutive.git
cd AgentSkillsEvolutive
cat skills.json                      # 先看目录
git fetch origin skill/nba-cv-pipeline:skill/nba-cv-pipeline
git checkout skill/nba-cv-pipeline
cat skills/nba-cv-pipeline/SKILL.md  # 再看得法
```

只想用视频剪辑技能：

```bash
git clone -b skill/demo-video-director --single-branch \
  https://github.com/unknowfish-azy/AgentSkillsEvolutive.git
```