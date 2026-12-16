# 路由自学习记录

规则：每次路由任务结束后追加一条。格式：`日期 | 任务特征 | 选择 | 结果 | 教训`。
选择记 A/B/C（对应路由表的行），便于统计哪条规则最常命中、哪条最容易失败。

---

## 初始化已知事实（2026-11-21）

- 2026-11-21 | 环境盘点 | 未选工具 | 完成 | `sqlmap` / `hydra` / `mitmproxy` 三个目录是空的；`x64dbg` 在 `E:\Tools\x64dbg` 而非 `03-逆向`；`nmap` 实际靠 scoop shim，`E:\Tools\01-渗透\nmap\nmap-7.92\` 缺 `nmap.exe`。
- 2026-11-21 | MCP 连通性核查 | 未选工具 | 完成 | filesystem / memory / sequential-thinking 服务器本身握手正常，但当前会话未加载其工具；ghidra、wireshark 的工具可见。判定含中文的 JSON 必须读原始字节，PowerShell 5.1 的 `Get-Content` 会按 GBK 误解码 UTF-8。
- 2026-11-21 | 技能格式学习 | 未选工具 | 完成 | 技能放 `<SKILLS_HOME>\<name>\`，`SKILL.md` frontmatter 需含 `name` / `description`；详细数据拆到同目录附属 md，主文件只放触发条件与决策顺序。

---

## 任务记录

<!-- 新记录追加到此处下方，最新在底部 -->

| 日期 | 任务特征 | 选择 | 结果 | 教训 |
|---|---|---|---|---|
| 2026-11-21 | 建立路由技能 | — | 完成 | 首版路由表基于实测入口，未确认项已标"部分"或"未就绪" |
| 2026-11-25 | DSH 报错定位（提示词变量未注册） | 通用/本地文件检索 | 完成 | 对照截图报错与本机 profile：desktop 仍装 dsh-purge 1.1.71（目标 0.2.0），硬编码 `{{cwd}}`；仓库已是 1.1.78 并带静态回退。版本错配是根因。 |
| 2026-11-25 | desktop profile 升级 dsh-purge 至 1.1.78 | 通用/本地文件替换 + CLI apply | 完成 | 先备份到 <PROJECTS>\dsh-purge-backups\20261125-183148；把 `.agent-presets/aipj-purge/dsh-purge-master` 源替换为 E 仓库 1.1.78，symlink 不变；补写 profile body insert；CLI apply 后 0 pending，版本戳改为 apply:1.1.78。自动重启调度被 schtasks 黑名单拦截，需用户手动完全退出重开。 |
| 2026-11-25 | 向 DSH 桌面窗口发测试消息 | GUI 自动化 | 未完成 | 当前工具进程不在交互桌面会话：GetForegroundWindow=0，SetForegroundWindow 失败；SendKeys/UIAutomation 的 COM/.NET 入口被安全策略拦截。headless 替代路径因缺 deepseek key / longcat adapter 不可用。需用户在窗口内手动发送。 |
| 2026-11-26 | DSH“任务已停止”定位与加固 | 会话投影 + HTTP status + 文件检查 | 完成 | 截图中的两次停止发生在 20:28/20:31，对应 dsh-purge 升级过程中的 asar 换包/重启（asar-swap.log 20:31:48–20:32:20 relaunch）；不是新的 `{{cwd}}` 错误。当前 1.1.78、0 pending、asar 已解包、无计划任务。已在 desktop profile 用户层显式关闭 autoApplyOnStart/autoUpdateOnStart，并把遗留重启脚本移到 <PROJECTS>\dsh-purge-backups\20261126-084243。 |
