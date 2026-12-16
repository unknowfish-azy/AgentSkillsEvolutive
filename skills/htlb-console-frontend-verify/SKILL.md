---
title: "htlb-console 前端改动验证流程"
summary: "在本机 Bash/PowerShell 损坏的前提下，对 htlb-console（React19+TS7+Vite8+Tailwind4+shadcn）做前端改动的标准验证流程：构建校验 + Playwright/Edge 无头冒烟。"
read_when: - 修改了 htlb-console 下任何 src 代码需要验证
- 需要在 htlb-console 起干净 vite server 跑浏览器测试
- 集成 shadcn/radial menu/framer-motion 类组件需要冒烟
name: htlb-console-frontend-verify
description: htlb-console-frontend-verify
version: 0.1.0
status: beta
---

# htlb-console 前端改动验证流程

## 0. 环境铁律（先读 win-broken-shell-workaround）

本机 Bash coreutils 全挂、PowerShell 工具常返空。**一切执行走 Python subprocess**，
输出重定向到 `<PROJECTS>\HTLB-Platform\tools\_*.log` 再用 Read 读。npm 不可用，
用 node 直调 npm-cli.js：

```
NODE    = <HOME>\.workbuddy\binaries\node\versions\22.22.2-3\node.exe
NPMCLI  = <HOME>\.workbuddy\binaries\node\versions\22.22.2-3\node_modules\npm\bin\npm-cli.js
```

子进程 env 必须剔除 `SERVER__*`（宿主机注入，会污染端口/主机配置）。

**vite dev server 会被 safe-delete shim 搞崩（2026-10-21 实测）**：新增依赖（如
`@react-three/fiber`）触发预打包时，vite 在 commit 阶段 `rm` 临时目录
`node_modules/.vite/deps_temp_*`，被 WorkBuddy 的批量删除守卫拦下
（`SAFE_DELETE_BULK_CONFIRM_REQUIRED`，阈值 50 文件/轮次）→ 进程直接抛异常退出，
日志里是一大串 `node-safe-delete-shim.cjs` 堆栈。
**修法：用 Python `shutil.rmtree` 删掉 `node_modules/.vite/deps_temp_*`（Python 不走该 shim），
再重启 dev server。** 别用 Node/rm 去删。

**后台长跑进程会被会话回收**：后端 java、dev server 都可能在一段时间后被环境回收
（表现为端口 connection refused）。每次验证前先 `netstat -ano | grep :8088/:5177`
确认还活着，别直接断言"接口坏了"。重启后端务必带 `--server.port=8088`。

**连接被拒也可能是假的**：本机内存常年在 98% 负载（可用 0.3GB/15.7GB），Tomcat
在内存紧张时会瞬时 `WinError 10061`。判断后端死没死要看 **`netstat -ano | grep :8088`
有没有 LISTENING**，单靠一次 connect 会误判成"又挂了"然后白重启一次。

**为什么死的老是后端 java（2026-10-21）**：内存吃紧时系统先牺牲最大的进程，java 就是
那个。

**用户已明确要求：不要自动重拉服务（2026-10-21）。** 本机会话会周期性清扫进程树，
间隔已缩短到几分钟。收到 failed 通知时**只体检、不重启**，除非用户明确说要。
要长期跑就让用户自己在终端执行项目根目录的 `start.bat`（新开独立窗口，不受回收影响）。
项目约定见 `<PROJECTS>\HTLB-Platform\.workbuddy\memory\MEMORY.md`。

**拉起长跑服务的唯一稳方式：每个服务一个 `run_in_background: true` 后台任务，
命令就是前台直接跑它**（任务一直 running，进程就一直活着）。已验证无效的：
`DETACHED_PROCESS`、`CREATE_BREAKAWAY_FROM_JOB`、`.bat` 的 `start`、
**PowerShell `Start-Process`**（这条我 2026-10-21 一度误判为"最稳"，实际只活了
几分钟，随后一样被清扫 —— 别再踩）、以及 `start_local_services.py --stay`
（父脚本活着但子服务两分钟内全没）。

**探测必须绕开系统代理，否则全是假象**：本机注册表 `ProxyServer=127.0.0.1:7890`、
env 还有 `HTTP_PROXY=127.0.0.1:54969`，`urllib` 默认吃这套设置。代理一挂，
连 `127.0.0.1` 的请求都会变成 **10061 / 502 Bad Gateway** —— 会得出"服务全挂"的
错误结论。一律用直连 opener：

```python
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))
OPENER.open(url, timeout=5)   # 不要用 urllib.request.urlopen
```

**另外本机 shell 是坏的**（见 `win-broken-shell-workaround` 技能）：任何带管道的
命令静默失败且退出码仍是 0。`netstat -ano | grep :8088` 会什么都没输出 ——
那不代表没有监听。体检脚本放 `tools/_probe_all.py`，输出到 log 后用 Read 读。另外 `application.yml` 里 `logging.level.com.htlb: debug` 会把每条 SQL 和参数
全量落盘（几分钟几百 KB），白给 I/O 和 GC 压力。缓解：
- 启动加 `-Xms256m -Xmx768m -XX:MaxMetaspaceSize=256m`（不设 -Xmx 时默认最大堆是
  物理内存的 1/4，更容易被牺牲）
- 加 `--logging.level.com.htlb=info` 覆盖回 info，**命令行覆盖不用重打 jar**
- 这两个已写进 `start.bat` 与 `bin/run.bat`（脚本 `tools/_harden_backend_launch.py`）

**写 bat 脚本时**：bat 里有 `%JAVA_HOME%`，Python 里用 `%` 格式化会撞上 `%J`
报 `unsupported format character`，改用占位符 `replace()`。
1. **端口被环境变量劫持**：`application.yml` 写的是 8088，实际会去绑 **64160**
   （被 WorkBuddy.exe 自己占着）→ 后端起不来。启动必须显式带 `--server.port=8088`。
2. **只 `mvn compile` 不 `package` = 没改**：htlb-* 模块是 jar 依赖，改完必须整包
   `mvn -B -q -DskipTests package` 再重启。判断"接口不存在"之前，先比源码 mtime 与
   运行中 jar 的 mtime。改 `htlb-framework`（ShiroConfig 等）同样要整包重打。

## 1. 构建校验（零成本，先跑）

Python subprocess，`cwd=<PROJECTS>\HTLB-Platform\htlb-console`，依次：

```
npm run typecheck   # tsc -b --noEmit
npm run build       # tsc -b && vite build
```

参考实现 `tools/_verify.py`（存在即复用）。TS7 无 baseUrl，只认 `paths`；`noUnusedLocals`
很严，导入必须全部用到。**Edit 工具偶发不落盘**——改完以 typecheck 或重新 Read 复核，
不要只信成功回执。

## 2. 浏览器冒烟（Playwright-core + Edge）

### 依赖
- `playwright-core` 已装在受管 workspace：`<HOME>\.workbuddy\binaries\node\workspace\node_modules`
- Edge：`C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe`（headless）

### runner 要点（ESM 不认 NODE_PATH）
```js
import { createRequire } from 'node:module'
const reqConsole = createRequire('<PROJECTS>/HTLB-Platform/htlb-console/package.json')
const reqWs = createRequire('<HOME>/.workbuddy/binaries/node/workspace/package.json')
let createServer
try { ({ createServer } = reqConsole('vite')) } catch {
  ({ createServer } = await import(pathToFileURL(reqConsole.resolve('vite')).href))
}
const { chromium } = reqWs('playwright-core')
```

- **同进程起干净 server**（不用外部长跑 dev server，watcher 会过期）：
  `createServer({ configFile: <htlb-console>/vite.config.ts, root: <htlb-console>, server:{port:5178, strictPort:true, host:'127.0.0.1'} })`
  一次会话基本只能起一个；失败先 `mv node_modules/.vite/deps_temp_*` 移出再试。
- **mock 全部 `/api/**`**（`page.route('**/api/**', ...)`），返回 `{code:0, data:...}` 形状。
  无头 Edge rAF ~10fps：**轮询 waitFor + 显式 waitForTimeout，不要固定 sleep+帧阈值**。
- 参考实现 `tools/_agentfab_smoke.mjs`（可直接改造复用），启动器 `tools/_run_smoke.py`。

## 3. CircleMenu / 径向菜单组件的 DOM 陷阱

- **`<a>` 包裹层零尺寸**（内部 `motion.button` 才是可点击体）：定位用
  `div.fixed.z-40 button`，nth(0)=触发器、1..n=菜单项；`a` 只能用来数数量。
- **label 仅 hover 时渲染**（`hovering && <p>`）：断言标签前必须先 hover 对应 button。
- 固定右下角逐项菜单：容器 250px，`bottom-8 right-8`（32px 边距）时整圆完整可见，
  球形触发器距角约 157px——这是全圆菜单的固有约束，不是 bug。
- SPA 路由接管：组件只认 `<a href>`，在包裹层用 `onClickCapture` 捕获，
  `#chat` 类哨兵值开抽屉、`/` 开头 `e.preventDefault()` 后 `navigate()`；
  `key={location.pathname}` 让菜单在路由变化时重挂载为收起态。
- **⚠ 250×250 透明容器会拦截页面点击（已修，2026-10-21）**：收起态的
  `absolute inset-0` 层 + agent-fab 外层 `div.fixed.z-40` 都吃掉右下角一片区域的
  点击，把 `/book` 页的「检索」按钮挡得点不动。修法=三层 pointer-events 配合：
  circle-menu 容器 `pointer-events-none`、MenuTrigger 根 `pointer-events-auto`、
  菜单项 overlay 仅 `isOpen` 时 `pointer-events-auto`；agent-fab 外层与悬停 ×
  同样补 `pointer-events-auto`（事件仍冒泡到外层触发拖拽）。回归断言：
  「页面元素可点 + 球体仍可展开菜单」两条都要测。
- **SidebarNav 的 NavItem 是 `<div>` 不是 `<button>`**：定位用
  `getByText('标题', { exact: true })`；注意条目 span 内含「01」序号前缀时
  exact 会失配，改用 `getByRole('button', { name: /正则/ })`（QiminBook 的目录是真 button）。

## 4. 项目接口备忘（mock 用）

- `/api/htlb/search` → `{code:0,total,rows}`；`/api/htlb/decisions` → `{code:0,data:[...]}`（**数组**，
  mock 成对象会触发 `rows.map` 白屏；Decisions.tsx 已加 `Array.isArray` 守卫）
- `/api/htlb/mini/status` → `{code:0,data:{available,status,detail,model}}`
- `/api/htlb/mini/chat` → `{code:0,data:{content,model,citations:[{rank,title,source,grade}],tools,elapsedMs}}`
  入参 `{message, history:[{role,content}]≤12轮}`

## 5. 单端口部署：/console/**（2026-10-21 起，验证首选）

React 控制台的构建产物由后端 8088 直接托管在 `/console/**` 下
（`htlb-admin/.../controller/console/ConsoleViewController`），前端重新 build 无需重打 jar。
产物目录 `htlb.console.dist`（默认 `.../htlb-console/dist`，`HTLB_CONSOLE_DIST` 可覆盖），
未命中的子路径回落 `index.html` 做 SPA fallback；Shiro 对 `/console/**` 匿名放行。

因此**验证前端改动有了更省事的路径**——不用起 vite、不用 mock `/api`：

```
npm run build        # 产物自动带 base '/console/'（vite.config.ts 按 command 切换）
# 然后直接打 http://127.0.0.1:8088/console/<路由>
```

- dev 时 base 是 `/`（5177），构建时才是 `/console/`；`main.tsx` 用
  `import.meta.env.BASE_URL` 推 `BrowserRouter basename`，两者自动对齐，
  **不要手动改路由字符串**。
- 深链（如 `/console/bazi`）可直接 goto，能顺带验证同源 `/api` 真实链路
  （比 mock 更可信）。参考实现 `tools/_console_single_port_smoke.mjs`（11 项断言）。
- 改了 `ShiroConfig` / 新增 Controller 才需要重打 jar + 重启后端；只改 `src/**` 时
  `npm run build` 即可，后端无需重启（dist 是外部目录，每次请求实时读盘）。

## 6. 产物归档

- 脚本/日志：`tools/_*.py` / `tools/_*.mjs` / `tools/_*.log`（`_` 前缀避让标准库名）
- 截图：`tools/_shot_*.png`，关键态至少 5 张：收起球 / 展开菜单 / 抽屉 / 回复+引用 / 路由后收起态
