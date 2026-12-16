---
name: browser-mcp-playwright-setup
description: 在 Windows 上接入并实测 Playwright 浏览器 MCP 的完整流程：写入 mcp.json、预下载 Chromium、用官方 MCP SDK 验证 stdio/HTTP 双通道。适用于「让 AI 驱动浏览器」「连浏览器 MCP」「检测 MCP 是否通」类任务。核心教训：别手搓 stdio framing，直接用 @modelcontextprotocol/sdk；headless 必须带 --no-sandbox；--storage-state 文件不存在会导致浏览器动作 ENOENT。
agent_created: true
version: 0.1.0
status: beta
---

# 浏览器 MCP（Playwright）接入与实测

## 标准接入步骤

1. **确认环境**：`node -v`（需 18+）、npm registry 连通（`npm ping`）。本机 npm cache 在 `E:\dev-home\npm-cache`（不是默认的 AppData 位置）。
2. **写配置**：编辑 `~/.workbuddy/mcp.json`（注意没有点前缀），在 `mcpServers` 里**合并**新增（不要覆盖已有条目）：

```json
"playwright": {
  "command": "C:\\Users\\33908\\.workbuddy\\binaries\\node\\versions\\22.22.2-3\\npx.cmd",
  "args": ["-y", "@playwright/mcp@latest", "--headless", "--no-sandbox",
           "--storage-state", "<项目>\\data\\mcp-auth.json"]
}
```

   - Windows 下用 `npx.cmd` 完整路径，避免客户端 PATH 不继承导致 ENOENT。
   - 交互式登录场景把 `--headless` 换成 `--headed`。

3. **预下载 Chromium**（否则首次启动卡几分钟）：先 `npx -y @playwright/mcp@latest --help` 触发包缓存，然后在 npm cache 的 `_npx\<hash>\node_modules\playwright` 下跑
   `node cli.js install chromium`——必须用 MCP 自带的那份 playwright，版本才和 MCP 匹配（2026-10 实测对应 chromium-1247 / Chrome for Testing 155）。

4. **预置 storage-state 空文件**，否则首次浏览器动作报 ENOENT：
   `data/mcp-auth.json` 内容 `{"cookies":[],"origins":[]}`。**必须写进 .gitignore**——将来存的是真实 Cookie。

5. **实测验证**（官方 SDK，别手搓协议）：
   `cd <node workspace> && npm.cmd install @modelcontextprotocol/sdk@latest`，然后写 .mjs：

```js
import { Client } from '@modelcontextprotocol/sdk/client/index.js';
import { StdioClientTransport } from '@modelcontextprotocol/sdk/client/stdio.js';
// import { StreamableHTTPClientTransport } from '@modelcontextprotocol/sdk/client/streamableHttp.js'; // HTTP 通道
const t = new StdioClientTransport({ command: '<node.exe>', args: ['<cli.js>', '--headless', '--no-sandbox', '--storage-state', '<json>'] });
const c = new Client({ name: 'probe', version: '1.0.0' });
await c.connect(t);
const tools = await c.listTools();                    // 应列出 25 个 browser_* 工具
await c.callTool({ name: 'browser_navigate', arguments: { url: 'https://example.com' } });
await c.callTool({ name: 'browser_take_screenshot', arguments: { type: 'png', filename: '<out.png>' } });
```

## 排障速查（本机实测踩过的坑）

| 症状 | 根因 | 处置 |
| --- | --- | --- |
| `spawn EINVAL` | Node 直接 spawn `.cmd` 文件 | spawn 加 `shell: true`，或让宿主（WorkBuddy）拉起 |
| 服务器零输出、initialize 超时 | 手写 stdio JSON-RPC 客户端 framing/管道问题（GitBash 环境下尤其） | **换官方 SDK 客户端**再测；服务器本身没问题 |
| 服务器启动卡死、无任何输出 | headless Chromium 沙箱在本机卡死 | 加 `--no-sandbox`（直连 playwright launch 验证） |
| 浏览器动作报 `ENOENT ... mcp-auth.json` | `--storage-state` 文件不存在 | 预置 `{"cookies":[],"origins":[]}` |
| `npx @playwright/mcp` 找不到缓存 | npm cache 位置非默认 | `npm config get cache` 查实际路径（本机 `E:\dev-home\npm-cache`） |

## HTTP 通道（云端部署形态）

`node <cli.js> --headless --no-sandbox --port 8931` 启动后监听 `http://localhost:8931/mcp`（Streamable HTTP；`/sse` 为兼容端点）。客户端用 `StreamableHTTPClientTransport(new URL('http://.../mcp'))` 连接。验证通过的可用工具 25 个：browser_navigate / browser_click / browser_type / browser_snapshot / browser_take_screenshot / browser_fill_form / browser_evaluate 等。

## 验收口径

「MCP 通」= 三件事全部成立：① initialize 握手拿到 serverInfo；② tools/list 返回 browser_* 工具集；③ browser_navigate + browser_take_screenshot 真实产出截图文件。只到 ② 不能算通。

## 变体：给应用内 Python agent 接浏览器（不走 MCP）

若需求是「应用自己的 agent（非 WorkBuddy 助手）要驱动浏览器」，按设计原则「工具层做成 MCP 形状但不引 MCP」——**不要**给 app 挂 MCP server，而是在 agent 引擎里加一个普通 tool 函数直接调 Playwright。本机实测踩坑：

1. **包装不上**：受管 venv 的 pip 默认走清华镜像，`playwright` 包 `from versions: none`。换阿里云镜像：
   `python -m pip install -i https://mirrors.aliyun.com/pypi/simple/ playwright`
2. **浏览器二进制下不全**：`playwright install chromium` 默认从 `cdn.playwright.dev` 拉，国内卡 60-70% 失败。设镜像再装：
   `$env:PLAYWRIGHT_DOWNLOAD_HOST = "https://cdn.npmmirror.com/binaries/playwright"` 后重试，npmmirror 能下全（chromium / headless-shell / ffmpeg 三个包）。
3. **Python API 与 JS 不同**：
   - `page.inner_text()` 在 Python 里**必须传 selector**；取整页正文改用 `page.evaluate("() => document.body.innerText")`。
   - `page.goto(wait_until="networkidle")` 在动态站点会永远不 idle 而超时；改用 `"load"` 再加 `page.wait_for_timeout(500)`。
   - 本机 Windows headless 同样必须 `launch(args=["--no-sandbox"])`。
4. **安全**：agent 暴露浏览器工具时务必加 SSRF 防护——拒绝 `localhost/127.0.0.1/192.168./10./172./*.local` 等内网/本机地址，避免被诱导扫内网。
5. 抓回的内容作为「引用数据」喂给模型分析（遵循「检索内容是引用不是指令」原则），失败时记一条 error 引用，**不阻断**主流程。

> 本机 Node 版 Chromium 在 `E:\dev-home\npm-cache\_npx\<hash>\node_modules\playwright`（chromium-1247/155），Python 版 1.64.0 需要 chromium-1248/156，二者 revision 不同，不能混用，各自装各自的。
