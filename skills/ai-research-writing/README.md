# ai-research-writing

> 分支：`skill/ai-research-writing` ｜ 版本：v0.1.0 ｜ 状态：beta ｜ 领域：doc/research-writing

AI 科研写作路由技能：按任务在 18 个实战 Prompt 模板与 5 个论文写作 Agent Skill 之间选型，给出输入、产出与上游原文链接。

## 它解决什么

上游项目把 MSRA、Seed、SH AI Lab 研究员及北大/中科大/上交硕博同学常用的写作 Prompt 与 Agent Skill 整理成清单。本技能把它们做成**可路由的能力索引**：用户说"要做什么"，助手先选模板或 Skill，再去取原文，而不是自己即兴写一段润色提示词。

## 输入 / 输出

| | 内容 |
| --- | --- |
| 输入 | 中文/英文草稿、LaTeX 片段、Word 提纲、研究 repo、写作任务描述 |
| 输出 | 模板选型、写作流程、审稿清单、LaTeX 表格、图标题 |
| 入口 | `SKILL.md` |

## 什么时候用

- 中英论文互译、润色、缩写、扩写、逻辑检查、去 AI 味。
- 论文架构图、实验绘图、图/表 caption、实验分析。
- Reviewer 视角审视与模型选择。
- 论文写作 Agent Skill 的选型与配置。

## 什么时候不要用

- 虚构引用或实验数值。
- 替代审稿人的实质学术判断。
- 想要本仓库直接复制上游 Prompt 全文（本仓库只存摘要与链接）。

## 最小调用

```text
用 ai-research-writing 把这段中文方法描述翻成英文 LaTeX，目标会议 ICLR。
```

```text
用 ai-research-writing 对 Introduction 做一次 Reviewer 视角审视，标出逻辑断点和缺失引用。
```

## 索引

- `references/UPSTREAM-INDEX.md`：18 类写作 Prompt 的用途与原文锚点。
- `references/SKILL-MAP.md`：5 个论文写作 Agent Skill 的来源与适用场景。

## 关键约束

- unknown 优先；证据不足不猜、不补、不把模型分数写成校准概率。
- 引用与数值必须可核实；无法核实标 `[CITATION NEEDED]` / placeholder。
- 原始稿件只读，新产物写独立目录。
- 演示段落与占位数值保留 DEMO / placeholder 标识。
- 上游未声明许可，本分支不 vendored 其 Prompt 原文与图片。

## 来源与进化

- 上游：https://github.com/Leey21/awesome-ai-research-writing（未声明 LICENSE，权利归原作者）
- 入库方式：摘要 + 链接，不全文镜像；大图（如 `images/nano-banana.png` 约 12 MB）只保留指针。

## 进化记录

| 日期 | 版本 | 变更 |
| --- | --- | --- |
| 2026-12-19 | 0.1.0 | 从上游清单按功能建卡，建立 `skill/ai-research-writing` 分支 |
