# vite-browser-tests-in-sandbox

> 分支：`skill/vite-browser-tests-in-sandbox` ｜ 版本：v0.1.0 ｜ 状态：beta ｜ 领域：dev/browser

在 SmartOpsAgent（及同类 Vite 项目）沙箱环境中验证前端改动的可靠流程。当需要运行 Playwright/Edge 浏览器测试、截图验证 UI 改动、或长跑 dev server 疑似过期时使用本技…

## 它解决什么

在 SmartOpsAgent（及同类 Vite 项目）沙箱环境中验证前端改动的可靠流程。当需要运行 Playwright/Edge 浏览器测试、截图验证 UI 改动、或长跑 dev server 疑似过期时使用本技能；覆盖同进程 createServer 起干净服务、端口探测、服务新鲜度校验、SFC 无服务器语法校验，以及沙箱对 vite 依赖缓存 rm 的拦截规避。

## 输入 / 输出

| | 内容 |
| --- | --- |
| 输入 | vite-project, playwright, dev-server |
| 输出 | test-result, screenshots |
| 入口 | `SKILL.md` |

## 什么时候用

- 当需要运行 Playwright/Edge 浏览器测试、截图验证 UI 改动、或长跑 dev server 疑似过期时使用本技能；覆盖同进程 createServer 起干净服务、端口探测、服务新鲜度校验、SFC 无服务器语法校验，以及沙箱对 vite 依赖缓存 rm 的拦截规避。

## 什么时候不要用

- 无服务器语法校验替代真实浏览器
- 复用过期 dev server

## 关键约束

- unknown 优先：证据不足就输出 unknown / unverifiable，不猜、不补、不四舍五入。
- 证据可追溯：每条结论写清来源、时间、模型/版本与置信度口径，分数不得写成校准概率。
- 不覆盖原始资产：原始文件只读，新产物写独立运行目录。
- 演示不等于真实：演示数据、模拟帧、未接真机的部分必须保留标识。

## 来源与进化

- 原始来源：WorkBuddy 用户技能库（本地入库，未 vendored 外部版权数据）
- 入库路径已脱敏，剔除二进制、缓存与大于 1 MB 的产物；大文件只保留指针。
- 完整做法与脚本见分支 `skill/vite-browser-tests-in-sandbox` 内的 `SKILL.md`。

## 进化记录

| 日期 | 版本 | 变更 |
| --- | --- | --- |
| 2026-12-16 | 0.1.0 | 从本地技能资产登记入库，建立分支与契约卡 |
