# cue4parse-acl-natives-mingw

> 分支：`skill/cue4parse-acl-natives-mingw` ｜ 版本：v0.1.0 ｜ 状态：beta ｜ 领域：security/reverse

在 Windows 无 MSVC/无 VS 环境下，让 CUE4Parse 能解压 UE 的 ACL 压缩动画（AnimSequence），即编译 CUE4Parse-Natives.dll。当导出 UE pak 时…

## 它解决什么

在 Windows 无 MSVC/无 VS 环境下，让 CUE4Parse 能解压 UE 的 ACL 压缩动画（AnimSequence），即编译 CUE4Parse-Natives.dll。当导出 UE pak 时动画报 "CompressedDataStructure 为 null"、"Unknown bone compression codec"、"DllNotFoundException: CUE4Parse-Natives"、"BadImageFormatException 0x8007000B"、或构建日志出现 "CUE4Parse-Natives build failed. Continuing without it" 时使用。含 MinGW-w64 便携安装、ACL 子模块克隆、cmake 静态链接、以及 UAnimSequence.cs 的 ACL 回退补丁。

## 输入 / 输出

| | 内容 |
| --- | --- |
| 输入 | UE-pak, ACL-compressed-anim, MinGW |
| 输出 | CUE4Parse-Natives.dll, exported-anim |
| 入口 | `SKILL.md` |

## 什么时候用

- 当导出 UE pak 时动画报 "CompressedDataStructure 为 null"、"Unknown bone compression codec"、"DllNotFoundException: CUE4Parse-Natives"、"BadImageFormatException 0x8007000B"、或构建日志出现 "CUE4Parse-Natives build failed. Continuing without it" 时使用。

## 什么时候不要用

- 非 UE 资源
- 无 MinGW 环境下照抄命令

## 关键约束

- unknown 优先：证据不足就输出 unknown / unverifiable，不猜、不补、不四舍五入。
- 证据可追溯：每条结论写清来源、时间、模型/版本与置信度口径，分数不得写成校准概率。
- 不覆盖原始资产：原始文件只读，新产物写独立运行目录。
- 演示不等于真实：演示数据、模拟帧、未接真机的部分必须保留标识。

## 来源与进化

- 原始来源：WorkBuddy 用户技能库（本地入库，未 vendored 外部版权数据）
- 入库路径已脱敏，剔除二进制、缓存与大于 1 MB 的产物；大文件只保留指针。
- 完整做法与脚本见分支 `skill/cue4parse-acl-natives-mingw` 内的 `SKILL.md`。

## 进化记录

| 日期 | 版本 | 变更 |
| --- | --- | --- |
| 2026-12-16 | 0.1.0 | 从本地技能资产登记入库，建立分支与契约卡 |
