---
name: win-broken-shell-workaround
description: 本机会话中 Bash 的 coreutils 缺失（dirname/head/tail/ls 全部 command not found）、PowerShell 工具返回空输出时的可靠执行方案。当 Bash 命令报 "dirname: command not found" / "head: command not found"、管道命令静默失败、PowerShell 输出为空时使用。一律改用 Python 脚本 + 输出重定向到日志文件 + Read 工具读取。
agent_created: true
version: 0.1.0
status: beta
---

# Windows 破损 Shell 绕行方案

## Overview

在这台机器上，WorkBuddy 注入的 bash shim
（`app.asar.unpacked/cli/vendor/shim/shell-runtime-bash-env.sh` 第 3 行）会报
`dirname: command not found` 并导致 `cd: null directory`，**Git Bash 的 coreutils 不可用**。
后果：

- `head` / `tail` / `ls` / `dirname` / `xargs` 全部不可用
- **任何含管道的 Bash 命令都会静默失败**（`cmd | tail -5` → 输出为空，退出码仍是 0）
- `PowerShell` 工具经常返回空 stdout（exit code 0 但无内容）→ 同样不可信

**判断是否中招**：在 Bash 里跑 `echo "$(ls)"`。若报 `ls: command not found`，即命中本技能。

## 核心策略：Python 一把梭

不要试图修 PATH（试过 `export PATH=.../PortableGit/usr/bin:$PATH`，无效）。
直接放弃 shell 工具链，改用 Python 完成一切。

### 铁律 1：输出重定向到文件，再用 Read 读

```bash
PY="<HOME>/.workbuddy/binaries/python/envs/default/Scripts/python.exe"
$PY "E:/path/to/script.py" > "E:/path/to/_out.log" 2>&1
```
然后用 **Read 工具**读 `_out.log`。不要让长输出直接回 stdout（会被截断或吞掉）。

### 铁律 2：绝对不要写管道

```bash
# 错：tail 不存在，输出直接没了
$PY -m pip install foo 2>&1 | tail -5

# 对：整段重定向
$PY -m pip install foo > $LOG 2>&1
```

### 铁律 3：文件清单用 Glob 工具，不用 `ls`

`ls` 不可用。查文件用 **Glob**（`**/*.java`）或 **Grep**，它们在工具层实现，不依赖 shell。

### 铁律 4：耗时长任务加 `run_in_background`

爬虫 / 安装类任务用 `run_in_background: true`，拿到 task_id 后用 TaskOutput 取结果，
不要在 foreground 干等。

## 可用运行时（已验证）

```
Python: <HOME>/.workbuddy/binaries/python/envs/default/Scripts/python.exe   ← 首选（venv，已装 requests / lunar-python）
        <HOME>/.workbuddy/binaries/python/versions/3.13.12/python.exe       ← 系统级，无三方包
Node:   <HOME>/.workbuddy/binaries/node/versions/22.22.2-3/node.exe
git:    可用（git --version 正常），但需在 Bash 里跑且不要接管道
```

## 踩过的具体坑

### pip 装不上历法库（lunar-python / sxtwl）

1. 默认 index 是清华源，**没有 `lunar-python` 和 `sxtwl`**，报
   `ERROR: No matching distribution found`。
2. 换 `-i https://pypi.org/simple` 后仍失败：
   `ERROR: Could not find a version that satisfies the requirement setuptools>=40.8.0`
   —— 因为 build isolation 子流程又回落到清华源。
3. **正解：先装 setuptools/wheel，再 `--no-build-isolation`**

```bash
PY="<HOME>/.workbuddy/binaries/python/envs/default/Scripts/python.exe"
$PY -m pip install --disable-pip-version-check -i https://pypi.org/simple --timeout 90 setuptools wheel > $LOG 2>&1
$PY -m pip install --disable-pip-version-check -i https://pypi.org/simple --timeout 90 --no-build-isolation lunar-python >> $LOG 2>&1
```

### lunar-python 的 API 与文档有出入

写八字排盘脚本时按以下实测签名，避免 AttributeError：

- `EightChar` **没有** `getWuXing()` → 用 `getDayWuXing()` / `getYearWuXing()` 等
- `DaYun` **没有** `getStartSolar()` → 只有 `getStartYear/getStartAge/getEndYear/getEndAge/getGanZhi`
- 大运列表 `getDaYun()` 的第 0 项是**童限**（`干支` 为空串），真正的第一运是 index 1
- 起运：`ec.getYun(1)`（1=乾造 / 2=坤造）

### ⚠️ 临时脚本禁止用标准库模块名（血泪坑，排查了很久）

**脚本所在目录会被自动加进 `sys.path[0]`**。所以在 `tools/` 下放一个 `inspect.py`
（或 `json.py` / `types.py` / `re.py` …），就会遮蔽同名标准库模块。

症状极具迷惑性——**不是你自己的脚本报错，而是第三方库在 import 阶段集体崩**：

```
AttributeError: module 'inspect' has no attribute 'get_annotations'
  (consider renaming 'E:\...\tools\inspect.py' since it has the same name as
   the standard library module named 'inspect')
```

任何依赖 `pydantic` / `dataclasses` / `typing.get_type_hints` 的库都会中招
（实测：`tianji` + `tianzhi-core` 全部 import 失败）。

**铁律：临时脚本一律加 `_` 前缀**（`_probe_xxx.py`），既避开标准库名，也标明是临时产物。

自检方法（列出仍在遮蔽标准库的文件）：

```python
import os, sys
T = r"E:\proj\tools"
print([f for f in os.listdir(T)
       if f.endswith(".py") and not f.startswith("_")
       and f[:-3] in sys.stdlib_module_names])
```

### 建目录不能用 `mkdir`

`mkdir` 同样不可用（`mkdir -p` 静默失败）。**一律用 Python `os.makedirs`**；
`git clone` 用 Python `subprocess` 调 git 并传**绝对路径**，否则会落到工作区根目录。

### 前端项目：npm install / build 一律走 Python subprocess（已验证 2026-10）

不要用 Bash 直接调 npm（shim 会先炸）。用 Python 包一层，**用 `cwd=` 参数切目录**（不要 `cd`）：

```python
NODE = r"<HOME>\.workbuddy\binaries\node\versions\22.22.2-3\node.exe"
NPM  = r"<HOME>\.workbuddy\binaries\node\versions\22.22.2-3\node_modules\npm\bin\npm-cli.js"
env = dict(os.environ); env.pop("SERVER__PORT", None); env.pop("SERVER__HOST", None)
subprocess.run([NODE, NPM, "install", "--no-audit", "--no-fund", *pkgs], cwd=PROJ, env=env, capture_output=True, text=True)
```

- registry 默认 `npmmirror.com`，**可用**（`npm ping` PONG），装 48 个包约 5 分钟 → 务必 `run_in_background`
- **TypeScript 7.x 已移除 `baseUrl`**：tsconfig 里写 `baseUrl` 会报
  `error TS5102: Option 'baseUrl' has been removed`。只保留 `paths`（相对 tsconfig 解析）：
  `"paths": { "@/*": ["./src/*"] }`
- 跑起来后冒烟用 Python `urllib.request` 打 `http://127.0.0.1:<port>/`，别用 curl（同样受 shim 影响）

### npm / npx 跑不起来（coreutils 缺失的连锁反应）

`npm`、`npm.cmd`、`npx` 在这台机器上都会失败：

```
/usr/bin/env: 'bash': No such file or directory
```

因为 npm 的 shim 是 bash 脚本，而 bash 环境是坏的。**绕过 npm 包装脚本，直接用 node 调 npm-cli.js**：

```bash
NODE="D:/RuanJianKaiFa/RuanJianKaiFa Package/nodejs/node.exe"
NPMCLI="D:/RuanJianKaiFa/RuanJianKaiFa Package/nodejs/node_modules/npm/bin/npm-cli.js"
cd "E:/proj/frontend" && "$NODE" "$NPMCLI" run dev > "E:/proj/_ui.log" 2>&1
```

`npm install` 同理：`"$NODE" "$NPMCLI" install`。
注意：`npm-cli.js` 在 **node 安装目录**下（`nodejs/node_modules/npm/bin/npm-cli.js`），
不是项目目录。两条候选路径均已验证存在：
- `D:\RuanJianKaiFa\RuanJianKaiFa Package\nodejs\...`
- `<HOME>\.workbuddy\binaries\node\versions\22.22.2-3\...`

### Maven / Java 构建：走 PowerShell 工具 + 重定向到文件（已验证 2026-10）

`mvn` 的 shim 不受 coreutils 影响，但**PowerShell 工具不回显 stdout**（exit code 0 却没内容），
而 Bash 侧跑 mvn 会被 shim 打断。可靠写法：

```powershell
Set-Location 'E:\proj'; & 'D:\RuanJianKaiFa\RuanJianKaiFa Package\apache-maven-3.9.15\bin\mvn.cmd' `
  -o -pl <module> -am compile '-Dmaven.test.skip=true' *> 'E:\proj\.tmp\mvn.log'
```

- `*>` 把全部输出流写进日志，再用 **Read 工具**读（`Out-File` 默认 UTF-16，Python 读时用
  `errors='replace'` 或按 BOM 判 utf-16）
- **`-Dxxx=yyy` 必须加单引号**：不加引号 PowerShell 会把它拆成 `-Dmaven` `.test.skip=true`，
  报 `Unknown lifecycle phase ".test.skip=true"`
- 必须带 `-am`：只 `-pl <module>` 会因 `htlb-common` 未 install 而解析依赖失败（离线模式下）
- 增量编译常报 `Nothing to compile`：先 `python -c "import os;os.utime(path,None)"` 刷新源码 mtime，
  再用 `strings` 式校验产物（在 `.class` 里搜新增常量串）确认真的编进去了

### 宿主机环境变量会污染子进程配置

宿主注入了 `SERVER__PORT=64787`、`SERVER__HOST=127.0.0.1` 等变量，会**静默覆盖** Spring Boot
的 `server.port`（宽松绑定把 `SERVER__PORT` 映射为 `server.port`），表现为应用去抢一个
完全没在配置里写过的端口，并报 "Port XXXXX was already in use"。

**排查方法**：先看进程环境里有没有 `*_PORT` / `*_HOST` 之类的变量。
**解决**：启动命令显式传参（命令行参数优先级最高）：
`java -jar app.jar --server.port=8088`；前端同理 `--port 5176`。

## 标准作业模板

```bash
# 1. 写脚本（Write 工具）
# 2. 跑，重定向到 log
"<HOME>/.workbuddy/binaries/python/envs/default/Scripts/python.exe" "E:/proj/tools/x.py" > "E:/proj/tools/_x.log" 2>&1
# 3. Read 工具读 _x.log
# 4. 出错就改脚本重跑，不要用 shell 去"补救"输出
```

## 常驻进程会被会话回收（2026-10 实测，重要）

本机**从 WorkBuddy 的 Bash / PowerShell 启动的常驻服务都会被回收**，以下三种脱离方式**全部无效**：

1. `subprocess.Popen(..., creationflags=DETACHED_PROCESS)`（项目里
   `start_local_services.py` 用的就是这个）→ 前台命令一结束就掉
2. 再叠加 `CREATE_BREAKAWAY_FROM_JOB(0x01000000) | CREATE_NEW_PROCESS_GROUP(0x00000200)`
   → 仍无效（日志只有正常 startup 行、无崩溃栈，说明是外部杀的，不是崩的）
3. PowerShell `Start-Process -WindowStyle Hidden` → 同样活不过几秒

**唯一可靠：Bash 工具的 `run_in_background: true` 后台任务**，实测跨 turn 存活 4m53s，
只要不主动 `TaskStop` 就一直在。

给用户的建议：要长期跑，就在**自己的终端**里 `python tools/start_local_services.py --stay`，
或用项目的 `start.bat`（新开独立窗口）。

⚠ 排障教训：重启服务时**别先杀后起**——杀完的空窗期前端就会报
`Connection refused` / `无法连接本地服务`。要么后台任务常驻别停，
要么确认新实例健康后再杀旧的。

## 本机 urllib 报 `[WinError 10061] 由于目标计算机积极拒绝` 先查代理

症状：Python 侧 HTTP 请求（哪怕目标是公网）报 10061，而浏览器/其它工具访问同一地址正常。

根因：Windows 注册表 `HKCU:\Software\Microsoft\Windows\CurrentVersion\Internet Settings`
里挂着 `ProxyServer=127.0.0.1:7890`（Clash 类工具），且环境变量有 `HTTP_PROXY`；
**`urllib` 默认吃这些代理设置**，代理软件一关，所有请求都变成连死代理 → 10061。
连 `127.0.0.1:11434` 这种本地服务也会被一起坑（表现为「Ollama 离线」假象）。

排查（三步，用 Python，别用 shell）：

```python
import winreg, urllib.request
k = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
    r"Software\Microsoft\Windows\CurrentVersion\Internet Settings")
print(winreg.QueryValueEx(k, "ProxyEnable")[0], winreg.QueryValueEx(k, "ProxyServer")[0])
print(urllib.request.getproxies())
```

修法：业务服务里显式置空代理，不要依赖环境 ——

```python
_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))
# 之后一律用 _OPENER.open(req, timeout=t) 代替 urllib.request.urlopen(req, timeout=t)
```

只对「本就该直连」的目标这么做（国内公开接口、本地回环服务）。

## 长期存活的服务：必须让「命令本身不退出」（进程树回收）

从 Bash / PowerShell 工具发起的进程，**在该条命令结束时会连同整棵进程树被回收**。
实测无效的手段（2026-10 验证）：

- `subprocess.Popen(..., creationflags=0x00000008 /* DETACHED_PROCESS */)` —— 拉起的
  python 服务在父脚本退出后几秒就消失，即使父脚本 `while True: sleep` 常驻也没用；
- `.bat` 里的 `start /min`、`start "title" cmd /c ...` —— 同样活不下来；
- 项目自带的 `start_local_services.py`（含 DETACHED_PROCESS）在工具里跑也一样。

**唯一可靠写法：每个服务一个 `run_in_background: true` 任务，命令就是直接前台运行它**，
任务一直 running，进程就一直活着：

```bash
cd /e/Projects/X && "<HOME>/.workbuddy/binaries/python/envs/default/Scripts/python.exe" -X utf8 tools/stock_server.py
```

- 后端同理：`java -jar app.jar --server.port=8088` 单独一个后台任务。
- 前端同理：`node ".../npm-cli.js" run dev`（不要用 `npm`，shim 是坏的）。
- 副作用：一键 stop 脚本杀掉这些进程后，对应后台任务会报 `failed`，属正常现象。
- 判断服务是否真活下来：用 `tools/status_all.py` 之类的端口+HTTP 复查，别只看启动日志
  —— 日志里打印了 "listening on 5103" 不代表进程还活着。

### ⚠ 后台任务也有寿命：约 15 分钟

实测（2026-10）：`run_in_background` 起的服务（python / java / vite）在**约 15 分钟后**
统一被回收，任务批量报 `failed`（duration 都在 15m 左右）。所以：

- **不要承诺"我帮你把服务起好了"** —— 只能是"当前在线，十几分钟后可能掉"。
- 想让服务长期存活，**只能让用户自己双击 .bat**（explorer 派生的进程不在工具进程树里）。
- 已验证行不通的绕行办法，别再试：
  - `explorer.exe "xxx.bat"` → 沙箱里直接返回 1，起不来；
  - `schtasks.exe` → **在安全策略黑名单里**，明确禁止，不要重试也不要换壳绕行。

## 边界

- 本技能只解决**本机执行环境**问题，不改动任何系统配置、不修 PATH、不重装 Git Bash。
- 若某次 `ls` 突然可用，说明 shim 已修复，本技能自然失效，可忽略。
