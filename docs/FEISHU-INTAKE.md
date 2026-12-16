# FEISHU-INTAKE — 飞书笔记整理与技能映射

> 来源文档：https://lcngyj8qhz8s.feishu.cn/wiki/NkaSwUYe6iObJQkRYH6cmiJXn8H
> 文档标题：cinematic-scroll-story：电影感滚动叙事网站 Skill（12 月 12 日修改）
> 读取日期：2026-12-16

这份文档不是一堆零散技巧，而是**一个主 Skill + 六个可独立复用的功能模块**。本仓库按功能把它们拆成 6 条技能分支，避免把"安装 / 写主题 / 选立体感 / 预览 / 发布"这类高频动作埋在一篇长文里。

---

## 1. 文档原文要点（逐节摘录口径）

| 文档小节 | 讲了什么 | 映射到技能 |
| --- | --- | --- |
| 开头 / 链接 | AI Skill + 开箱即用网页模板；滚动推进场景、超大标题拼合、角落读数；MIT、无需构建、零依赖；仓库与四个在线演示 | `cinematic-scroll-story` |
| 下载 Skill 压缩包 / 最新更新 | 沙暴、升空、穿越三种新转场；中英文 README；一句话安装 | `cinematic-scroll-story`、`skill-one-line-installer` |
| ⚡ 最省事：让 AI 自己装 / 🛠 手动安装 | 一句话安装；npx；Claude Code；Codex；Cursor；只能聊天的模型用 PROMPT.md 回退 | `skill-one-line-installer` |
| 👀 两分钟看到效果 | ZIP → 双击 index.html；带图片/视频要 `python -m http.server 8000`；Windows 地址栏 `cmd` 技巧 | `cinematic-site-preview` |
| 🚀 做第一个网站 / ✏️ 自己动手改 | 需求要说清主题、品牌、事实；`theme.js` 是唯一事实来源；章节字段、中文 2–4 字/行、空白页查 Console | `cinematic-theme-authoring` |
| 🎚 三档立体感 | 2D / 2.5D / 3D；3D 是预渲染视频、不能环视；2.5D 是平面分层移动 | `cinematic-depth-planner` |
| 🌐 发布上线 | 上传 `assets/template` 内容到 GitHub Pages / Netlify / Vercel / Cloudflare Pages；删除未用示例，大漠+森林约 35 MB | `cinematic-static-publish` |
| ❓ 常见问题 | 不会代码、免费接单、黑屏、python 不识别、改了没变化、手机竖屏与减少动态 | `cinematic-site-preview` |
| 📁 仓库结构 / ⚠️ 注意 | SKILL.md / README / references / scripts / assets；版权与素材来源；不要仿冒品牌 | 全部技能的 `references/PROVENANCE.md` |
| ⭐ 支持一下 / 🧰 更多工具 | GitHub star；另有一篇 CCZU 一键校园网，其余工具陆续更新 | 未收录（另一篇文档，内容未提供） |

> 文档中部分内容是表格或嵌入卡片，复制出来显示为「暂时无法在飞书文档外展示此内容」。这部分已用上游 MIT 仓库 README 的对应表格与文件清单补齐，来源在 `cinematic-scroll-story` 分支的 `references/` 中。

---

## 2. 本次新增的 6 条技能分支

| 分支 | 解决什么 | 主要输入 | 主要输出 |
| --- | --- | --- | --- |
| `skill/cinematic-scroll-story` | 从零做滚动叙事网站（主技能包） | 主题 + 事实 + theme.js | 静态站点 |
| `skill/skill-one-line-installer` | 把 GitHub Skill 装进不同助手 | Skill 仓库 URL + 助手类型 | 已安装目录 + 会话指引 |
| `skill/cinematic-theme-authoring` | 写主题与章节、HUD、转场、中文排版 | 主题 + 事实 | theme.js |
| `skill/cinematic-depth-planner` | 选 2D/2.5D/3D 档位并备素材 | 章节大纲 + 档位 | 分层图 / 预渲染视频 / Blender 脚本 |
| `skill/cinematic-site-preview` | 本地预览与排障 | 静态目录 | localhost 预览 + 排障结论 |
| `skill/cinematic-static-publish` | 静态托管发布与素材清理 | 站点目录 + 平台 | 公网 URL + 发布清单 |

---

## 3. 合规与边界

- 上游 `cinematic-scroll-story` 采用 MIT 许可；本仓库只 vendored **文本与模板代码**，不 vendored 大体积图片/视频。
- 文档里的大漠/森林素材由 OpenAI 图像工具生成，字体来自 Google Fonts（OFL）；这些第三方素材保留原许可，不做再分发。
- 版式与节奏灵感来自 ibiCash 官网，但代码与文案独立编写；不得用模板仿冒他人品牌。
- 3D 章节是预渲染视频，访客不能实时环视——这是能力边界，不是实现缺陷，必须在交付说明里写清。
- 采集到的文档内容只做结构化整理与摘要引用，未做全文镜像；原文版权归作者所有。

---

## 4. 复核方式

```bash
git fetch origin skill/cinematic-scroll-story:skill/cinematic-scroll-story
git checkout skill/cinematic-scroll-story
cat skills/cinematic-scroll-story/SKILL.md
cat skills/cinematic-scroll-story/references/FEISHU-SOURCE.md
cat skills/cinematic-scroll-story/references/PROVENANCE.md
```
