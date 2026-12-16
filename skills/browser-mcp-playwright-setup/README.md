# browser-mcp-playwright-setup

> 分支：`skill/browser-mcp-playwright-setup` ｜ 版本：v0.1.0 ｜ 状态：beta ｜ 领域：dev/browser

在 Windows 上接入并实测 Playwright 浏览器 MCP 的完整流程：写入 mcp.json、预下载 Chromium、用官方 MCP SDK 验证 stdio/HTTP 双通道。适用于「让 AI 驱动…

## 它解决什么

在 Windows 上接入并实测 Playwright 浏览器 MCP 的完整流程：写入 mcp.json、预下载 Chromium、用官方 MCP SDK 验证 stdio/HTTP 双通道。适用于「让 AI 驱动浏览器」「连浏览器 MCP」「检测 MCP 是否通」类任务。核心教训：别手搓 stdio framing，直接用 @modelcontextprotocol/sdk；headless 必须带 --no-sandbox；--storage-state 文件不存在会导致浏览器动作 ENOENT。

## 输入 / 输出

| | 内容 |
| --- | --- |
| 输入 | mcp.json, playwright |
| 输出 | MCP 通道, 连通性验证报告 |
| 入口 | `SKILL.md` |

## 什么时候用

- 适用于「让 AI 驱动浏览器」「连浏览器 MCP」「检测 MCP 是否通」类任务。

## 什么时候不要用

- 手搓 stdio framing
- 不验证就直接交付

## 关键约束

- unknown 优先：证据不足就输出 unknown / unverifiable，不猜、不补、不四舍五入。
- 证据可追溯：每条结论写清来源、时间、模型/版本与置信度口径，分数不得写成校准概率。
- 不覆盖原始资产：原始文件只读，新产物写独立运行目录。
- 演示不等于真实：演示数据、模拟帧、未接真机的部分必须保留标识。

## 来源与进化

- 原始来源：WorkBuddy 用户技能库（本地入库，未 vendored 外部版权数据）
- 入库路径已脱敏，剔除二进制、缓存与大于 1 MB 的产物；大文件只保留指针。
- 完整做法与脚本见分支 `skill/browser-mcp-playwright-setup` 内的 `SKILL.md`。

## 进化记录

| 日期 | 版本 | 变更 |
| --- | --- | --- |
| 2026-12-16 | 0.1.0 | 从本地技能资产登记入库，建立分支与契约卡 |
