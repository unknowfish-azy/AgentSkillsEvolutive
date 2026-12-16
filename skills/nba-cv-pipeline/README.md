# nba-cv-pipeline

> 分支：`skill/nba-cv-pipeline` ｜ 版本：v1.1.0 ｜ 状态：stable

NBA 比赛视频的证据链，四个模块串成一条线：

```text
比赛视频 / 帧目录
   └─ ① 视觉证据  → evidence.jsonl / trajectories.json / presence.jsonl / review_queue.jsonl
          └─ ② 数据审计 → PASS / WARN / BLOCK / UNVERIFIABLE
                └─ ③ 训练派发 → job_id → 指标与产物清单
                      └─ ④ 训练监督 → pass / suspicious / fail / unverifiable
```

## 四个模块

| 模块 | 来源仓库 | 干什么 | 入口 |
| --- | --- | --- | --- |
| ① 视觉证据 | `NBAcv-py-tools` | 骨骼 pose17 规范化与速度门禁、球衣号码 OCR、外观候选、身份证据分级、在场状态 | `scripts/run_cv_tools.py`、`scripts/video_identity_pipeline.py` |
| ② 数据审计 | `NBAcv-supersion-sentry` | 轨迹质量、球场几何过滤、投篮事件状态机、名单/赛程哨兵 | `scripts/nba_data_guard.py`、`scripts/basketball_track_guard.py`、`scripts/shot_event_fsm.py` |
| ③ 训练派发 | `NBA-ASSIST` | 本地 / 4090 / AWS Batch / SageMaker 提交训练脚本，任务状态与产物下载 | `modules/nba-assist/` |
| ④ 训练监督 | `NBAcv-supersion-sentry` | 训练程序每输出一行，第二个视觉模型独立审查，产出报告与可疑证据 | `modules/sentry/` |

## 什么时候用

- 要从比赛视频里抽人物轨迹、球衣号码、在场/换人证据，交给人工复核。
- 有一批 LabelMe / pose17 / tracks 标注，要规范化并做速度与断档门禁。
- 要把训练脚本批量提交到本地或云端，并拿到结构化指标。
- 训练过程需要第三方模型逐行审查，避免"假成功"。

## 什么时候不要用

- 非篮球视频的身份结论（几何与证据分级都按篮球场校准）。
- 想用模型分数直接当概率或准确率。
- 想做纯剪辑、纯转码、纯字幕。

## 输入 / 输出

| | 内容 |
| --- | --- |
| 输入 | 比赛视频、帧目录、LabelMe/pose17/tracks JSON、训练脚本、roster/赛程 |
| 输出 | `evidence.jsonl`、`trajectories.json`、`presence.jsonl`、`review_queue.jsonl`、`run_manifest.json`、训练 job、`supervision-*.md` |

## 最小调用

```bash
# 骨骼规范化 + 门禁
python scripts/run_cv_tools.py skeleton <input> <output.json> --format auto --fps 2.5 --max-speed 900 --max-gap 2

# 视频身份证据
python scripts/video_identity_pipeline.py --video game.mp4 --model players.pt --out runs/game01 --fps 5 --ocr

# 训练派发
python -m nba_assist.portable train --game-id experiment-001 --script workspace/train.py \
  --workdir workspace --output-dir workspace/runs/experiment-001 --root workspace

# 训练监督
sentry-hardener.cmd run python train.py --your-args
```

## 关键约束

- 身份证据四级：`human_confirmed` / `ai_confirmed_spot_checked` / `provisional` / `unknown`；球衣颜色、鞋色、体型只是候选。
- `evidence_score` 不是校准概率，禁止写成准确率。
- 连续未检测不能证明已下场，只有明确换人事件才确认。
- 监督哨兵的 `unverifiable` 不算通过，退出码 4。
- 原始视频、帧、标注、权重只读，产物写独立运行目录。

完整说明见分支内 `SKILL.md`，数据来源与训练数据清单见 `data/MANIFEST.md`。