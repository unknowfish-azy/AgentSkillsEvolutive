# 论文写作 Agent Skill 映射 — 摘要 + 链接

> 上游：https://github.com/Leey21/awesome-ai-research-writing（未声明许可）。以下为来源与用途摘要，具体安装与使用请打开上游原文。

| Skill | 来源仓库 | 适用场景 |
| --- | --- | --- |
| 20-ml-paper-writing | zechenzhangAGI/AI-research-SKILLs | 从 repo 起稿、LaTeX 模板、引用验证、审稿人视角、会议 checklist、格式迁移；含 booktabs 与图规范 |
| humanizer | blader/humanizer | 去除 AI 写作痕迹；适合润色后终稿或投稿前语言风格检查 |
| docx | anthropics/skills | 创建/编辑/分析 .docx；支持模板占位替换与 redlining 修订痕迹 |
| doc-coauthoring | anthropics/skills | 分阶段文档协作：收集上下文 → 分节头脑风暴/起草/精修 → 读者测试 |
| canvas-design | anthropics/skills | 先产出 design philosophy (.md)，再生成单页 .png / .pdf 概念图 |

## 安装路径（上游摘要）

上游基于 OpenSkills 生态，需 Node.js 20.6+ 与 Git：

```bash
npx openskills --version
npx openskills install zechenzhangAGI/AI-research-SKILLs
npx openskills install anthropics/skills
npx openskills list
```

Skills 安装到 `.claude/skills/` 后由 Cursor / Claude Code 自动发现；可在对话中 `/` 手动插入，或直接按需求自然触发。

## 场景速查

| 需求 | 推荐 Skill |
| --- | --- |
| 从零写论文 / 会议模板迁移 / 投稿清单 / LaTeX 表格 | 20-ml-paper-writing |
| 去 AI 味、终稿风格检查 | humanizer |
| Word 模板投稿、tracked changes 修订 | docx |
| 分节起草、读者测试 | doc-coauthoring |
| 概念图 / 框架图 | canvas-design |

原文：[使用场景与示例 Prompt](https://github.com/Leey21/awesome-ai-research-writing/blob/main/README.md#使用场景与示例-prompt)
