---
name: ai-research-writing
description: AI 科研写作路由技能，覆盖中英互译、润色、缩写扩写、逻辑检查、去 AI 味、图表标题、实验分析、Reviewer 视角审视与论文写作 Agent Skill 选型。当用户要写、改、翻译或审阅 AI 论文，或想知道该用哪个写作 Skill 时使用；不用于虚构引用或替代实质学术判断。
version: 0.1.0
status: beta
---

# AI Research Writing

> 版本 v0.1.0 ｜ 分支 `skill/ai-research-writing` ｜ 上游：Leey21/awesome-ai-research-writing（未声明许可，仅做摘要+链接）

这不是一个"万能润色 prompt"，而是一张**写作任务路由表**：先判断用户要做哪一类事，再给出对应的 Prompt 模板入口或 Agent Skill，并说明输入、产出与边界。

## 什么时候用

- 中英论文草稿互译、表达润色、缩写/扩写、逻辑检查、去 AI 味。
- 写 Figure/Table caption、实验分析、论文架构图建议。
- 投稿前以 Reviewer 视角审视全文。
- 想知道该用哪个论文写作 Agent Skill（20-ml-paper-writing / humanizer / docx / doc-coauthoring / canvas-design）。

## 什么时候不要用

- 虚构参考文献、实验数值或贡献声明。
- 替代审稿人的实质学术判断。
- 把上游 Prompt 原文当作本仓库原创内容再分发。

## 路由步骤

1. **识别任务类型**：对照 `references/UPSTREAM-INDEX.md` 的 18 类 Prompt，命中一类就给出原文链接与所需输入。
2. **判断是否更适合 Agent Skill**：若需求是"从零写论文 / 会议模板迁移 / Word 修订 / 分节协作 / 概念图"，走 `references/SKILL-MAP.md` 的 5 个 Skill。
3. **索取必要输入**：草稿片段、目标语言、目标会议、repo 路径或实验结果；缺什么就明确问，不脑补。
4. **执行与产出**：按上游模板的 Role/Task/Constraints/Execution Protocol 结构输出；引用类结果必须可核实。
5. **交付说明**：写清用了哪个模板 / Skill、输入是什么、哪些内容需要用户自行核对。

## 组合示例

```text
用 ai-research-writing 处理：把这段中文方法描述翻成英文 LaTeX。
输入：中文草稿 + 目标会议 ICLR + 术语表。
产出：英文 LaTeX 片段 + 术语一致性清单 + 需人工确认的表述 2 处。
```

```text
用 ai-research-writing 做投稿前审视：这是 Introduction 与 Experiments。
产出：Reviewer 视角问题清单 + 逻辑断点 + 缺失引用标记 [CITATION NEEDED]。
```

## 铁律

- **unknown 优先**：证据不足输出 `unknown` / `unverifiable`，不猜、不补、不四舍五入。
- **证据可追溯**：引用与数值必须可核实；无法核实的标 `[CITATION NEEDED]` 或 placeholder。
- **不覆盖原始资产**：草稿、模板、稿件只读；新产物写独立目录。
- **演示不等于真实**：示例段落与占位数值必须保留 DEMO / placeholder 标识。
- **版权边界**：本仓库只存摘要与链接，不复制上游 Prompt 原文；上游未声明许可，权利归原作者。

## 来源与许可

上游 `https://github.com/Leey21/awesome-ai-research-writing` 未声明 LICENSE，默认保留所有权利。本分支只做摘要、分类与链接，不 vendored 其 Prompt 原文或图片；详见 `references/PROVENANCE.md`。
