# win-broken-shell-workaround

> 分支：`skill/win-broken-shell-workaround` ｜ 版本：v0.1.0 ｜ 状态：beta ｜ 领域：dev/env

本机会话中 Bash 的 coreutils 缺失（dirname/head/tail/ls 全部 command not found）、PowerShell 工具返回空输出时的可靠执行方案。当 Bash 命令报 "…

## 它解决什么

本机会话中 Bash 的 coreutils 缺失（dirname/head/tail/ls 全部 command not found）、PowerShell 工具返回空输出时的可靠执行方案。当 Bash 命令报 "dirname: command not found" / "head: command not found"、管道命令静默失败、PowerShell 输出为空时使用。一律改用 Python 脚本 + 输出重定向到日志文件 + Read 工具读取。

## 输入 / 输出

| | 内容 |
| --- | --- |
| 输入 | broken-shell-session |
| 输出 | working-command-path |
| 入口 | `SKILL.md` |

## 什么时候用

- 当 Bash 命令报 "dirname: command not found" / "head: command not found"、管道命令静默失败、PowerShell 输出为空时使用。

## 什么时候不要用

- 非本机会话环境照搬
- 把绕过方案当通用规范

## 关键约束

- unknown 优先：证据不足就输出 unknown / unverifiable，不猜、不补、不四舍五入。
- 证据可追溯：每条结论写清来源、时间、模型/版本与置信度口径，分数不得写成校准概率。
- 不覆盖原始资产：原始文件只读，新产物写独立运行目录。
- 演示不等于真实：演示数据、模拟帧、未接真机的部分必须保留标识。

## 来源与进化

- 原始来源：WorkBuddy 用户技能库（本地入库，未 vendored 外部版权数据）
- 入库路径已脱敏，剔除二进制、缓存与大于 1 MB 的产物；大文件只保留指针。
- 完整做法与脚本见分支 `skill/win-broken-shell-workaround` 内的 `SKILL.md`。

## 进化记录

| 日期 | 版本 | 变更 |
| --- | --- | --- |
| 2026-12-16 | 0.1.0 | 从本地技能资产登记入库，建立分支与契约卡 |
