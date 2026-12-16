# forecast-plane-scaffold

> 分支：`skill/forecast-plane-scaffold` ｜ 版本：v0.1.0 ｜ 状态：beta ｜ 领域：dev/ui

在 SmartOpsAgent 里脚手架一个 sentinel 组下的"主证据面"页面（带 canvas 主图、侧栏卡片、底部信息条、三态数据、G5 降级）。Use when 用户要求在 sentinel 或其他导航…

## 它解决什么

在 SmartOpsAgent 里脚手架一个 sentinel 组下的"主证据面"页面（带 canvas 主图、侧栏卡片、底部信息条、三态数据、G5 降级）。Use when 用户要求在 sentinel 或其他导航组下新增一个类似预测面、监控面、分析面的可视化主页面。Do not use for 纯列表页、纯表单页、纯文档页。

## 输入 / 输出

| | 内容 |
| --- | --- |
| 输入 | SmartOpsAgent-sentinel-request |
| 输出 | forecast-page-scaffold |
| 入口 | `SKILL.md` |

## 什么时候用

- 任务输入命中上表 `input_formats`，且期望产出对应的 `output_formats`。

## 什么时候不要用

- 纯列表页/表单页/文档页

## 关键约束

- unknown 优先：证据不足就输出 unknown / unverifiable，不猜、不补、不四舍五入。
- 证据可追溯：每条结论写清来源、时间、模型/版本与置信度口径，分数不得写成校准概率。
- 不覆盖原始资产：原始文件只读，新产物写独立运行目录。
- 演示不等于真实：演示数据、模拟帧、未接真机的部分必须保留标识。

## 来源与进化

- 原始来源：SmartOpsAgent 项目内技能（本地入库，未 vendored 外部版权数据）
- 入库路径已脱敏，剔除二进制、缓存与大于 1 MB 的产物；大文件只保留指针。
- 完整做法与脚本见分支 `skill/forecast-plane-scaffold` 内的 `SKILL.md`。

## 进化记录

| 日期 | 版本 | 变更 |
| --- | --- | --- |
| 2026-12-16 | 0.1.0 | 从本地技能资产登记入库，建立分支与契约卡 |
