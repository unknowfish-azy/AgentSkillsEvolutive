# 训练数据清单（MANIFEST）

> 本仓库**不存**视频、抽帧与模型权重。这里只记录它们在哪、是什么、训到什么程度、缺什么。
> 数据来源：`unknowfish-azy/NBA-CV-dataChanges`（2026-10-08 盘点）。

---

## 1. 数据集（Ultralytics 标准格式）

| 数据集 | 任务 | 类别 / 关键点 | 状态 |
| --- | --- | --- | --- |
| `court_v3` | 球场关键点 / 分割 | `court`，33 关键点 | 已训练 |
| `pose_subcoco` | 人体姿态估计 | `person`，17 点骨骼（`kpt_shape [17,3]`） | 已训练 |
| `ball_foot_player_v7` | 目标检测 | `ball` / `foot` / `player` | 已训练 |
| `rf_det_pk` | 球场 / 球员检测 | 类别待核实 | 已训练（RF-DETR） |
| `rf_6sets` | 附加检测 | 类别待核实 | 待核实 |
| `amen_seg` | 分割 | — | **缺失**（约 3 GiB） |
| `jabari_train/dataset_v1.zip` | 姿态 | — | **缺失**（约 318 MB） |

格式：`data.yaml` + `images/` + `labels/`，可直接被 Ultralytics 加载。

## 2. 场景弱标签

| 路径 | 内容 | 可信度 |
| --- | --- | --- |
| `metadata/scene-labels*/` | `*.jsonl`，Qwen3-VL 生成 | **未经人工审核，不可当金标** |
| `metadata/scene-labels-b1c/` | 同上，b1c 批次 | 同上 |

场景种子集共 **521 帧**（视觉模型逐帧复核，不是独立真人 ground truth）：

```text
game_wide 378 ｜ closeup 92 ｜ ad_graphic 19 ｜ other 17 ｜ replay 13 ｜ transition 2
切分：train 361 / val 79 / test 81
```

## 3. 已训练权重与指标

| 权重 | 任务 | 训练配置 | 指标 |
| --- | --- | --- | --- |
| `court_best.pt` | 球场关键点 | — | 见 `summary_court_v8s_seg.json` |
| `best.pt` / `runs/court_v8s_seg/weights/best.pt` | 球场分割 v8s | — | 见 `runs/court_v8s_seg/results.csv` |
| `rfpk-rtrain-r1i` | RF-DETR 检测 | `ml.g5.xlarge` / A10G，25/25 epochs | val `mAP50 ≈ 1.0`、`mAP50:95 ≈ 0.94` |
| `nbaws-pose-s-r3b` | YOLO11s-pose | `ml.g6.xlarge` / L4，40/40 epochs | val `Pose mAP50 ≈ 0.856`、`Box mAP50 ≈ 0.935` |
| `omni_lora_v5` / `omni_lora_v7_commentary` | Qwen2.5-Omni LoRA | — | 见 `train_summary.json` |

合计 65 epochs，均在 07:30 前完成。

## 4. 大模型

`qwen25_omni_7b/`：Qwen2.5-Omni-7B 分片 `00001 / 00004 / 00005-of-00005`（11.5 GiB）。

**缺 `00002`、`00003`**（约 9.2 GiB），可从 HuggingFace 重下。

## 5. 已知缺失

| 资产 | 大小 | 恢复方式 |
| --- | --- | --- |
| Qwen2.5-Omni-7B 分片 00002/00003 | 约 9.2 GiB | HuggingFace 重下 |
| `amen_seg` 数据集 | 约 3 GiB | 需重新标注 |
| `jabari_train/dataset_v1.zip` | 约 318 MB | 需重新导出 |
| 球场标注桶 `nba-court-annotations-766815611718` | 约 25.8 GiB（69,887 帧抽帧） | 从 `cctv_full.mp4` 重新抽帧 |
| RF-DETR 最终训练产出 `_train_out/` | — | 需重训 |

## 6. 数据量总览

| 目录 | 内容 | 大小 |
| --- | --- | --- |
| `models/` | YOLO 权重 + LoRA + Qwen 基础模型（部分） | 11.95 GiB |
| `data/datasets/` | YOLO 格式数据集 + Roboflow 原始包 | 约 11.75 GiB |
| `data/frames/` | 抽帧（0201 / mixed / zchhf） | 约 3.71 GiB |
| `data/media/` | 赛事视频 | 约 41.86 GiB |
| `data/segments/` | 视频分段 | 约 2.52 GiB |
| `metadata/` | 训练代码 + 场景弱标签 + manifests | 0.31 GiB |

合计约 **68 GiB**。AWS 账户已于 2026-10-08 关闭，以上为本地已收集数据的最终整合。

## 7. 本仓库内的可公开样本

| 路径 | 内容 |
| --- | --- |
| `data/annotations/申京标注.tsv` | 单人跟踪框，字段 `frame / x1 / y1 / x2 / y2 / reason` |
| `data/annotations/camera_scene_annotation_template.csv` | 场景分类标注模板（14 列） |
| `data/annotations/pose17_gated.json` | 过门禁的 pose17 样本 |
| `data/labels/player_profile_manifest.json` | 球员档案清单 |

## 8. 数据纪律

- 场景弱标签不可当金标；人工抽检记录才算确证。
- 切分变更必须记录，并说明对已训练权重的影响。
- 权重不入库；用本文件的路径 + 指标 + 配置让下次可重训。
- 原始视频、帧、标注只读。