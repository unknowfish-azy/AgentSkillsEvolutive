---
name: cinematic-depth-planner
description: 为滚动叙事章节选择 2D / 2.5D / 3D 三档立体感，并准备分层素材或 Blender + ffmpeg 预渲染镜头。
version: 0.1.0
status: beta
---

# Cinematic Depth Planner

> 版本 v0.1.0 ｜ 分支 `skill/cinematic-depth-planner` ｜ 来源：飞书文档「🎚 三档立体感」+ 上游 references/

同一个网站的不同章节可以混用三档立体感。这个技能负责选档、备素材、渲染 3D 镜头。

## 什么时候用

- 章节需要"更立体"但不想全场 3D。
- 需要给 AI 生图工具写分层素材提示词。
- 需要用 Blender + ffmpeg 预渲染滚动运镜视频。

## 什么时候不要用

- 访客必须能实时自由环视（本方案的 3D 是预渲染视频，做不到）。
- 只想做纯 2D 代码动画。

## 三档

| 档位 | 需要什么 | 得到什么 | 依据 |
| --- | --- | --- | --- |
| 2D | 无额外依赖 | 代码绘制的动画场景 | 直接编辑 `theme.js` |
| 2.5D | 任意 AI 生图工具 | 背景/中景/前景分层，按不同速度移动 | `references/asset-prompts.md` |
| 3D | Blender + ffmpeg | 真实运镜，由滚动驱动，预渲染为视频 | `references/blender-3d.md`、`scripts/` |

## 流程

1. 按章节逐一判定档位：开场/信息章用 2D，氛围章用 2.5D，重点章用 3D。
2. 2.5D：用分层提示词生成前/中/后景，透明背景、层次清晰、光照一致。
3. 3D：用 `scripts/dune_flight.py` / `valley_flight.py` 作为起点，确认场景与相机路径后渲染，再用 ffmpeg 输出 WebM/MP4。
4. 在 `theme.js` 的 `scene` / `transition` 中引用对应素材与转场。
5. 记录素材来源、生成工具、渲染参数与文件大小；体积过大时优先压缩或降档。

## 铁律

- 明确告诉用户：3D 章节是预渲染视频，访客不能环视。
- AI 生成素材与示例素材必须标注来源；不得声称拥有版权。
- 不把演示渲染当成真实产品镜头；保留 `DEMO` / `预渲染` 标识。
- 原始素材只读，渲染产物写独立运行目录。
