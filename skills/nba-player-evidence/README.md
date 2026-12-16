# nba-player-evidence

> 分支：`skill/nba-player-evidence` ｜ 版本：v0.1.0 ｜ 状态：beta ｜ 领域：cv/evidence

Use when extracting NBA player tracks, jersey OCR, appearance cues and conservative presence evidence from l…

## 它解决什么

Use when extracting NBA player tracks, jersey OCR, appearance cues and conservative presence evidence from local match video for ZCode annotation review.

## 输入 / 输出

| | 内容 |
| --- | --- |
| 输入 | match-video, pose17-json, labelme-json |
| 输出 | evidence.jsonl, review-queue |
| 入口 | `run_cv_tools.py` |

## 什么时候用

- 任务输入命中上表 `input_formats`，且期望产出对应的 `output_formats`。

## 什么时候不要用

- 非篮球视频身份结论
- 把分数当校准概率

## 关键约束

- unknown 优先：证据不足就输出 unknown / unverifiable，不猜、不补、不四舍五入。
- 证据可追溯：每条结论写清来源、时间、模型/版本与置信度口径，分数不得写成校准概率。
- 不覆盖原始资产：原始文件只读，新产物写独立运行目录。
- 演示不等于真实：演示数据、模拟帧、未接真机的部分必须保留标识。

## 来源与进化

- 原始来源：NBAcv-py-tools 项目技能（本地入库，未 vendored 外部版权数据）
- 入库路径已脱敏，剔除二进制、缓存与大于 1 MB 的产物；大文件只保留指针。
- 完整做法与脚本见分支 `skill/nba-player-evidence` 内的 `SKILL.md`。

## 进化记录

| 日期 | 版本 | 变更 |
| --- | --- | --- |
| 2026-12-16 | 0.1.0 | 从本地技能资产登记入库，建立分支与契约卡 |
