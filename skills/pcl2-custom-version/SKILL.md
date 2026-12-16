---
name: pcl2-custom-version
description: 把任意 Java 程序（内部 Web 平台、脚本编排器、运维面板）包装成 PCL2（我的世界启动器）版本列表里可一键启动的“游戏版本”。当需要在 PCL2 里一键拉起非 Minecraft 的 Java/多进程应用时使用。
agent_created: true
version: 0.1.0
status: beta
---

# 把任意 Java 程序做成 PCL2 版本

## 何时用

需要在 PCL2（Plain Craft Launcher 2）里一键启动一个非 Minecraft 的应用时。
PCL2 本质不是游戏，是「环境准备器 + 进程拉起器」，所以能拿来当通用启动器用。

## 原理

PCL2 启动一次「游戏」只做三段：

1. 读 `.minecraft\versions\<id>\<id>.json`
2. 按 Maven 坐标把 `libraries` 里的 jar 拼成 classpath（`组名(点转斜杠)/构件名/版本/构件名-版本.jar`）
3. 拼 `javaw.exe <JVM参数> -cp <classpath> <mainClass> <游戏参数>` 并启动

所以只要 `mainClass` 指向自己的类，PCL 就会正常拉起你的程序。

## 步骤

1. **写启动器 jar**：无第三方依赖，`javac --release 17` + `jar --create --main-class` 即可，不要引 maven。
2. **写 version.json**，`mainClass` 指向启动器，`libraries` 填自己的 jar。
3. **算真实 sha1/size**：PCL 会校验每个 library，值不对直接报「缺少文件」。用安装脚本现算，别手填。
4. **放空资源索引**：`assets\indexes\<assetIndex.id>.json` 写成 `{ "objects": {} }`，否则 PCL 会去联网下载资源。
5. **装进版本目录**：`versions\<id>\<id>.json` + `versions\<id>\<id>.jar` + `libraries\...`。

## 必须绕开的坑（每条都是实测踩出来的）

| 坑 | 处理 |
|---|---|
| **PCL 版本列表标红「无法识别该版本的 MC 版本号」** | json 必须有 **`clientVersion`** 字段（PCL 专用，值为一个真实 MC 版本号如 `"1.20.1"`），只写自定义 `id` 不够。assetIndex 仍指向自己的空索引即可，PCL 不会因此去下 1.20.1 的资源 |
| **修好 json 后版本仍在「错误的版本」分组** | PCL 把判定结果缓存在 `versions\<id>\PCL\Setup.ini` 的 `State` 键（枚举：0=Error，1=Original），启动时直接读缓存不重查。修好 json 后**重启 PCL** 或删掉该 `PCL` 缓存文件夹即可。State 已变 1 但 UI 分组没刷新时，也是再重启一次 |
| **启动报「找不到或无法加载主类」ClassNotFoundException** | 新版 MC 分支下 PCL **不自己加 `-cp`**，它只替换版本 json `arguments.jvm` 里的占位符。json 必须写 `"arguments": { "game": [], "jvm": ["-cp", "${classpath}"] }`，否则 java 没有 classpath。`game` 留空即可，PCL 会补自己的参数 |
| PCL 校验 library 的 sha1/size | 安装脚本现算，重新打包后必须重跑安装 |
| `assetIndex` 缺文件会触发联网下载 | 给空 `objects` 索引，并把 sha1/size 填进 json |
| PCL 一定传 `--username` / `--version` / `--gameDir` | `main` 必须吞掉所有未知参数，任何「未知参数报错」的实现都会被判启动失败 |
| PCL 用 **javaw** 启动，没有控制台 | 日志必须落盘；错误要弹窗（JOptionPane），不能只 print |
| 退出码非 0 会被判「游戏崩溃」 | 正常结束必须 `System.exit(0)` |
| PCL 挑的 JDK 可能是 8 | json 里声明 `javaVersion.majorVersion`；业务进程用自己探测到的 JDK 另起，别依赖 PCL 给的 JVM |
| **PowerShell `Start-Process` 在本机会失败** | 本机同时存在 `HTTP_PROXY` 与 `http_proxy`（仅大小写不同），`Start-Process` 构造环境变量时抛 `ArgumentException`。改用 `cmd /c start "title" /min /d <dir> <exe> <args>`；代价是拿不到子进程 PID，收尾改用「按端口查 PID → `taskkill /F /T`」 |
| Windows 上 console 子进程会开常驻黑窗 | 同上，用 `start /min`；不要用 ProcessBuilder 直接拉 python.exe/java.exe |
| Java 18+ stdout 默认 UTF-8，Windows 控制台是 GBK | 控制台输出用 `Charset.forName(System.getProperty("native.encoding"))`；日志文件用 UTF-8 |

## 验证

没法替用户点 PCL 界面，但可以跑等价命令行：

```bash
java -cp "<.minecraft>\libraries\<path>\<jar>" <mainClass> --username X --version Y --gameDir Z --dry-run
```

给启动器加 `--dry-run` 体检模式（只探测不拉服务），验证成本最低。
已验证等价调用后，仍需让用户在 PCL 里点一次真启动确认。

## 降级方案

PCL 若强制要求 `downloads.client`：把版本 jar 也声明进 `downloads.client`（sha1 正确、url 留空），
启动器发现本地已存在且哈希匹配就跳过下载。

PCL 若仍不认自定义 json：改用「版本设置 → 高级 → 启动前执行命令」，代价是版本必须挂在某个真实 MC 版本下。
