---
name: cue4parse-acl-natives-mingw
description: 在 Windows 无 MSVC/无 VS 环境下，让 CUE4Parse 能解压 UE 的 ACL 压缩动画（AnimSequence），即编译 CUE4Parse-Natives.dll。当导出 UE pak 时动画报 "CompressedDataStructure 为 null"、"Unknown bone compression codec"、"DllNotFoundException: CUE4Parse-Natives"、"BadImageFormatException 0x8007000B"、或构建日志出现 "CUE4Parse-Natives build failed. Continuing without it" 时使用。含 MinGW-w64 便携安装、ACL 子模块克隆、cmake 静态链接、以及 UAnimSequence.cs 的 ACL 回退补丁。
agent_created: true
version: 0.1.0
status: beta
---

# CUE4Parse ACL 原生库构建（Windows / 无 MSVC）

## Overview

UE 使用 ACL 插件压缩骨骼动画时，CUE4Parse 的 ACL 解压**必须经过原生库**
`CUE4Parse-Natives.dll`（`nAllocate` / `nDeallocate` / `nCompressedTracks_IsValid` /
`nTracksHeader_SetDefaultScale` / `nReadACLData`）。托管侧只有 P/Invoke 声明，没有托管解压器。

`CUE4Parse.csproj` 的 `Build-Natives` 目标会调用 cmake，但 **`IgnoreExitCode="true"`**——
cmake 缺失或编译失败只会打印一行 warning，动画导出时才会炸。这是最坑的地方。

本机没有 MSVC / VS，所以走 **cmake + MinGW-w64 (GCC)** 路线。

## 前置：本机 shell 是坏的

Bash 的 coreutils 缺失（见 `win-broken-shell-workaround` 技能），PowerShell 工具 stdout 常为空。
**一律用 Python 脚本 + 输出重定向到日志文件 + Read 工具读取**：

```
& "<HOME>\.workbuddy\binaries\python\envs\default\Scripts\python.exe" "X:\script.py" 2>&1 | Out-File -FilePath "X:\out.log" -Encoding utf8
```

注意：PowerShell 5.1 的 `>` 重定向写 UTF-16（Read 会当成二进制文件拒绝），必须 `Out-File -Encoding utf8`。

## 步骤 1：装 cmake（pip 即可，不用装 VS）

```
pip install cmake   # 落在 <venv>\Scripts\cmake.exe
```

## 步骤 2：便携安装 MinGW-w64（装到 E 盘）

下载 `niXman/mingw-builds-binaries` 的 7z 到 `E:\安装包`，解压到 `E:\Tools\mingw64`：

```
https://github.com/niXman/mingw-builds-binaries/releases/download/13.2.0-rt_v11-rev1/x86_64-13.2.0-release-posix-seh-msvcrt-rt_v11-rev1.7z
```

用 `E:\Tools\7zr.exe x <archive> -oE:\Tools\mingw64 -y` 解压。

**坑：该 7z 内含一层 `mingw64/` 目录**，解压后真实路径是 `E:\Tools\mingw64\mingw64\bin\g++.exe`。
用两次 `os.rename()` 摊平（同盘改名是瞬时的，比移动 1.8 万个文件快）：

```python
os.rename(outer, tmp)                       # mingw64 -> _mingw_tmp
os.rename(os.path.join(tmp, 'mingw64'), outer)
os.rmdir(tmp)
```

最终目标：`E:\Tools\mingw64\bin\g++.exe`、`mingw32-make.exe`。

## 步骤 3：拉 ACL 源码子模块

`CUE4Parse-Natives/CMakeLists.txt` 只有在 `ACL/external/acl/includes` 存在时才 `set(WITH_ACL 1)`：

```bash
cd <repo>/CUE4Parse-Natives/ACL
git clone --depth 1 --recurse-submodules --shallow-submodules https://github.com/nfrechette/acl.git external/acl
```

Oodle 源码（`Oodle/external/oodle2/core`）是私有的，拿不到，`WITH_Oodle` 保持关闭即可。

## 步骤 4：cmake 配置 + 编译（关键：静态链接运行时）

```python
env['PATH'] = r'E:\Tools\mingw64\bin' + os.pathsep + env['PATH']
cmake -G "MinGW Makefiles"
      -DCMAKE_CXX_COMPILER=E:\Tools\mingw64\bin\g++.exe
      -DCMAKE_BUILD_TYPE=Release
      -DCMAKE_CXX_STANDARD=17
      -DCMAKE_SHARED_LINKER_FLAGS=-static-libgcc -static-libstdc++ -static
      ..
cmake --build . --config Release --target install
```

- 必须显式指定 MinGW 生成器，否则 Windows 上 cmake 默认找 VS，找不到就失败。
- **必须静态链接**。否则 DLL 会 import `libstdc++-6.dll`（MinGW 运行时），而该 DLL 不在
  应用目录内，.NET 侧 P/Invoke 会抛 `BadImageFormatException (0x8007000B)`，
  看起来像"架构不匹配"，实际是依赖缺失——极易误判，先 `objdump -p` 看 import 表。
- `install()` 目标是绝对路径，产物落在
  `CUE4Parse-Natives/bin/Release/CUE4Parse-Natives.dll`（约 100 KB）。
- `CMAKE_C_COMPILER` 会报 unused 警告（项目只声明了 CXX），忽略。

### 验证

```bash
E:\Tools\mingw64\bin\objdump.exe -f <dll>     # 必须是 pei-x86-64
E:\Tools\mingw64\bin\objdump.exe -p <dll>     # DLL Name 只应有 KERNEL32.dll / msvcrt.dll
```

导出符号应包含：`IsFeatureAvailable`、`nAllocate`、`nDeallocate`、
`nCompressedTracks_IsValid`、`nTracksHeader_SetDefaultScale`、`nReadACLData`。

## 步骤 5：dotnet build 时带上工具链 PATH

`CUE4Parse.csproj` 的 `Exec` 直接跑 `cmake`，只认 PATH。构建脚本要注入环境：

```python
env['PATH'] = os.pathsep.join([
    r'E:\Tools\mingw64\bin',
    r'<HOME>\.workbuddy\binaries\python\envs\default\Scripts',  # cmake.exe
    env['PATH'],
])
subprocess.run([DOTNET, 'build', PROJ, '-c', 'Release'], env=env)
```

只有 `$(CMakeExitCode) == '0'` 时才会把 DLL 作为 `Content` 复制到输出目录
（`bin/Release/net10.0/CUE4Parse-Natives.dll`）。构建完务必确认该文件存在。

## 步骤 6：UAnimSequence.cs 的 ACL 编解码回退补丁

即使库就绪，UE 包里的 `BoneCompressionSettings` 常指向插件资源
（如 `/ACLPlugin/ACLAnimBoneCompressionSettings`），**插件资源不随 pak 导出**，
`Load<UAnimBoneCompressionSettings>()` 返回 null → 编解码器留空 →
`CompressedDataStructure` 为 null → 动画导出失败。

在 `SerializeCompressedData3` 里补两条回退（`CUE4Parse/UE4/Assets/Exports/Animation/UAnimSequence.cs`）：

1. `boneCompressionCodec == null` 时，若 `BoneCompressionSettings?.Name` 或
   `BoneCodecDDCHandle` 以 `ACL` 开头（`StartsWith("ACL", OrdinalIgnoreCase)`），
   改用 `new UAnimBoneCompressionCodec_ACLSafe()`。
2. `else if (serializedByteStream.Length > 0)` 分支里，原先只打 warning 就放弃，
   同样加 ACL 名猜测回退。

## 排查顺序（按成本从低到高）

1. `CompressedDataStructure` 为 null → 编解码器没解析出来 → 打补丁（步骤 6）。
2. `nAllocate` 抛 `DllNotFoundException` → 原生库没进输出目录 → 步骤 5。
3. `nAllocate` 抛 `BadImageFormatException 0x8007000B` → `objdump -p` 看依赖 → 步骤 4 静态链接。
4. 构建日志出现 `CUE4Parse-Natives build failed` → 缺 cmake 或生成器选错 → 步骤 1/4。

## 实测结果

DeconstructionSim（UE 5.3）导出：2 个网格 GLB（427 / 286 骨骼，149 个 morph target）
+ 4 张 BaseColor 贴图 + 材质 JSON + 6 个 `.psa`（ActorX）+ 6 个 `.ueanim`（UEFormat），
共 32 个文件 / 42.9 MB，0 失败。
