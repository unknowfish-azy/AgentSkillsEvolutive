---
name: cinematic-site-preview
description: 本地预览零依赖叙事站并处理黑屏、python 命令缺失、改动不刷新、手机竖屏与减少动态效果。
version: 0.1.0
status: beta
---

# Cinematic Site Preview

> 版本 v0.1.0 ｜ 分支 `skill/cinematic-site-preview` ｜ 来源：飞书文档「👀 两分钟看到效果 / ❓ 常见问题」

零依赖静态站的本地预览与排障。目标是在发布前确认"每一章都能滚、标题能拼、HUD 会变"。

## 什么时候用

- 刚拿到模板，想两分钟看到效果。
- 大漠/森林页面黑屏、没有图片；`python` 不识别；改了没变化。
- 要检查手机竖屏与"减少动态效果"。

## 什么时候不要用

- 线上部署（交给 `cinematic-static-publish`）。
- 需要构建步骤的前端项目。

## 步骤

1. **最快路径**：下载 ZIP → 解压 → 打开 `assets/template/index.html` → 滚轮/方向键翻页。看到的是深海 2D 示例。
2. **带图片/视频的章节**：在 `assets/template` 里开终端，运行：
   ```bash
   python -m http.server 8000
   # Windows 也可：py -m http.server 8000
   # macOS / Linux：python3 -m http.server 8000
   ```
   浏览器访问 `http://localhost:8000`（可加 `?theme=desert` / `?theme=forest` / `?theme=tea`）。
3. **停止**：终端按 `Ctrl + C`。
4. **Windows 小技巧**：在文件夹地址栏输入 `cmd` 回车，终端直接开在正确位置。

## 排障表

| 现象 | 处理 |
| --- | --- |
| 大漠/森林黑屏、无图 | 直接双击打开了文件；改用本地服务器 |
| 找不到 `python` | Windows 用 `py -m http.server 8000`；macOS 用 `python3`；或重装 Python 勾选 Add to PATH |
| 改了没变化 | Windows `Ctrl + F5`；macOS `Cmd + Shift + R` |
| 页面空白 | 按 F12 看 Console，通常是 `theme.js` 漏逗号/引号 |
| 手机显示异常 | 竖屏会裁场景两侧，实机检查；开启"减少动态效果"会退化为普通滚动 |

## 铁律

- 不用"能打开"代替"逐章检查"；至少抽查每章 early / click / mid / late 四帧。
- 本地服务器只在需要时启动，用完关闭。
- 预览结论写清浏览器、端口、主题参数与是否使用本地服务器。
