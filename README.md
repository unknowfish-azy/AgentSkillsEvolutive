# AgentSkillsEvolutive

> **不断更新 · 持续进化 · 走向 AGI 的 Skills。**
> 主干只放目录与契约，每个技能在自己的分支上迭代、叠加、留痕。

![version](https://img.shields.io/badge/version-1.0.0-blue)
![type](https://img.shields.io/badge/type-agent--skills-purple)
![data](https://img.shields.io/badge/data-local--first-orange)
![upstream](https://img.shields.io/badge/upstream-self--hosted-lightgrey)
![license](https://img.shields.io/badge/license-MIT-green)
![skills](https://img.shields.io/badge/skills-47-brightgreen)

---

## 理念：不断更新，持续进化，走向 AGI

这个仓库不是"技能压缩包"，而是一套**会长大的技能生态**。它按三条信念运作：

1. **不断更新（Continuous Update）** — 技能来自真实任务的复盘，不追新、不堆砌。每次改动都留下日期、版本、原因与影响面；过时的内容移到 `references/archive/`，不直接抹掉历史。
2. **持续进化（Evolution by Accumulation）** — 进化是叠加，不是重写。新能力以新增脚本 / 新增参数进入，旧入口至少保留一个版本周期；主干只登记，分支才是开发现场。
3. **走向 AGI（Toward AGI）** — 单体技能解决单点问题，技能之间靠统一契约互相发现、互相调用。`skills.json` 是"技能地图"，通用契约是"共同语言"：unknown 优先、证据可追溯、不覆盖原始资产、演示不等于真实。AGI 不靠一次惊艳的演示，而靠**可验证、可组合、可长期积累的能力增量**。

一句话：**把每一次做过的活，变成下一次能被 Agent 直接调用的能力。**

---

## 为什么这样设计

普通技能仓库把脚本堆在一个目录里，结果是：入口难找、边界不清、版本互相打架。这里把两件事彻底分开：

| 层 | 放什么 | 谁读 |
| --- | --- | --- |
| `main` | 目录、选择逻辑、调用契约、各技能摘要卡 | Agent 先读，决定用哪个技能 |
| `skill/<name>` | 该技能的完整包：SKILL.md、脚本、references、tests | Agent 确认选中后再切分支读 |

Agent 不需要下载整个仓库来找工具：先看目录，命中格式，再切到对应分支。

---

## 技能目录（Catalog）

共 **47** 个技能：2 个既有稳定技能 + **45 个新增**（37 个来自本机 C/D/E 盘技能资产，6 个由飞书文档《cinematic-scroll-story》按功能模块整理，1 个来自 Prohao42/aimy-skill，1 个由 Leey21/awesome-ai-research-writing 摘要整理）。来源与口径见 [`docs/INVENTORY.md`](docs/INVENTORY.md) 与 [`docs/FEISHU-INTAKE.md`](docs/FEISHU-INTAKE.md)。

| # | 技能 | 一句话作用 | 吃进去 | 吐出来 | 分支 | 入口 | 状态 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `demo-video-director` | 把真实页面录屏剪成带红框箭头、鼠标轨迹、点击环、章节卡、配音与烧录字幕的展示片。 | storyboard.json, screen-recording/webm, still-image/png|jpg | video/mp4 (1920x1080, 30fps, H.264), json/render-report | `skill/demo-video-director` | `scripts/composite.py` | v1.0.0 · stable |
| 2 | `nba-cv-pipeline` | NBA 比赛视频的证据链：骨骼/身份/在场证据 → 数据审计 → 训练派发 → 训练监督哨兵。 | video/mp4, image/frames-dir, labelme/json | jsonl/evidence, json/trajectories, jsonl/presence | `skill/nba-cv-pipeline` | `run_cv_tools.py` | v1.1.0 · stable |
| 3 | `agent-skill-publish-github` | 把本地建好的 Agent Skill / WorkBuddy 技能发布到 GitHub 仓库时使用本技能。产出命名唯一性核验、README.md 仓库说明（12 章结构）、LICENSE 分层、SemVer 版本规范… | skill-directory, SKILL.md, local-docs | repo README, skill.json, LICENSE | `skill/agent-skill-publish-github` | `SKILL.md` | v0.1.0 · beta |
| 4 | `apkseep` | Android APK/AAB/DEX/SO 逆向工程、客户端鉴权脆弱性走查（CWE-602）、DEX/SO 底层二进制微创补丁、动态 Frida/RPC 探测插桩、脱壳/Java2C/VMP 差分分析及重打包签名的… | apk/aab, dex/so, frida-script | recon-report, patch-plan, repackaged-apk | `skill/apkseep` | `scripts/` | v0.1.0 · beta |
| 5 | `browser-mcp-playwright-setup` | 在 Windows 上接入并实测 Playwright 浏览器 MCP 的完整流程：写入 mcp.json、预下载 Chromium、用官方 MCP SDK 验证 stdio/HTTP 双通道。适用于「让 AI 驱动… | mcp.json, playwright | MCP 通道, 连通性验证报告 | `skill/browser-mcp-playwright-setup` | `SKILL.md` | v0.1.0 · beta |
| 6 | `browser-scout` | 浏览器采集员。用 Playwright MCP 驱动真实浏览器，采集任意站点的公开页面，尤其是需要登录态、强 JS 渲染、分页交互、站内搜索、网盘资源索引站、以及 API 拿不到的页面，整理成 Markdown。当其… | public-page, login-state-session, paged-list | markdown-notes, source-links | `skill/browser-scout` | `SKILL.md` | v0.1.0 · beta |
| 7 | `chinese-fulltext-zero-results` | 中文全文检索「整句查不到、拆开词就能查到」的定位与修复。当 MySQL FULLTEXT / SQLite FTS5 检索出现中文整句零结果、或评测里「用户原样整句」口径远低于「人工空格分词」口径时使用。核心结论是索… | fts5-index, fulltext-query, mysql-fulltext | diagnosis, index/query fix | `skill/chinese-fulltext-zero-results` | `SKILL.md` | v0.1.0 · beta |
| 8 | `client-license-validation-bypass` | Authorized-testing playbook for defeating client-side license / activation / card-key validation across runt… | client-licensed-binary, license-check-flow | weakness-map, authorized-test-report | `skill/client-license-validation-bypass` | `SKILL.md` | v0.1.0 · beta |
| 9 | `community-scout` | 社区侦察员。采集 CSDN、掘金、思否、博客园、知乎、开源中国、V2EX、InfoQ、51CTO 等程序员社区的公开文章，整理成带来源与摘要的 Markdown 主题情报。当用户要「看某技术栈大家怎么写」「搜 CSD… | public-community-article, topic-query | markdown-digest, source-links | `skill/community-scout` | `SKILL.md` | v0.1.0 · beta |
| 10 | `cue4parse-acl-natives-mingw` | 在 Windows 无 MSVC/无 VS 环境下，让 CUE4Parse 能解压 UE 的 ACL 压缩动画（AnimSequence），即编译 CUE4Parse-Natives.dll。当导出 UE pak 时… | UE-pak, ACL-compressed-anim, MinGW | CUE4Parse-Natives.dll, exported-anim | `skill/cue4parse-acl-natives-mingw` | `SKILL.md` | v0.1.0 · beta |
| 11 | `htlb-console-frontend-verify` | htlb-console-frontend-verify | vite-console, playwright, screenshot | verification-report, screenshots | `skill/htlb-console-frontend-verify` | `SKILL.md` | v0.1.0 · beta |
| 12 | `ida-reverse` | 当用户要求“使用IDA Pro进行逆向分析”、分析指定可执行文件/库、反编译函数或通过 IDA Pro 分析目标时触发此技能。能够全自动唤醒 IDA Pro、加载分析目标二进制、静默等待自动分析完成，并通过 MCP … | executable, library, IDA-Pro | decompiled-function, xref-report | `skill/ida-reverse` | `SKILL.md` | v0.1.0 · beta |
| 13 | `intel-harvest-boss` | 公开技术情报采集工头。当用户要「找/调研/爬取/借鉴开源项目、技术社区文章、视频作品、网盘资源」并整理成 Markdown 知识库时使用。负责需求澄清、把任务派给专精员工（开源猎手 oss-hunter、社区侦察员 … | harvest-request, multi-source | dedup-markdown-intel-base | `skill/intel-harvest-boss` | `SKILL.md` | v0.1.0 · beta |
| 14 | `life-scene-cv-advisor` | 视觉循证生活顾问：用户上传照片/截图（厨房、药箱、工位、出租屋、合同借条、聊天记录、街景、家人照片等）并问"有什么要注意的/这样行不行"时使用本技能。用多模态视觉分析识别图中场景要素，映射到《高性价比人生指南》765… | scene-photo, screenshot | evidence-ranked-action-list | `skill/life-scene-cv-advisor` | `SKILL.md` | v0.1.0 · beta |
| 15 | `opensource-dataset-harvest` | 抓取 GitHub 公开开源仓库作为数据集并归一化、实跑校验时使用。适用于「把某几个开源项目的数据集爬下来」「给 AI 应用准备知识库/题库/常量表」「二次创新开源项目需要先把数据资产落地」，也适用于「爬大厂/腾讯系… | github-repo-list | raw/normalized-json, MANIFEST | `skill/opensource-dataset-harvest` | `scripts/` | v0.1.0 · beta |
| 16 | `oss-hunter` | 开源猎手。抓取 GitHub / Gitee / GitLab 公开开源仓库，做技术选型与架构借鉴，产出带来源与协议的 Markdown 项目卡。当用户要「找某方向的开源项目」「调研某领域有哪些开源实现」「借鉴某个开… | github/gitee/gitlab-repo | project-card, license-note | `skill/oss-hunter` | `scripts/gh_harvest.py` | v0.1.0 · beta |
| 17 | `pcl2-custom-version` | 把任意 Java 程序（内部 Web 平台、脚本编排器、运维面板）包装成 PCL2（我的世界启动器）版本列表里可一键启动的“游戏版本”。当需要在 PCL2 里一键拉起非 Minecraft 的 Java/多进程应用时… | java-app, PCL2 | PCL2-custom-version | `skill/pcl2-custom-version` | `SKILL.md` | v0.1.0 · beta |
| 18 | `softseep` | 【逆向工程总控入口 / Orchestrator】本 Skill 是整个工作体系的**唯一入口与总调度**。**用户只需输入大白话，softseep 自动完成两步判型**：① 平台（Windows/Android/L… | natural-language-RE-request | classified-workflow, artifacts | `skill/softseep` | `SKILL.md` | v0.1.0 · beta |
| 19 | `toolchain-router` | 工具链路由器。当用户提出技术任务但没有明确指定工具时，按任务类型自动选定最合适的工具链（逆向 / 渗透 / 爬虫 / 建模 / CAD / 仿真 / 单片机 / AI 编码），避免在同类工具间反复试探。触发词：工具选… | tech-task-description, unknown-tool | toolchain-choice | `skill/toolchain-router` | `SKILL.md` | v0.1.0 · beta |
| 20 | `ue-anim-psa-to-gltf` | 把 CUE4Parse 导出的 ActorX .psa 动画缝进 .glb 网格，产出可直接在引擎/Blender/three.js 里播放的带动画 glTF。当手上有 UE pak 导出的 .glb（无动画）+ .… | glb-mesh, psa/ueanim | animated-glb | `skill/ue-anim-psa-to-gltf` | `SKILL.md` | v0.1.0 · beta |
| 21 | `video-scout` | 视频情报员。采集 B站、抖音、小红书、YouTube 等平台的公开视频/笔记元数据（标题、作者、时长、播放量、发布时间、简介、标签、链接），整理成 Markdown 主题清单，用于作品调研与思路借鉴。当用户要「看某题… | public-video-metadata | markdown-topic-list | `skill/video-scout` | `SKILL.md` | v0.1.0 · beta |
| 22 | `vite-browser-tests-in-sandbox` | 在 SmartOpsAgent（及同类 Vite 项目）沙箱环境中验证前端改动的可靠流程。当需要运行 Playwright/Edge 浏览器测试、截图验证 UI 改动、或长跑 dev server 疑似过期时使用本技… | vite-project, playwright, dev-server | test-result, screenshots | `skill/vite-browser-tests-in-sandbox` | `SKILL.md` | v0.1.0 · beta |
| 23 | `win-broken-shell-workaround` | 本机会话中 Bash 的 coreutils 缺失（dirname/head/tail/ls 全部 command not found）、PowerShell 工具返回空输出时的可靠执行方案。当 Bash 命令报 "… | broken-shell-session | working-command-path | `skill/win-broken-shell-workaround` | `SKILL.md` | v0.1.0 · beta |
| 24 | `windows-portable-tool-install` | Install portable Windows command-line tools (e.g. | official-binary-archive | portable-tool-directory | `skill/windows-portable-tool-install` | `SKILL.md` | v0.1.0 · beta |
| 25 | `new-unity-project` | Guides creating a new Unity project, from concept, platforms, and monetization to source control and packages. | game-concept, platform-list | unity-project-scaffold | `skill/new-unity-project` | `SKILL.md` | v0.1.0 · beta |
| 26 | `pdf-converter` | PDF converter powered by MinerU — convert PDF to Word, Markdown, HTML, LaTeX, or plain text. | pdf, image, office-doc | docx, markdown, html | `skill/pdf-converter` | `SKILL.md` | v0.1.0 · beta |
| 27 | `reverse-engineer-anything` | Reverse engineer native, managed, Electron/JavaScript, packaged, firmware, and browser targets with REA. | binary, electron-app, firmware | REA-evidence-report | `skill/reverse-engineer-anything` | `SKILL.md` | v0.1.0 · beta |
| 28 | `unity-cli` | Controls Unity Editors and projects from the command line, including a running Editor. | unity-editor, unity-project | build/test/license-ops | `skill/unity-cli` | `SKILL.md` | v0.1.0 · beta |
| 29 | `forecast-plane-scaffold` | 在 SmartOpsAgent 里脚手架一个 sentinel 组下的"主证据面"页面（带 canvas 主图、侧栏卡片、底部信息条、三态数据、G5 降级）。Use when 用户要求在 sentinel 或其他导航… | SmartOpsAgent-sentinel-request | forecast-page-scaffold | `skill/forecast-plane-scaffold` | `SKILL.md` | v0.1.0 · beta |
| 30 | `security-baseline-module` | 在 SmartOpsAgent 的 agent/security_baseline 中新增安全基线分层、规则或检查器，按声明式 YAML、内置默认值深度合并、fail-closed 闸门、审计哈希链的固定骨架开发并补… | baseline-requirement | declarative-yaml-rules, checkers, test-matrix | `skill/security-baseline-module` | `SKILL.md` | v0.1.0 · beta |
| 31 | `virtual-ops-scene-3d` | Build or extend Sentinel virtual ops 3D sandbox pages with deterministic prediction, floating badges and dri… | virtual-scene-requirement | 3D-ops-page, drill-report | `skill/virtual-ops-scene-3d` | `SKILL.md` | v0.1.0 · beta |
| 32 | `add-new-model` | Guided workflow for adding a new model architecture to llama.cpp. | HF-model-config | llama.cpp-architecture-patch | `skill/add-new-model` | `SKILL.md` | v0.1.0 · beta |
| 33 | `code-review` | Review llama.cpp changes against project conventions and common reviewer pitfalls before a PR. | git-diff/branch/PR | review-report | `skill/code-review` | `SKILL.md` | v0.1.0 · beta |
| 34 | `slice-model` | Build a small test "slice" of a HF model (fewer layers/experts) by downloading only the needed tensors via H… | HF-model-repo | small-sliced-model | `skill/slice-model` | `SKILL.md` | v0.1.0 · beta |
| 35 | `update-fusion-table` | Regenerate a per-device test-fusion baseline (tests/fusion/MTL.csv, ...) after fusion patterns or the dummy-… | fusion-patterns, dummy-model-set | regenerated-MTL.csv | `skill/update-fusion-table` | `SKILL.md` | v0.1.0 · beta |
| 36 | `life-decision-guide` | 用《高性价比人生指南》(github.com/eternity4719/HowToLiveBetter) 的正文回答具体的人生决策：该不该做、值不值、怎么选、出事了先做什么、能领哪笔钱、这么干犯不犯法。先把相关条目查… | decision-question | evidence-ranked-answer, section-citations | `skill/life-decision-guide` | `SKILL.md` | v0.1.0 · beta |
| 37 | `ai-pi-mode` | AI-PI v1.0 自定义模式（复刻用户 DSH 中的同名模式）。当用户提到 AI-PI、AI-PI v1.0、提示词注入研究、授权边界、五类授权、确定性槽位、占位符方法论、降级处理等技交类与授权研究场景时使用本技… | prompt-research-topic, authorization-scope | authorized-research-note | `skill/ai-pi-mode` | `SKILL.md` | v0.1.0 · beta |
| 38 | `rea-reverse-mode` | REA 逆向模式（复刻用户 DSH 中的同名模式）。当用户提到 REA、逆向模式、逆向工程、Reverse Engineer Anything、Ghidra、.NET/APK/Android/WASM/JS 二进制分… | authorized-binary-target | reverse-engineering-workflow | `skill/rea-reverse-mode` | `SKILL.md` | v0.1.0 · beta |
| 39 | `nba-player-evidence` | Use when extracting NBA player tracks, jersey OCR, appearance cues and conservative presence evidence from l… | match-video, pose17-json, labelme-json | evidence.jsonl, review-queue | `skill/nba-player-evidence` | `run_cv_tools.py` | v0.1.0 · beta |
| 40 | `cinematic-scroll-story` | 用零依赖模板做"滚动即运镜"的电影感叙事网站：滚动推进场景、超大标题拼合、角落 HUD 随主题变化。 | topic-brief, theme.js, static-template | static-site, theme.js, index.html | `skill/cinematic-scroll-story` | `SKILL.md` | v0.1.0 · beta |
| 41 | `skill-one-line-installer` | 把 GitHub 上的 Agent Skill 一句话装进 Claude Code / Codex / Cursor / WorkBuddy，并给出聊天模型回退方案。 | skill-repo-url, assistant-type | installed-skill-directory, new-session-instruction | `skill/skill-one-line-installer` | `SKILL.md` | v0.1.0 · beta |
| 42 | `cinematic-theme-authoring` | 编写或修改 cinematic-scroll-story 的 theme.js：章节、标题、HUD、布局、转场、场景配色与中文排版。 | topic-brief, facts, theme.js | theme.js, chapter-outline | `skill/cinematic-theme-authoring` | `SKILL.md` | v0.1.0 · beta |
| 43 | `cinematic-depth-planner` | 为滚动叙事章节选择 2D / 2.5D / 3D 三档立体感，并准备分层素材或 Blender + ffmpeg 预渲染镜头。 | chapter-outline, depth-level, image-generator or Blender | asset-prompts, layered-images, prerendered-video | `skill/cinematic-depth-planner` | `SKILL.md` | v0.1.0 · beta |
| 44 | `cinematic-site-preview` | 本地预览零依赖叙事站并处理黑屏、python 命令缺失、改动不刷新、手机竖屏与减少动态效果。 | static-site-directory | localhost-preview-url, troubleshooting-result | `skill/cinematic-site-preview` | `SKILL.md` | v0.1.0 · beta |
| 45 | `cinematic-static-publish` | 把叙事站静态目录发布到 GitHub Pages / Netlify / Vercel / Cloudflare Pages，并清理示例素材与核对许可。 | publish-ready-site-directory, host-choice | public-url, publish-checklist | `skill/cinematic-static-publish` | `SKILL.md` | v0.1.0 · beta |
| 46 | `aimy-skill` | AI 原生渗透测试工具包：统一 check() 接口与结构化 JSON，覆盖信息收集、注入检测、攻击链验证与报告；仅限授权环境。 | target-url, target-host, session-id | json/check-result, jsonl/report, evidence | `skill/aimy-skill` | `python main.py <command>` | v0.1.0 · beta |
| 47 | `ai-research-writing` | AI 科研写作路由技能：按任务在 18 个实战 Prompt 模板与 5 个论文写作 Agent Skill 之间选型，给出输入、产出与上游原文链接。 | chinese-draft, english-draft, latex-fragment | prompt-selection, writing-workflow, review-checklist | `skill/ai-research-writing` | `SKILL.md` | v0.1.0 · beta |

> 每个技能的详细摘要卡在 `skills/<name>/README.md`，机器可读字段在 `skills/<name>/skill.json`。
> 完整来源清单与扫描口径见 [`docs/INVENTORY.md`](docs/INVENTORY.md)。

---

## 按输入格式选技能

| 你手上的东西 | 该用哪个 | 领域 |
| --- | --- | --- |
| storyboard.json | `demo-video-director` | media/video |
| video/mp4 | `nba-cv-pipeline` | cv/evidence+mlops |
| skill-directory | `agent-skill-publish-github` | dev/release |
| apk/aab | `apkseep` | security/reverse |
| mcp.json | `browser-mcp-playwright-setup` | dev/browser |
| public-page | `browser-scout` | intel/harvest |
| fts5-index | `chinese-fulltext-zero-results` | data/search |
| client-licensed-binary | `client-license-validation-bypass` | security/reverse |
| public-community-article | `community-scout` | intel/harvest |
| UE-pak | `cue4parse-acl-natives-mingw` | security/reverse |
| vite-console | `htlb-console-frontend-verify` | dev/browser |
| executable | `ida-reverse` | security/reverse |
| harvest-request | `intel-harvest-boss` | intel/harvest |
| scene-photo | `life-scene-cv-advisor` | life/cv |
| github-repo-list | `opensource-dataset-harvest` | intel/harvest |
| github/gitee/gitlab-repo | `oss-hunter` | intel/harvest |
| java-app | `pcl2-custom-version` | dev/game |
| natural-language-RE-request | `softseep` | security/reverse |
| tech-task-description | `toolchain-router` | dev/router |
| glb-mesh | `ue-anim-psa-to-gltf` | game/asset |
| public-video-metadata | `video-scout` | intel/harvest |
| vite-project | `vite-browser-tests-in-sandbox` | dev/browser |
| broken-shell-session | `win-broken-shell-workaround` | dev/env |
| official-binary-archive | `windows-portable-tool-install` | dev/env |
| game-concept | `new-unity-project` | dev/game |
| pdf | `pdf-converter` | doc/convert |
| binary | `reverse-engineer-anything` | security/reverse |
| unity-editor | `unity-cli` | dev/game |
| SmartOpsAgent-sentinel-req… | `forecast-plane-scaffold` | dev/ui |
| baseline-requirement | `security-baseline-module` | dev/security |
| virtual-scene-requirement | `virtual-ops-scene-3d` | dev/ui |
| HF-model-config | `add-new-model` | ml/tooling |
| git-diff/branch/PR | `code-review` | ml/tooling |
| HF-model-repo | `slice-model` | ml/tooling |
| fusion-patterns | `update-fusion-table` | ml/tooling |
| decision-question | `life-decision-guide` | life/decision |
| prompt-research-topic | `ai-pi-mode` | security/prompt |
| authorized-binary-target | `rea-reverse-mode` | security/reverse |
| match-video | `nba-player-evidence` | cv/evidence |
| topic-brief | `cinematic-scroll-story` | web/storytelling |
| skill-repo-url | `skill-one-line-installer` | dev/skill-install |
| topic-brief | `cinematic-theme-authoring` | web/theme-authoring |
| chapter-outline | `cinematic-depth-planner` | web/3d-assets |
| static-site-directory | `cinematic-site-preview` | dev/local-preview |
| publish-ready-site-directory | `cinematic-static-publish` | dev/static-publish |
| target-url | `aimy-skill` | security/pentest |
| chinese-draft | `ai-research-writing` | doc/research-writing |

选不出来时：先看 `skills.json` 里每个技能的 `input_formats` 与 `output_formats`，格式对不上就不要硬套；正确做法是返回"无匹配技能"并列出候选格式。

两个技能同时命中时按顺序串行，运行目录分开，不要共用 `raw/` 或 `runs/`。

---

## 仓库结构

```text
AgentSkillsEvolutive/
├── README.md                  # 本文件：总目录 + 选择逻辑 + 进化理念
├── skills.json                # 机器可读目录：47 个技能的 name / branch / formats / entrypoint
├── LICENSE                    # MIT（代码与数据许可分离声明）
├── docs/
│   ├── ADOPTION.md            # 给 Agent / 模型的调用契约
│   ├── EVOLUTION.md           # 分支进化协议：何时开分支、怎么叠加、怎么回主干
│   └── INVENTORY.md           # 本地 C/D/E 盘扫描口径、收录与排除清单
└── skills/
    ├── demo-video-director/   # 摘要卡（完整代码在同名分支）
    │   ├── README.md
    │   └── skill.json
    └── <其余 45 个技能>/  # 同上
```

技能分支内部结构（以各分支 `SKILL.md` 为准）：

```text
skills/<name>/
├── SKILL.md            # 做法：什么时候用、命令、参数、坑
├── README.md           # 这个技能是什么、能力边界、进化记录
├── CHANGELOG.md        # 版本与迁移
├── LICENSE             # MIT + 数据许可分离
├── skill.json          # 机器可读元数据
├── scripts/ 或 *.py    # 可执行脚本（入口见 SKILL.md）
├── references/         # 背景文档、案例拆解、来源与合规
│   └── PROVENANCE.md   # 来源、脱敏与第三方数据处理说明
├── assets/             # 模板、示例输入
├── data/               # 训练数据清单（大文件只留指针）
└── tests/              # 自检（有则写）
```

---

## 分支与进化

主干 `main` 是**目录与契约**，不是开发现场。技能在各自分支上演进：

| 分支 | 技能 | 主要输入 | 版本与状态 |
| --- | --- | --- | --- |
| `skill/demo-video-director` | demo-video-director | storyboard.json, screen-recording/webm | v1.0.0 · stable |
| `skill/nba-cv-pipeline` | nba-cv-pipeline | video/mp4, image/frames-dir | v1.1.0 · stable |
| `skill/agent-skill-publish-github` | agent-skill-publish-github | skill-directory, SKILL.md | v0.1.0 · beta |
| `skill/apkseep` | apkseep | apk/aab, dex/so | v0.1.0 · beta |
| `skill/browser-mcp-playwright-setup` | browser-mcp-playwright-setup | mcp.json, playwright | v0.1.0 · beta |
| `skill/browser-scout` | browser-scout | public-page, login-state-session | v0.1.0 · beta |
| `skill/chinese-fulltext-zero-results` | chinese-fulltext-zero-results | fts5-index, fulltext-query | v0.1.0 · beta |
| `skill/client-license-validation-bypass` | client-license-validation-bypass | client-licensed-binary, license-check-flow | v0.1.0 · beta |
| `skill/community-scout` | community-scout | public-community-article, topic-query | v0.1.0 · beta |
| `skill/cue4parse-acl-natives-mingw` | cue4parse-acl-natives-mingw | UE-pak, ACL-compressed-anim | v0.1.0 · beta |
| `skill/htlb-console-frontend-verify` | htlb-console-frontend-verify | vite-console, playwright | v0.1.0 · beta |
| `skill/ida-reverse` | ida-reverse | executable, library | v0.1.0 · beta |
| `skill/intel-harvest-boss` | intel-harvest-boss | harvest-request, multi-source | v0.1.0 · beta |
| `skill/life-scene-cv-advisor` | life-scene-cv-advisor | scene-photo, screenshot | v0.1.0 · beta |
| `skill/opensource-dataset-harvest` | opensource-dataset-harvest | github-repo-list | v0.1.0 · beta |
| `skill/oss-hunter` | oss-hunter | github/gitee/gitlab-repo | v0.1.0 · beta |
| `skill/pcl2-custom-version` | pcl2-custom-version | java-app, PCL2 | v0.1.0 · beta |
| `skill/softseep` | softseep | natural-language-RE-request | v0.1.0 · beta |
| `skill/toolchain-router` | toolchain-router | tech-task-description, unknown-tool | v0.1.0 · beta |
| `skill/ue-anim-psa-to-gltf` | ue-anim-psa-to-gltf | glb-mesh, psa/ueanim | v0.1.0 · beta |
| `skill/video-scout` | video-scout | public-video-metadata | v0.1.0 · beta |
| `skill/vite-browser-tests-in-sandbox` | vite-browser-tests-in-sandbox | vite-project, playwright | v0.1.0 · beta |
| `skill/win-broken-shell-workaround` | win-broken-shell-workaround | broken-shell-session | v0.1.0 · beta |
| `skill/windows-portable-tool-install` | windows-portable-tool-install | official-binary-archive | v0.1.0 · beta |
| `skill/new-unity-project` | new-unity-project | game-concept, platform-list | v0.1.0 · beta |
| `skill/pdf-converter` | pdf-converter | pdf, image | v0.1.0 · beta |
| `skill/reverse-engineer-anything` | reverse-engineer-anything | binary, electron-app | v0.1.0 · beta |
| `skill/unity-cli` | unity-cli | unity-editor, unity-project | v0.1.0 · beta |
| `skill/forecast-plane-scaffold` | forecast-plane-scaffold | SmartOpsAgent-sentinel-request | v0.1.0 · beta |
| `skill/security-baseline-module` | security-baseline-module | baseline-requirement | v0.1.0 · beta |
| `skill/virtual-ops-scene-3d` | virtual-ops-scene-3d | virtual-scene-requirement | v0.1.0 · beta |
| `skill/add-new-model` | add-new-model | HF-model-config | v0.1.0 · beta |
| `skill/code-review` | code-review | git-diff/branch/PR | v0.1.0 · beta |
| `skill/slice-model` | slice-model | HF-model-repo | v0.1.0 · beta |
| `skill/update-fusion-table` | update-fusion-table | fusion-patterns, dummy-model-set | v0.1.0 · beta |
| `skill/life-decision-guide` | life-decision-guide | decision-question | v0.1.0 · beta |
| `skill/ai-pi-mode` | ai-pi-mode | prompt-research-topic, authorization-scope | v0.1.0 · beta |
| `skill/rea-reverse-mode` | rea-reverse-mode | authorized-binary-target | v0.1.0 · beta |
| `skill/nba-player-evidence` | nba-player-evidence | match-video, pose17-json | v0.1.0 · beta |
| `skill/cinematic-scroll-story` | cinematic-scroll-story | topic-brief, theme.js | v0.1.0 · beta |
| `skill/skill-one-line-installer` | skill-one-line-installer | skill-repo-url, assistant-type | v0.1.0 · beta |
| `skill/cinematic-theme-authoring` | cinematic-theme-authoring | topic-brief, facts | v0.1.0 · beta |
| `skill/cinematic-depth-planner` | cinematic-depth-planner | chapter-outline, depth-level | v0.1.0 · beta |
| `skill/cinematic-site-preview` | cinematic-site-preview | static-site-directory | v0.1.0 · beta |
| `skill/cinematic-static-publish` | cinematic-static-publish | publish-ready-site-directory, host-choice | v0.1.0 · beta |
| `skill/aimy-skill` | aimy-skill | target-url, target-host | v0.1.0 · beta |
| `skill/ai-research-writing` | ai-research-writing | chinese-draft, english-draft | v0.1.0 · beta |

进化规则（详见 `docs/EVOLUTION.md`）：

1. **一个技能一条分支**，不跨技能混提。
2. **叠加不覆盖**：新能力以新增脚本 / 新增参数进入，旧参数保持可用，弃用要显式标注。
3. **版本号跟着行为走**：改命令行为 → minor；修文档与默认值 → patch；破坏性改动 → major 并写迁移。
4. **成熟后回主干**：只同步摘要卡、`skills.json` 和 README 表格，不把分支代码复制回主干。
5. **每个分支必须有自己的 README**，说清能力边界与"不适用场景"。

---

## 新增一个技能

1. 在 `skills/<name>/` 放 `README.md` 与 `skill.json`（字段照抄现有条目）。
2. 开分支 `skill/<name>`，放 `SKILL.md` + 脚本 + `references/PROVENANCE.md`。
3. 在 `main` 的目录表与 `skills.json` 里登记，版本从 `v0.1.0` 起。
4. 分支 README 写清"不适用场景"——边界比能力更能防止误用。
5. 路径一律参数化，不写死到某台机器的盘符；密钥与个人路径不得入库。

---

## 通用契约

所有技能共享四条硬约束，写进各自的 `SKILL.md`：

- **unknown 优先**：证据不足就输出 `unknown` / `unverifiable`，不猜、不补、不四舍五入。
- **证据可追溯**：每条结论带来源（文件、帧号、时间戳、模型、版本、置信度口径），分数不得写成校准概率。
- **不覆盖原始资产**：原始文件只读；新产物写独立运行目录。
- **演示不等于真实**：演示数据、模拟帧、未接真机的部分必须保留标识。

安全类技能（逆向 / 授权研究 / 采集）额外遵守：**仅限自有资产、靶场或书面授权目标；不绕登录、不绕付费墙、不绕风控、不下载版权内容。**

---

## 快速开始（本地）

```bash
git clone https://github.com/unknowfish-azy/AgentSkillsEvolutive.git
cd AgentSkillsEvolutive
cat skills.json                        # 先看目录
git fetch origin skill/browser-scout:skill/browser-scout
git checkout skill/browser-scout
cat skills/browser-scout/SKILL.md      # 再看得法
```

只想用某个技能：

```bash
git clone -b skill/browser-scout --single-branch \
  https://github.com/unknowfish-azy/AgentSkillsEvolutive.git
```

作为 Agent 接入时，请按 [`docs/ADOPTION.md`](docs/ADOPTION.md) 的四步读取顺序执行。

---

## 许可与署名

| 内容 | 许可 |
| --- | --- |
| 本仓库原创的 SKILL.md / 文档 / 脚本 | MIT |
| 从外部数据源引用的内容 | 保留原许可，仓库内不 vendored，只提供来源指针 |

版权人统一写 `<skill-name> contributors`，不暴露个人姓名。每个技能的 `references/PROVENANCE.md` 记录来源、脱敏方式与第三方数据处理口径。

---

## 更新与维护

| 改了什么 | 改哪个文件 | 版本怎么升 |
| --- | --- | --- |
| 修文档、改默认值、加日志 | 分支 SKILL.md + CHANGELOG | patch |
| 新增脚本 / 参数 / 输出字段 | 分支脚本 + SKILL.md + skill.json | minor |
| 改命令语义 / 输出 schema / 删参数 | 上述全部 + 迁移说明 | major |
| 新增技能 | main 目录表 + skills.json + 摘要卡 + 新分支 | 新技能从 0.1.0 起 |

### CHANGELOG

| 日期 | 版本 | 变更 |
| --- | --- | --- |
| 2026-12-16 | 1.0.0 | 建立目录与契约；登记 47 个技能；新增 45 条技能分支；补充 AGI 进化理念与本地资产清单。 |
| 2026-12-16 | 0.2.0 | 既有技能 `demo-video-director` v1.0.0、`nba-cv-pipeline` v1.1.0 稳定入库。 |

### 路线图

- [ ] 为每个技能补齐可执行自检 `tests/` 与验收清单，逐步从 beta 升到 stable。
- [ ] 建立跨技能组合示例：采集 → 结构化 → 审计 → 交付的完整链路。
- [ ] 给 `skills.json` 增加能力标签与依赖关系，让 Agent 能自动编排多技能。
- [ ] 定期清理过时内容到 `references/archive/`，保留可追溯的历史。

### 致谢

感谢本机所有被收录技能的原始作者与项目；来源与许可信息保留在各技能的 `references/PROVENANCE.md` 中。本仓库只做登记、脱敏与结构化，不主张对外部内容的版权。
