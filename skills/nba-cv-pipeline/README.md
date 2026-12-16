# nba-cv-pipeline

> 分支：`skill/nba-cv-pipeline` ｜ 版本：v1.1.0 ｜ 状态：stable ｜ 更新：2026-12-16
> 来源：`NBA-CV-dataChanges` + `NBAcv-py-tools` + `NBAcv-supersion-sentry` + `NBA-ASSIST`

NBA 比赛视频的证据链。四个模块串成一条线，可单独用，也可组合：

```text
比赛视频 / 帧目录
   └─ ① 视觉证据  → evidence.jsonl / trajectories.json / presence.jsonl / review_queue.jsonl
          └─ ② 数据审计 → PASS / WARN / BLOCK / UNVERIFIABLE
                └─ ③ 训练派发 → job_id → 指标与产物清单
                      └─ ④ 训练监督 → pass / suspicious / fail / unverifiable
```

---

## 四个模块

| 模块 | 来源仓库 | 干什么 | 入口 |
| --- | --- | --- | --- |
| ① 视觉证据 | `NBAcv-py-tools` | 骨骼 pose17 规范化与速度门禁、球衣号码 OCR、外观候选、身份证据分级、在场状态 | `run_cv_tools.py`、`video_identity_pipeline.py` |
| ② 数据审计 | `NBAcv-supersion-sentry` | 轨迹质量、球场几何过滤、投篮事件状态机、名单/赛程哨兵 | `nba_data_guard.py`、`basketball_track_guard.py`、`shot_event_fsm.py` |
| ③ 训练派发 | `NBA-ASSIST` | 本地 / 4090 / AWS Batch / SageMaker 提交训练脚本，任务状态与产物下载 | `modules/nba-assist/` |
| ④ 训练监督 | `NBAcv-supersion-sentry` | 训练程序每输出一行，第二个视觉模型独立审查，产出报告与可疑证据 | `modules/sentry/` |

---

## 能力边界

| 能做 | 不做 |
| --- | --- |
| 从视频抽轨迹、号码、外观候选、在场证据 | 凭外貌臆测姓名 |
| 标注规范化 + 速度/断档门禁 | 把模型分数当校准概率 |
| 身份证据分级 + 复核队列 | 无真人抽检就标 `confirmed` |
| 训练脚本本地/云端派发 | 自动调超参、自动重训 |
| 训练过程逐行第三方审查 | 把 `unverifiable` 当通过 |
| 非篮球视频的身份结论 | 几何与证据分级按篮球场校准，换域需重校准 |

---

## 快速开始

```bash
# 纯 JSON 能力（无第三方依赖）
pip install -e .
python run_cv_tools.py skeleton <输入> out.json --format auto --fps 2.5 --max-speed 900 --max-gap 2
python run_cv_tools.py identity tracks.jsonl roster.json identity.json --min-confidence .8

# 视频能力
pip install -e ".[video,ocr]"
python video_identity_pipeline.py --video game.mp4 --model players.pt --out runs/game01 --fps 5 --ocr

# 训练派发
python -m nba_assist.portable train --game-id exp-001 --script workspace/train.py \
  --workdir workspace --output-dir workspace/runs/exp-001 --root workspace

# 训练监督
./modules/sentry/sentry-hardener.cmd run python train.py --your-args
```

自检：

```bash
python -m unittest discover -s tests -p "test_*.py"
# 92 项；90 项无额外依赖即可通过，视频相关 2 项需 numpy + opencv
```

---

## 关键约束

- 身份证据四级：`human_confirmed` / `ai_confirmed_spot_checked` / `provisional` / `unknown`。
- 球衣颜色、鞋色、体型只是候选；鞋色是 bbox proxy，不能单独命名球员。
- 连续未检测不能证明已下场，只有明确换人事件才确认。
- `evidence_score` 不是校准概率，禁止写成准确率。
- 场景弱标签（Qwen3-VL 生成）未经人工审核，不可当金标。
- 监督哨兵 `unverifiable` 不算通过，退出码 4。
- 原始视频、帧、标注、权重只读，产物写独立运行目录。

---

## 目录

```text
skills/nba-cv-pipeline/
├── SKILL.md                  # 做法：四模块命令、参数、输出契约、坑
├── README.md                 # 本文件
├── CHANGELOG.md
├── pyproject.toml / LICENSE  # nba-cv-tools v0.3.2（MIT）
├── *.py                      # ① ② 两个模块的脚本
├── tests/                    # 92 项 unittest
├── modules/
│   ├── nba-assist/           # ③ 训练派发服务
│   ├── sentry/               # ④ C# 监督哨兵
│   └── durant-seg/           # 项目专属：杜兰特分割训练与验收（仅模板）
├── references/               # 证据分级、数据指南、门禁契约、设计文档
└── data/                     # 训练数据清单 + 可公开标注样本
```

---

## 数据

`data/MANIFEST.md` 是完整清单：数据集、权重、训练指标、已知缺失、来源仓库。原则：

- 仓库只放**清单 + 可公开小样本**。
- 大文件（视频、抽帧、权重）用指针 + 来源仓库引用，不入库。
- 数据变更必须记录：新增/剔除、切分变化、对已训练权重的影响。

---

## 进化记录

| 日期 | 版本 | 变更 | 原因 |
| --- | --- | --- | --- |
| 2026-12-16 | v1.1.0 | 四仓库合并为单一技能：① 视觉证据（v032 完整源码）② 数据审计 ③ 训练派发 ④ 训练监督 | 原本四个仓库各管一段，调用方要自己拼链路；合并后一条 SKILL.md 可走完 |
| 2026-12-16 | v1.0.0 | 首次入库：脚本 + 测试 + 数据清单 + 参考文档 | 把 `E:\Skills` 下的四个仓库沉淀成可复用技能 |

下一版候选（未实现，仅登记）：
- 把 ① ② 的输出直接对接 ③ 的数据清单，自动生成 `data.yaml`
- 监督哨兵支持多模型投票（当前单模型）
- `presence` 增加换人事件的显式输入接口

---

## 来源与许可

| 来源仓库 | 用途 | 许可 |
| --- | --- | --- |
| `unknowfish-azy/NBAcv-py-tools` | ① 视觉证据（v0.3.2，MIT） | MIT |
| `unknowfish-azy/NBAcv-supersion-sentry` | ② 数据审计 + ④ 训练监督 | 未见许可声明，按原始仓库为准 |
| `unknowfish-azy/NBA-ASSIST` | ③ 训练派发 | 未见许可声明，按原始仓库为准 |
| `unknowfish-azy/NBA-CV-dataChanges` | 数据清单、标注样本、指标 | 未见许可声明，按原始仓库为准 |

逐文件映射见 `references/provenance.md`。二次分发前请确认后三个仓库的许可。

`LICENSE`（MIT，版权归 NBA CV Tools contributors）只覆盖 `NBAcv-py-tools` 新写的工具代码，**不包括**视频、模型权重、第三方依赖、源对话记录与标注数据；这些资产按各自来源与约定单独处理。