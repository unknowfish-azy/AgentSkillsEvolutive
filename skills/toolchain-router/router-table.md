# 工具链路由表

> 验证日期：2026-11-21。状态标记：**就绪** = 入口已实测存在；**部分** = 有替代入口但非最优；**未就绪** = 需补装。
> 原则：合并同类项，能一个 MCP 覆盖的不要装三个桥接器。

## 一、逆向工程

| 任务特征 | 首选 | 入口 | 备选 | 状态 |
|---|---|---|---|---|
| 原生 exe / dll 反编译（交互） | Ghidra 12.1.4 | `E:\Tools\Ghidra\ghidra_12.1.4_PUBLIC\ghidraRun.bat` | ghidra MCP（已连接，无需开 GUI） | 就绪 |
| 原生批量 / 无界面分析 | Ghidra headless | `E:\Tools\Ghidra\ghidra_12.1.4_PUBLIC\support\analyzeHeadless.bat` | — | 就绪 |
| 安卓 APK 反编译（交互） | jadx 1.5.7 | `E:\Tools\03-逆向\jadx\jadx-gui-1.5.7.exe` | `java -jar E:\Tools\03-逆向\jadx\lib\jadx-gui-1.5.7-all.jar` | 就绪 |
| APK 资源 / Manifest / 回编译 | apktool | `E:\Tools\03-逆向\apktool\apktool.bat` | — | 就绪 |
| .NET 程序集 | dnSpy | `E:\Tools\03-逆向\dnSpy\dnSpy.exe` | `E:\Tools\03-逆向\dnSpy\dnSpy.Console.exe`（无界面） | 就绪 |
| 动态调试 x86 / x64 | x64dbg | `E:\Tools\x64dbg\release\x96dbg.exe` | 同目录 `x32\x32dbg.exe` / `x64\x64dbg.exe` | 就绪 |
| 加壳 / 编译期检测 | Detect It Easy | `E:\Tools\03-逆向\DIE\die.exe` | `diec.exe`（CLI） | 就绪 |
| 二进制差异比对 | DiE / Ghidra VersionTracking | 同上 | Ghidra 内置 Version Tracking | 部分 |
| 游戏资产 / UE 资源 | FModel | `E:\Tools\FModel\FModel.exe` | `E:\Tools\UModel\umodel.exe` | 就绪 |
| 逆向全链路统一入口 | rea 6.5.0 | MCP 已接入（207 工具，待重启生效）<br>CLI：`rea <子命令>` | Ghidra / jadx 单点 | 就绪 |
| 汇编 / 反编译（轻量） | radare2 | `E:\Tools\03-逆向\radare2\` 或 `radare2-new\` | — | 部分 |

> 注意：`x64dbg` 实际在 `E:\Tools\x64dbg\`，**不在** `03-逆向` 下。

## 二、渗透与攻防

| 任务特征 | 首选 | 入口 | 备选 | 状态 |
|---|---|---|---|---|
| Web 代理 / 抓包改包 | BurpSuite Community | `E:\Tools\01-渗透\BurpSuite\BurpSuite.bat` | mitmproxy（**未装**） | 部分 |
| 端口 / 服务扫描 | nmap | `nmap`（scoop shim，已在 PATH） | `E:\Tools\01-渗透\nmap\nmap-7.92\`（目录不完整，缺 nmap.exe） | 就绪 |
| 目录 / 敏感文件爆破 | dirsearch 0.5.0 | `E:\Tools\01-渗透\dirsearch-new\dirsearch-v0.5.0-windows-x64-threaded-portable\dirsearch.cmd` | `E:\Tools\01-渗透\ffuf\ffuf.exe` | 就绪 |
| HTTP 模糊测试 / 参数爆破 | ffuf | `E:\Tools\01-渗透\ffuf\ffuf.exe` | dirsearch | 就绪 |
| SQL 注入 | sqlmap 1.10.11 | `E:\Tools\uv-tools\bin\sqlmap.exe` | 手工 + Burp | 就绪 |
| 在线口令爆破 | hydra | — | hashcat / john（离线）、medusa | **未就绪**（Windows 无官方构建，来源可信度低，暂不装） |
| 离线口令破解 | hashcat | `E:\Tools\hashcat\hashcat.exe` | `E:\Tools\john\run\john.exe` | 就绪 |
| 抓包分析 / 协议取证 | Wireshark / tshark | `E:\Tools\Wireshark\tshark.exe` | wireshark MCP（已连接） | 就绪 |

> 未就绪项补装建议：sqlmap、hydra 走便携二进制；mitmproxy 可用 `uvx` 或独立安装包装到 `E:\Tools\02-爬虫\mitmproxy\`。

## 三、爬虫与数据获取

| 任务特征 | 首选 | 入口 | 备选 | 状态 |
|---|---|---|---|---|
| 中间人代理抓包 | mitmproxy 12.3.1 | `E:\Tools\uv-tools\bin\mitmdump.exe`（无界面，推荐）<br>`E:\Tools\02-爬虫\mitmproxy\mitmweb.bat`（Web UI） | BurpSuite | 就绪 |
| 网页转 Markdown / 结构化 | Firecrawl / Crawl4AI | — | playwright MCP（未加载） | **未就绪** |
| 浏览器自动化取数 | agent-browser | `agent-browser`（npm 全局） | playwright MCP | 就绪 |
| 流量反推 API 定义 | mitmproxy2swagger | — | 手工 + Wireshark | **未就绪** |

> mitmproxy 通过 `uv tool install` 安装，运行环境由 uv 管理，**不要用 `E:\Tools\Python312` 直接跑**（embed 模式会失败）。
> 重装命令：`UV_CACHE_DIR=E:\Tools\uv-cache UV_TOOL_DIR=E:\Tools\uv-tools uv tool install --index-url https://pypi.tuna.tsinghua.edu.cn/simple mitmproxy`

## 四、建模 / CAD / 仿真 / 嵌入式

| 任务特征 | 首选 | 入口 | 备选 | 状态 |
|---|---|---|---|---|
| 参数化机械建模 | build123d | `E:\Tools\cad-env\Scripts\python.exe`（脚本内 import build123d） | — | 就绪 |
| PCB 设计 | KiCad 10.0.8 | `E:\Tools\KiCad\bin\kicad-cli.exe` | GUI：`E:\Tools\KiCad\bin\kicad.exe`；MCP `kicad_cli` | 就绪 |
| 三维建模 / 动画 | Blender 5.2.3 | `E:\Tools\Blender\blender-5.2.3-windows-x64\blender.exe` | blender MCP | 就绪 |
| 机器人 / 物理仿真 | gymnasium + MuJoCo | `E:\Tools\sim-env\sim-python.bat` | 直接调 `E:\Tools\sim-env\sim-python.py` | 就绪 |
| 单片机固件开发 | PlatformIO Core 6.2.0 | `E:\Tools\platformio-env\Scripts\pio.exe` | MCP `pio_run` | 就绪 |
| 51/ARM 单片机开发 | Keil MDK-ARM Lite 5.39 | `E:\Tools\05-嵌入式开发\Keil_v5\UV4\UV4.exe` | MCP `keil_build` | 就绪（Lite 32KB 限制） |
| STM32 配置/代码生成 | STM32CubeMX 6.15.0 | `E:\Tools\05-嵌入式开发\STM32CubeMX\STM32CubeMX.exe` | — | 就绪 |
| 串口/SSH 终端调试 | MobaXterm 24.3 / FinalShell | `E:\Tools\05-嵌入式开发\{MobaXtermPro,finalshell}\` | MCP `serial_list` / `serial_write` | 就绪 |
| SWD/JTAG 烧录 | J-Link / ST-Link | `E:\Tools\05-嵌入式开发\Keil_v5\ARM\{Segger\JLink.exe,STLink\ST-LinkUpgrade.exe}` | MCP `jlink_script` | 就绪 |
| 嵌入式统一入口 | MCP `embedded-tools` | 7 工具：doctor / keil_build / pio_run / kicad_cli / jlink_script / serial_list / serial_write | — | 就绪 |
| 视频 / 图片处理 | ffmpeg | `E:\Tools\ffmpeg-shared\` | imageio-ffmpeg（sim-env 内） | 就绪 |

> 仿真脚本里 import 的是 `E:\Tools\sim-env\Lib\site-packages`，必须走 `sim-python.py` 包装脚本，直接调 Python 会因 embed 模式失败。

## 五、AI 编码与本地模型

| 任务特征 | 首选 | 入口 | 备选 | 状态 |
|---|---|---|---|---|
| 终端 Agent（多子代理 / 大上下文） | Claude Code | `claude` | `codex` / `opencode` | 就绪 |
| 终端 Agent（省 token，Rust） | Codex CLI | `codex` | `opencode`（支持 Ollama 本地模型） | 就绪 |
| Git 原生结对编程 | Aider | `E:\Tools\Aider\venv\Scripts\aider.cmd` | — | 就绪 |
| 本地大模型推理 | Ollama | `http://127.0.0.1:11434` | 模型在 `E:\Tools\ollama\models\` | 就绪 |
| AI 工具链脚本宿主 | Node 22.22.2 | `<HOME>\.workbuddy\binaries\node\versions\22.22.2-6\node.exe` | 全局 npm | 就绪 |

## 六、通用

| 任务特征 | 首选 | 入口 | 状态 |
|---|---|---|---|
| 文件 / 压缩 | 7-Zip | `E:\Tools\7-Zip-Full\` | 就绪 |
| 进程排查 | ProcessExplorer | `E:\Tools\ProcessExplorer\` | 就绪 |
| 截图 / 屏幕标注 | gInk / ZoomIt | `E:\Tools\gInk\` / `E:\Tools\ZoomIt\` | 就绪 |
| 画板 | OpenBoard | `E:\Tools\OpenBoard\` | 就绪 |
| Python 脚本执行（通用） | `E:\Tools\Python312\python.exe` | 注意 embed 模式，隔离场景用专用包装脚本 | 就绪 |

## 待补装清单

1. `hydra` — Windows 无官方二进制，社区构建来源可信度低，暂不安装；在线爆破可用 medusa 或 Python 库替代。
2. Firecrawl / Crawl4AI 类网页结构化工具 — 可选；也可用 playwright MCP 或 rea 的内置网站分析覆盖。
3. `mitmproxy2swagger` — 可选，抓包反推 API 定义。

## 已补装（2026-11-21）

| 工具 | 版本 | 位置 | 方式 |
|---|---|---|---|
| mitmproxy | 12.3.1 | `E:\Tools\uv-tools\bin\` | `uv tool install`，缓存 `E:\Tools\uv-cache` |
| sqlmap | 1.10.11 | `E:\Tools\uv-tools\bin\` | 同上 |

> `E:\Tools\Python312` 是 embed 模式（存在 `python312._pth`），**不把当前目录加入 `sys.path`**，直接跑 sqlmap.py 会报 "wrong installation detected"。Python 写的工具一律走 uv 独立环境或专用包装脚本。
