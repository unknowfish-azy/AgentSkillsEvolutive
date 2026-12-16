# INVENTORY — 本地技能资产扫描与入库清单

> 扫描日期：2026-12-16 ｜ 扫描范围：本机 C: / D: / E: 三个磁盘的项目目录

这份文档解释"仓库里为什么是这些技能"，以及"那些没进来的东西去哪了"。它让目录可审计，而不是凭印象决定收录。

---

## 1. 扫描口径

| 磁盘 | `SKILL.md` 命中数 | 说明 |
| --- | ---: | --- |
| C: | 6,175 | 用户目录下；绝大多数是插件市场与 IDE 内置技能 |
| D: | 422 | 主要是 VS Code / WorkBuddy 内置资源，以及 SmartOpsAgent 项目技能 |
| E: | 640 | 主要是 Codex / CodeBuddy 内置资源 |
| **合计** | **7,237** | 全盘 `find` 命中 |

补充定向扫描：全盘遍历未覆盖到 `E:\Tools`（符号链接/遍历行为差异），单独扫描该目录得到 **401** 个 `SKILL.md`，其中 `WorkBuddy-Skills` 下 **22** 个是用户自有技能。另对 `E:\Projects`、`E:\Skills`、`C:\Users\33908\WorkBuddy` 做了项目级补扫。

**去重后候选（用户自有或项目内技能）：61 个。**

---

## 2. 收录结果

| 分类 | 数量 | 处理 |
| --- | ---: | --- |
| WorkBuddy 用户技能库 | 22 | 全部收录 |
| 本地 Agent 技能目录（.agents） | 4 | 全部收录 |
| SmartOpsAgent 项目内技能 | 3 | 全部收录 |
| gguf-converter 项目内技能 | 4 | 全部收录 |
| HowToLiveBetter 项目技能 | 1 | 收录 |
| 本地 WorkBuddy 模式技能 | 2 | 收录 |
| NBAcv-py-tools 项目技能 | 1 | 收录（仅源码文本，产物不入库） |
| **本次新增合计** | **37** | 全部建立 `skill/<name>` 分支 |
| 外部仓库能力提取（参考实现） | 2 | `web-auth-admin-kit`（来源 `Familyspace_Tongmeng`）、`frontend-design-system`（来源 `yinling_medical`）：提取能力模型与不足点后**重新实现**，不复制原仓库源码；建立独立分支 |
| 仓库既有稳定技能 | 2 | 保留，摘要卡同步 |
| **目录总数** | **41** | 见 `skills.json` |

> 两条「参考实现」技能不是本地扫描产物，而是按用户指定仓库做能力提取：`Familyspace_Tongmeng` 的账号体系与其 README 列出的 14 条不足、`yinling_medical` 的前端设计与部署实现。原始仓库仅作为能力模型来源，实现代码全部重写，许可与原仓库保持一致（MIT）。

---

## 3. 明确排除的内容

| 类别 | 例子 | 排除原因 |
| --- | --- | --- |
| 插件市场 / IDE 内置技能 | WorkBuddy、CodeBuddy、Claude、Trae、Codex、VS Code 扩展自带 skills | 第三方版权内容，不是本仓库原创；体积巨大且会随客户端升级变化 |
| 跨客户端镜像副本 | `.claude/skills`、`.cursor/skills`、`.copilot/skills`、`.dsh/skills` 中与用户技能库同名的副本 | 内容重复，以 `WorkBuddy-Skills` 为唯一权威来源 |
| 第三方项目数据集 | `HTLB-Platform/datasets/raw/*`、`pojia-win-workbuddy/resources/seep-kit/Tool/upstream/*` | 外部开源项目内容，保留来源指针即可，不做全文 vendored |
| 已入库技能重复 | `D:/SmartOpsAgent/skills/demo-video-director`、`E:/Projects/shop-demo-video/demo-video-director` | 仓库已有 `skill/demo-video-director` 分支，避免同名分叉 |
| 第三方 TRAE / 设计类技能 | `.trae-cn/skills/*`、SmartOpsAgent `.agents/skills` 下的 design/brand/ui 系列 | 厂商或上游提供，非本人资产；如后续需要可单独申请收录并注明许可 |
| 大体积产物与二进制 | `outputs/pose17_normalized.json`（约 21.8 MB）、`nba-cv-tools.zip`（约 5.5 MB）、`.exe/.dll/.pdb`、抽帧图片 | 遵循仓库"大文件只留指针"约定；入库仅保留可审计文本与源码 |

---

## 4. 入库处理

- **路径脱敏**：`C:\Users\33908` → `<HOME>`，`E:\Tools\WorkBuddy-Skills` → `<SKILLS_HOME>`，`E:\Projects` → `<PROJECTS>` 等；每个技能的 `references/PROVENANCE.md` 记录口径。
- **密钥检查**：对所有候选目录做了 `api_key / secret / token / password` 模式扫描；命中的均为代码变量（如 `resolve_keystore`），未发现真实凭据。
- **体积门禁**：单文件超过 1 MB 的不入库；`.zip/.exe/.dll/.pdb/.mp4/.wav/.gguf/.pt` 等二进制一律跳过。
- **格式统一**：每个技能包固定包含 `SKILL.md`、`README.md`、`skill.json`、`CHANGELOG.md`、`LICENSE`、`references/PROVENANCE.md`；`SKILL.md` frontmatter 补齐 `name` / `description` / `version` / `status`。

---

## 5. 复核方式

```bash
# 看目录总数与字段
cat skills.json

# 看某个技能的来源与脱敏说明
git checkout skill/browser-scout
cat skills/browser-scout/references/PROVENANCE.md

# 看某个技能的完整做法
cat skills/browser-scout/SKILL.md
```

如发现应收录但被排除的技能，按 `docs/EVOLUTION.md` 的流程开新分支补充，并在本文件追加一行说明原因。
