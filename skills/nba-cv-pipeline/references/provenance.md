# PROVENANCE — 文件来源映射

本技能由四个仓库整合而成。下表记录每个文件来自哪里、做了什么改动，便于回溯与二次同步。

---

## 来源仓库

| 仓库 | 角色 | 版本 / 提交 |
| --- | --- | --- |
| `unknowfish-azy/NBAcv-py-tools` | ① 视觉证据 | `nba-cv-tools-source-v032.zip`（v0.3.2） |
| `unknowfish-azy/NBAcv-supersion-sentry` | ② 数据审计 + ④ 训练监督 | 默认分支 |
| `unknowfish-azy/NBA-ASSIST` | ③ 训练派发 | `nba-assist-training.zip` |
| `unknowfish-azy/NBA-CV-dataChanges` | 数据清单、标注样本、指标 | 默认分支 |

---

## 逐文件映射

### 根目录脚本（① 视觉证据）

| 本仓库 | 来源 | 改动 |
| --- | --- | --- |
| `run_cv_tools.py` | `NBAcv-py-tools/nba-cv-tools-source-v032.zip` | 无（v032 完整版，非仓库根目录的裁剪版） |
| `skeleton_labeler.py` | 同上 | 无 |
| `player_identity_cv.py` | 同上 | 无 |
| `identity_evidence.py` | 同上 | 无 |
| `video_identity_pipeline.py` | 同上 | 无（`--ffmpeg` 默认值仍为 `E:/ffmpeg/bin/ffmpeg.exe`） |
| `build_appearance_gallery.py` | 同上 | 无 |
| `nba_cv_version.py` | 同上 | 无（`0.3.2`） |
| `pyproject.toml` | 同上 | 无 |
| `LICENSE` | 同上 | 无（MIT） |

### 根目录脚本（② 数据审计）

| 本仓库 | 来源 | 改动 |
| --- | --- | --- |
| `nba_data_guard.py` | `NBAcv-supersion-sentry/` | 无 |
| `basketball_track_guard.py` | 同上 | 无 |
| `court_geometry.py` | 同上 | 无 |
| `shot_event_fsm.py` | 同上 | 无 |

### tests/

| 本仓库 | 来源 |
| --- | --- |
| `test_cli_e2e.py`、`test_identity_evidence.py`、`test_pipeline_regressions.py`、`test_player_identity_cv.py`、`test_review_regressions.py`、`test_skeleton_labeler.py`、`test_v031_contracts.py`、`test_v032_contracts.py`、`test_video_features.py` | `nba-cv-tools-source-v032.zip` |
| `test_basketball_pipeline.py`、`test_nba_data_guard.py` | `NBAcv-supersion-sentry/` |

### modules/

| 本仓库 | 来源 | 说明 |
| --- | --- | --- |
| `modules/nba-assist/` | `NBA-ASSIST/nba-assist-training.zip` | 整包解出，未改动 |
| `modules/sentry/src/*.cs` | `NBAcv-supersion-sentry/src/` | 原样 |
| `modules/sentry/build-cs.ps1`、`sentry-hardener.cmd`、`run.ps1`、`mock-supervisor.py` | `NBAcv-supersion-sentry/` | 原样 |
| `modules/durant-seg/train_full.py`、`evaluate_acceptance.py` | `NBAcv-supersion-sentry/` | 原样；`ROOT` 写死 `E:\杜兰特人物标注`，仅作模板 |

### references/

| 本仓库 | 来源 | 说明 |
| --- | --- | --- |
| `evidence-grading.md` | `NBAcv-py-tools/SKILL.md` | 原样，作为身份证据分级规范 |
| `data-guide.md` | `NBAcv-py-tools/nba-audit-toolkit/data_guide.md` | 原样 |
| `scene-gate-contract.md` | `NBAcv-py-tools/SCENE_GATE_CONTRACT.md` | 原样 |
| `agent-runbook.md` | `NBAcv-py-tools/nba-audit-toolkit/agent_runbook.md` | 原样 |
| `data-guard.md` | `NBAcv-supersion-sentry/DATA_GUARD.md` | 原样 |
| `basketball-pipeline.md` | `NBAcv-supersion-sentry/BASKETBALL_PIPELINE.md` | 原样 |
| `sentry-design.md` | `NBAcv-supersion-sentry/DESIGN.md` | 原样 |
| `training-agent.md` | `NBA-ASSIST/TRAINING-AGENT.md` | 原样 |
| `handoff-summary.md` | `NBA-CV-dataChanges/handoff_manual.md` | 原样 |

### data/

| 本仓库 | 来源 | 说明 |
| --- | --- | --- |
| `data/annotations/申京标注.tsv` | `NBA-CV-dataChanges/` | 原样 |
| `data/annotations/camera_scene_annotation_template.csv` | `NBA-CV-dataChanges/` | 原样（空模板） |
| `data/annotations/pose17_gated.json` | `NBA-CV-dataChanges/` | 原样 |
| `data/labels/player_profile_manifest.json` | `NBAcv-supersion-sentry/` | 原样 |
| `data/MANIFEST.md` | 新写 | 汇总 `NBA-CV-dataChanges/README.md` 与各报告 |

---

## 未纳入本技能的内容

| 内容 | 原因 |
| --- | --- |
| 视频、抽帧、赛事媒体（约 48 GiB） | 体积与版权，保留在源仓库 |
| YOLO 权重、LoRA、Qwen 分片（约 12 GiB） | 不入库，见 `data/MANIFEST.md` |
| `local_file_manifest.csv`（8.3 MB） | 机器清单，源仓库可查 |
| `runs/` 下的训练曲线 PNG | 产物，源仓库可查 |
| `nba-cv-engine`（C# 编排引擎） | 属于 ③ 的上层封装，`modules/nba-assist` 已覆盖训练派发；如需场景门控服务可回源仓库 |
| 各类 `.zip` 历史源码包 | 已取最新 v032，旧包不重复入库 |

---

## 同步上游时的注意

1. 先比对 `nba_cv_version.py` 的 `__version__`，再决定是否替换根目录脚本。
2. 替换后必须跑 `python -m unittest discover -s tests -p "test_*.py"`，基线是 90 项通过（视频 2 项需 `numpy` + `cv2`）。
3. 上游若改输出 schema（实测 v0.3.2 为 `nba.pose17.v2` / `nba.identity.v1`），同步更新 `SKILL.md` 的输出契约与 `CHANGELOG.md`。
4. 后三个仓库无明确许可声明，二次分发前需确认。