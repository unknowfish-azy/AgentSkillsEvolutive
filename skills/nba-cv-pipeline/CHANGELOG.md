# Changelog — nba-cv-pipeline

## v1.1.0 — 2026-12-16

四仓库合并为单一技能分支。

- ① 视觉证据升级到 `nba-cv-tools` v0.3.2（含 `--format` / `--max-speed` / `--max-gap` / `--track-map` / `--suggest-speed`）。
- ② 数据审计脚本并入：`nba_data_guard`、`basketball_track_guard`、`court_geometry`、`shot_event_fsm`。
- ③ 训练派发服务并入 `modules/nba-assist`（含 Web、Docker、AWS 后端）。
- ④ 训练监督哨兵并入 `modules/sentry`（C# 源码 + 构建脚本）。
- 新增 `data/MANIFEST.md` 与 `references/provenance.md`。
- 项目专属脚本（杜兰特分割）移入 `modules/durant-seg/`，不再占根目录。

无破坏性变更（首次合并发布）。

## v1.0.0 — 2026-12-16

首次入库：脚本 + 92 项测试 + 数据清单 + 参考文档。