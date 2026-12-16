# rea-reverse-mode

> 分支：`skill/rea-reverse-mode` ｜ 版本：v0.1.0 ｜ 状态：beta ｜ 领域：security/reverse

REA 逆向模式（复刻用户 DSH 中的同名模式）。当用户提到 REA、逆向模式、逆向工程、Reverse Engineer Anything、Ghidra、.NET/APK/Android/WASM/JS 二进制分…

## 它解决什么

REA 逆向模式（复刻用户 DSH 中的同名模式）。当用户提到 REA、逆向模式、逆向工程、Reverse Engineer Anything、Ghidra、.NET/APK/Android/WASM/JS 二进制分析、Electron 扒站、网站扒站、二进制逆向时使用本技能。仅限自有资产、靶场与书面授权目标。

## 输入 / 输出

| | 内容 |
| --- | --- |
| 输入 | authorized-binary-target |
| 输出 | reverse-engineering-workflow |
| 入口 | `SKILL.md` |

## 什么时候用

- 当用户提到 REA、逆向模式、逆向工程、Reverse Engineer Anything、Ghidra、.NET/APK/Android/WASM/JS 二进制分析、Electron 扒站、网站扒站、二进制逆向时使用本技能。

## 什么时候不要用

- 无授权目标
- 商业软件盗版用途

## 关键约束

- unknown 优先：证据不足就输出 unknown / unverifiable，不猜、不补、不四舍五入。
- 证据可追溯：每条结论写清来源、时间、模型/版本与置信度口径，分数不得写成校准概率。
- 不覆盖原始资产：原始文件只读，新产物写独立运行目录。
- 演示不等于真实：演示数据、模拟帧、未接真机的部分必须保留标识。

## 来源与进化

- 原始来源：本地 WorkBuddy 模式技能（本地入库，未 vendored 外部版权数据）
- 入库路径已脱敏，剔除二进制、缓存与大于 1 MB 的产物；大文件只保留指针。
- 完整做法与脚本见分支 `skill/rea-reverse-mode` 内的 `SKILL.md`。

## 进化记录

| 日期 | 版本 | 变更 |
| --- | --- | --- |
| 2026-12-16 | 0.1.0 | 从本地技能资产登记入库，建立分支与契约卡 |
