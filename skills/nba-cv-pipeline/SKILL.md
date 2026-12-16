---
name: nba-cv-pipeline
description: 从 NBA 比赛视频抽取可追溯的人物/骨骼/在场证据，做标注与轨迹审计，派发训练任务并用第二个模型监督训练过程。当任务涉及 NBA 视频人物识别、球衣号码 OCR、pose17/LabelMe 规范化、标注质检、训练脚本批量提交或训练过程审查时使用。不用于非篮球视频的身份结论，也不用于纯剪辑。
---

# NBA CV Pipeline

> 版本 v1.1.0 ｜ 分支 `skill/nba-cv-pipeline` ｜ 定位与边界见同目录 `README.md`

一条从比赛视频到训练监督的证据链。四个模块可以单独用，也可以串起来：

```text
比赛视频 / 帧目录
   └─ ① 视觉证据  → evidence.jsonl / trajectories.json / presence.jsonl / review_queue.jsonl
          └─ ② 数据审计 → PASS / WARN / BLOCK / UNVERIFIABLE
                └─ ③ 训练派发 → job_id → 指标与产物清单
                      └─ ④ 训练监督 → pass / suspicious / fail / unverifiable
```

**unknown 优先**是这条链的底色：证据不足就输出 `unknown` / `unverifiable`，不猜、不补、不把模型分数写成概率。

---

## 1. 什么时候用

- 要从比赛视频抽人物轨迹、球衣号码、外观候选、在场/换人证据，交人工复核。
- 有一批 LabelMe / pose17 / tracks 标注，要规范化并做速度与断档门禁。
- 要把训练脚本批量提交到本地、4090 或 AWS，并拿结构化指标。
- 训练过程需要第三方视觉模型逐行审查，避免"假成功"。

## 什么时候不要用

- 非篮球视频的身份结论（几何与证据分级按篮球场校准）。
- 想把 `evidence_score` 当准确率或校准概率。
- 纯剪辑、转码、字幕（用 `demo-video-director`）。

---

## 2. 目录

```text
skills/nba-cv-pipeline/
├── SKILL.md                 # 本文件
├── README.md                # 定位、模块、边界、进化记录
├── CHANGELOG.md
├── pyproject.toml           # nba-cv-tools 包定义（v0.3.2）
├── LICENSE                  # MIT
├── run_cv_tools.py          # ① 主入口：skeleton / identity
├── skeleton_labeler.py      # ① LabelMe/pose17/tracks 规范化 + 时序门禁
├── player_identity_cv.py    # ① 身份解析（IdentityResolver）
├── identity_evidence.py     # ① 身份证据分级
├── video_identity_pipeline.py # ① 视频 → 轨迹 + OCR + 证据
├── build_appearance_gallery.py # ① 外观候选图集（人工复核用）
├── nba_data_guard.py        # ② 名单/赛程哨兵
├── basketball_track_guard.py # ② 轨迹质量门禁
├── court_geometry.py        # ② 球场几何过滤
├── shot_event_fsm.py        # ② 投篮事件状态机
├── nba_cv_version.py        # 版本单一来源
├── tests/                   # 92 项 unittest（90 项无需额外依赖）
├── modules/
│   ├── nba-assist/          # ③ 训练派发服务（Python 包 + Web + Docker）
│   ├── sentry/              # ④ C# 训练监督哨兵
│   └── durant-seg/          # 项目专属：杜兰特分割训练与验收（路径写死，仅参考）
├── references/              # 证据分级、数据指南、门禁契约、设计文档
└── data/                    # 训练数据清单 + 可公开标注样本
```

---

## 3. 依赖

| 场景 | 需要 |
| --- | --- |
| 骨骼/身份（纯 JSON） | Python 3.10+，无第三方依赖 |
| 视频管线 | `numpy`、`opencv-python`、`ultralytics`、`ffmpeg`/`ffprobe` |
| OCR | `easyocr`（`pip install .[ocr]`） |
| 测试 | 无（unittest）；视频相关测试需 `numpy`、`cv2` |
| 训练派发 | Python 3.10+；AWS 后端需 `boto3` |
| 训练监督 | .NET 8 SDK |

```bash
cd skills/nba-cv-pipeline
pip install -e .                 # 纯 JSON 能力
pip install -e ".[video,ocr]"    # 视频 + OCR
python -m unittest discover -s tests -p "test_*.py"
```

自检基线（2026-12-16 实测）：`92` 项测试，`90` 项通过；余下 2 项仅因缺 `numpy` / `cv2` 报错。`python run_cv_tools.py --version` 输出 `0.3.2`。

---

## 4. 模块①：视觉证据

### 4.1 骨骼规范化与门禁

```bash
python run_cv_tools.py skeleton <输入> <输出.json> \
  --format auto --fps 2.5 --max-speed 900 --max-gap 2
```

- `<输入>` 可以是单个 JSON、一个目录（递归 `*.json`）、或 `--format` 指定 `labelme` / `pose17` / `tracks`。
- `--max-speed` 需要时间戳；没有时间戳时该门禁自动跳过，不会伪造。
- 目录模式必须给稳定轨迹：`--track-map`，或 `--group-id-is-track`。
- 没有稳定 `track_id` / `group_id` / 映射时输出 `NOT_RUN`，**不会用文件序号伪造轨迹**。
- `--suggest-speed` 只报告建议阈值（P99 × 1.2），不改门槛。
- 输出 schema `nba.pose17.v2`（v0.3.2 实测），逐文件保留 `status` 与错误定位。

### 4.2 身份解析

```bash
python run_cv_tools.py identity tracks.jsonl roster.json identity.json \
  --min-confidence .8 --gallery appearance/
```

轨迹观察应包含 `timestamp`、`track_id`、`team_score`、`jersey_score`。输出 schema `nba.identity.v1`，保留平铺字段、`resolution` 与原始 `input`。

证据分级（`references/evidence-grading.md` 有完整定义）：

| 级别 | 含义 |
| --- | --- |
| `human_confirmed` | 具名真人 + `evidence_id` + 作用域 + 有效期齐全 |
| `ai_confirmed_spot_checked` | AI 只给候选，必须有真人抽检记录 |
| `provisional` | 号码/球队等机器证据达阈值，仍进复核 |
| `unknown` | 证据不足、冲突、镜头切换、轨迹断裂、确证过期 |

球衣颜色、鞋色、体型比例**只是候选特征**。鞋色是 bbox proxy，不能单独命名球员。

### 4.3 视频管线

```bash
python video_identity_pipeline.py --video game.mp4 --model players.pt \
  --out runs/game01 --fps 5 --ocr --roster roster.json
```

- 默认每秒 5 帧，**不代表逐原视频帧分析**。
- 也支持 `--frames-dir`；`--ffmpeg` 可指定二进制（默认 `E:/ffmpeg/bin/ffmpeg.exe`，换机器要改）。
- 运行目录产出：`evidence.jsonl`、`trajectories.json`、`presence.jsonl`、`review_queue.jsonl`、`run_manifest.json`。

`presence` 四态：`visible`、`off_screen_or_occluded`、`confirmed_substituted_out`、`unknown`。连续未检测**不能**证明已下场。

### 4.4 外观图集

```bash
python build_appearance_gallery.py --evidence runs/game01/evidence.jsonl --out gallery/
```

给人工复核用，不产生身份结论。

---

## 5. 模块②：数据审计

```bash
# 轨迹质量门禁（库函数）
from basketball_track_guard import audit_track
audit_track(rows, max_speed_px_s=1200, max_gap_s=0.5)

# 名单/赛程哨兵（CLI）
python nba_data_guard.py --players players.json --schedule schedule.json \
  --out report.json --expected-teams HOU,DAL
```

- `audit_track` 标记 `unverified_or_interpolated_point`、超速、断档。
- `nba_data_guard` 状态四档：`PASS` / `WARN` / `BLOCK` / `UNVERIFIABLE`。
- `court_geometry` 提供 `point_in_polygon` / `footpoint_in_polygon` / `filter_detections_by_court`，框格式 `[x,y,w,h]`。
- `shot_event_fsm` 是保守投篮状态机，缺球/缺篮筐坐标直接 `unknown`，时间戳非递增也 `unknown`。

---

## 6. 模块③：训练派发（modules/nba-assist）

```bash
cd modules/nba-assist
python -m nba_assist.portable train \
  --game-id experiment-001 --script workspace/train.py \
  --workdir workspace --output-dir workspace/runs/experiment-001 --root workspace

python -m nba_assist.portable train-status --root workspace --job-id JOB_ID
python -m nba_assist.portable train-stop   --root workspace --job-id JOB_ID
```

HTTP 方式（带嵌套参数时更稳）：

```bash
python -m nba_assist.server --allowed-root /workspace --port 8768
# POST /api/training  → job_id
# GET  /api/training  → 任务列表与日志尾部
# GET  /api/training/{job_id} → 退出码、指标、产物清单
```

要点：

- 脚本、工作目录、输出目录必须在 `--allowed-root` 下；新任务输出目录须为空。
- `args` 是参数数组，不是整条 shell 命令；路径检查与禁用 shell **不是脚本沙箱**。
- 状态 `queued/running/completed/failed/stopped/timed_out`，只有退出码 0 才算 `completed`。
- 后端：`local` / `aws-batch` / `sagemaker`（后两者需 `LOCAL-AWS.md` 的队列与镜像配置）。
- 没有跨推理/训练的统一 GPU 调度器，提交前先看任务列表。

---

## 7. 模块④：训练监督（modules/sentry）

训练程序每输出一行 JSON（至少含 `frame` 与 `answer`），哨兵向第二个视觉模型发独立审查请求。

```bash
cd modules/sentry
powershell -ExecutionPolicy Bypass -File ./build-cs.ps1

export ZHIPU_SUPERVISOR_ENDPOINT='https://open.bigmodel.cn/api/paas/v4/chat/completions'
export ZHIPU_SUPERVISOR_MODEL='glm-4v-flash'
./sentry-hardener.cmd run python train.py --your-args
```

- 监督模型只能返回 `pass` / `suspicious` / `fail`；网络错误、空响应、非法 JSON 记 `unverifiable`，**不默认为通过**。
- 退出码：`0` 全通过，`2` 有可疑/失败，`4` 至少一条不可验证，`3` 配置或参数错误。
- 报告写 `reports/supervision-<UTC>.md`，可疑证据写同目录 JSONL；key 不进报告与日志。
- 训练输出协议：

```json
{"frame":"frame-001","answer":"模型答案","image":"E:\\frames\\001.jpg"}
```

---

## 8. 数据与标注

`data/` 只放**清单 + 可公开小样本**，大文件（视频、抽帧、权重）留在源仓库：

| 路径 | 内容 |
| --- | --- |
| `data/MANIFEST.md` | 数据集、权重、指标、已知缺失的完整清单 |
| `data/annotations/申京标注.tsv` | 单人跟踪框样本（frame/x1/y1/x2/y2/reason） |
| `data/annotations/camera_scene_annotation_template.csv` | 场景分类标注模板 |
| `data/annotations/pose17_gated.json` | 过了门禁的 pose17 样本 |
| `data/labels/player_profile_manifest.json` | 球员档案清单 |

数据纪律：

- 场景弱标签（Qwen3-VL 生成）**未经人工审核，不可当金标**。
- 521 帧场景种子集是视觉模型逐帧复核结果，不是独立真人 ground truth。
- 数据变更要记录：新增/剔除、切分是否变化、是否影响已训练权重。

---

## 9. 输出契约

给上层（ZCode / 人工复核 / 训练管线）的 JSON 必须带：

```text
source, video_sha256, frame, timestamp_s, track_id, evidence, confidence, status
```

- 所有未校准分数命名 `evidence_score`，不得写成概率。
- `review_queue.jsonl` 是**待办**，不是"已通过"。
- 原始视频、帧、标注、模型权重不覆盖；每次运行写独立目录。

---

## 10. 常见坑

| 现象 | 处理 |
| --- | --- |
| `skeleton` 输出 `NOT_RUN` | 缺稳定 `track_id`/`group_id` 或 `--track-map`；补映射，不要伪造 |
| 速度门禁没生效 | 输入缺 `timestamp`；补时间戳或用 `--fps` 换算 |
| 身份全是 `unknown` | 号码/球队分数低于 `--min-confidence`，或多帧不连续 |
| `cv2` / `numpy` 缺失 | 视频能力需 `pip install -e ".[video]"` |
| `--ffmpeg` 找不到 | 默认 `E:/ffmpeg/bin/ffmpeg.exe`，换机器显式传 `--ffmpeg` |
| 哨兵退出码 4 | 有 `unverifiable`，不是通过；查网络与模型响应 |
| 训练任务一直 `running` | 主机重启可能残留状态，核实后重新提交 |
| `evaluate_acceptance` / `train_full` 路径错 | 这两个脚本写死 `E:\杜兰特人物标注`，仅作模板参考 |

---

## 11. 移植到新机器

1. 改 `video_identity_pipeline.py` 的 `--ffmpeg` 默认值，或每次显式传参。
2. `modules/durant-seg/` 两个脚本的 `ROOT` 改成你的数据根目录。
3. 权重与数据集按 `data/MANIFEST.md` 的指针取回，不要提交进仓库。
4. 跑一次 `python -m unittest discover -s tests`，确认 90 项基础测试通过（视频测试需 `numpy`/`cv2`）。