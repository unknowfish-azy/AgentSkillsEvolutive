# virtual-ops-scene-3d

> 分支：`skill/virtual-ops-scene-3d` ｜ 版本：v0.1.0 ｜ 状态：beta ｜ 领域：dev/ui

Build or extend Sentinel virtual ops 3D sandbox pages with deterministic prediction, floating badges and dri…

## 它解决什么

Build or extend Sentinel virtual ops 3D sandbox pages with deterministic prediction, floating badges and drill report exports. Use when changing virtual-scene pages, prediction badges or report exports. Do not use for plain list or form pages.

## 输入 / 输出

| | 内容 |
| --- | --- |
| 输入 | virtual-scene-requirement |
| 输出 | 3D-ops-page, drill-report |
| 入口 | `SKILL.md` |

## 什么时候用

- 任务输入命中上表 `input_formats`，且期望产出对应的 `output_formats`。

## 什么时候不要用

- 纯 2D 报表页
- 无预测数据的静态场景

## 关键约束

- unknown 优先：证据不足就输出 unknown / unverifiable，不猜、不补、不四舍五入。
- 证据可追溯：每条结论写清来源、时间、模型/版本与置信度口径，分数不得写成校准概率。
- 不覆盖原始资产：原始文件只读，新产物写独立运行目录。
- 演示不等于真实：演示数据、模拟帧、未接真机的部分必须保留标识。

## 来源与进化

- 原始来源：SmartOpsAgent 项目内技能（本地入库，未 vendored 外部版权数据）
- 入库路径已脱敏，剔除二进制、缓存与大于 1 MB 的产物；大文件只保留指针。
- 完整做法与脚本见分支 `skill/virtual-ops-scene-3d` 内的 `SKILL.md`。

## 进化记录

| 日期 | 版本 | 变更 |
| --- | --- | --- |
| 2026-12-16 | 0.1.0 | 从本地技能资产登记入库，建立分支与契约卡 |
