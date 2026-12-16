---
name: skill-one-line-installer
description: 把 GitHub 上的 Agent Skill 一句话装进 Claude Code / Codex / Cursor / WorkBuddy，并给出聊天模型回退方案。
version: 0.1.0
status: beta
---

# Skill One-Line Installer

> 版本 v0.1.0 ｜ 分支 `skill/skill-one-line-installer` ｜ 来源：飞书文档「⚡ 最省事：让 AI 自己装 / 🛠 手动安装」

把 GitHub 上的 Agent Skill 装进本地助手。核心是**先判断助手有没有命令执行与文件写入能力**，再选安装路径。

## 什么时候用

- 用户说"安装这个 skill"、"按这个仓库装到 Claude Code / Codex / Cursor / WorkBuddy"。
- 需要给出跨助手的安装步骤或聊天模型回退方案。

## 什么时候不要用

- 纯网页聊天窗口（无法运行命令、无法写文件）——此时走 `PROMPT.md` 回退，不要声称已安装。
- 目标助手没有文件读写权限。

## 决策表

| 助手能力 | 方式 | 命令 / 动作 |
| --- | --- | --- |
| 能跑命令 + 写文件 | 一句话自动安装 | `根据 <SKILL_REPO_URL> 安装这个 skill` |
| 已装 Node.js | npx | `npx skills add <SKILL_REPO_URL>`，按提示选助手，装完新开会话 |
| Claude Code | clone | `git clone <SKILL_REPO_URL> ~/.claude/skills/<name>`；Windows 用 `"$env:USERPROFILE\.claude\skills\<name>"` |
| Codex | clone | `git clone <SKILL_REPO_URL> ~/.codex/skills/<name>`；Windows 换成 `"$env:USERPROFILE\.codex\skills\<name>"` |
| Cursor / 能读文件的 agent | 放项目里 | 需求开头写：`先读 <name>/SKILL.md，再帮我……` |
| 只能聊天 | PROMPT 回退 | 填好 `PROMPT.md` 的主题，连同指定示例发给模型，拿回 `theme.js` 手动覆盖 |

## 流程

1. 确认 `<SKILL_REPO_URL>` 是真实可访问的仓库，且含 `SKILL.md`。
2. 按上表选一条路径；执行前说明会写入哪个目录。
3. 安装后要求用户**新开一个会话**，否则助手可能读不到新技能。
4. 验证：让助手列出该 skill 的 `name`、`description` 与入口文件；失败则回退到下一条路径。

## 铁律

- 不把"发了一句话"当成安装成功；必须验证文件落地。
- 不向聊天窗口承诺"已安装"，只能提供可复制的提示词回退。
- 不覆盖用户已有的同名技能目录，除非用户明确同意。
- 安装来源与版本写进运行记录，便于回滚。
