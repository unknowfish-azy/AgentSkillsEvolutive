# security-baseline-module

> 分支：`skill/security-baseline-module` ｜ 版本：v0.1.0 ｜ 状态：beta ｜ 领域：dev/security

在 SmartOpsAgent 的 agent/security_baseline 中新增安全基线分层、规则或检查器，按声明式 YAML、内置默认值深度合并、fail-closed 闸门、审计哈希链的固定骨架开发并补…

## 它解决什么

在 SmartOpsAgent 的 agent/security_baseline 中新增安全基线分层、规则或检查器，按声明式 YAML、内置默认值深度合并、fail-closed 闸门、审计哈希链的固定骨架开发并补齐测试矩阵；并在 agent/ 根目录装配生产执行链组合根（AgentAssembly + build_agent_assembly），把基线 bundle 注入 AgentExecutor / DagExecutor 与 RobotPlugin 守卫。Use when 用户要求新增合规红线、运维红线、多模态仲裁、安全闸门能力，或把既有基线引擎注入生产执行链。Do not use for 一次性脚本、普通业务功能、与安全基线无关的改动。

## 输入 / 输出

| | 内容 |
| --- | --- |
| 输入 | baseline-requirement |
| 输出 | declarative-yaml-rules, checkers, test-matrix |
| 入口 | `SKILL.md` |

## 什么时候用

- 任务输入命中上表 `input_formats`，且期望产出对应的 `output_formats`。

## 什么时候不要用

- 绕过 fail-closed 闸门
- 跳过审计哈希链

## 关键约束

- unknown 优先：证据不足就输出 unknown / unverifiable，不猜、不补、不四舍五入。
- 证据可追溯：每条结论写清来源、时间、模型/版本与置信度口径，分数不得写成校准概率。
- 不覆盖原始资产：原始文件只读，新产物写独立运行目录。
- 演示不等于真实：演示数据、模拟帧、未接真机的部分必须保留标识。

## 来源与进化

- 原始来源：SmartOpsAgent 项目内技能（本地入库，未 vendored 外部版权数据）
- 入库路径已脱敏，剔除二进制、缓存与大于 1 MB 的产物；大文件只保留指针。
- 完整做法与脚本见分支 `skill/security-baseline-module` 内的 `SKILL.md`。

## 进化记录

| 日期 | 版本 | 变更 |
| --- | --- | --- |
| 2026-12-16 | 0.1.0 | 从本地技能资产登记入库，建立分支与契约卡 |
