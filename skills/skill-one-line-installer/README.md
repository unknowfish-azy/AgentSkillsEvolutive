# skill-one-line-installer

> 分支：`skill/skill-one-line-installer` ｜ 版本：v0.1.0 ｜ 状态：beta ｜ 领域：dev/skill-install

把 GitHub 上的 Agent Skill 一句话装进 Claude Code / Codex / Cursor / WorkBuddy，并给出聊天模型回退方案。

## 输入 / 输出

| | 内容 |
| --- | --- |
| 输入 | skill-repo-url, assistant-type |
| 输出 | installed-skill-directory, new-session-instruction |
| 入口 | `SKILL.md` |

## 关键约束

- unknown 优先：证据不足就输出 unknown / unverifiable，不猜、不补、不四舍五入。
- 证据可追溯：每条结论写清来源、时间、模型/版本与置信度口径，分数不得写成校准概率。
- 不覆盖原始资产：原始文件只读，新产物写独立运行目录。
- 演示不等于真实：演示数据、模拟帧、未接真机的部分必须保留标识。

## 来源

整理自飞书文档「cinematic-scroll-story：电影感滚动叙事网站 Skill」（https://lcngyj8qhz8s.feishu.cn/wiki/NkaSwUYe6iObJQkRYH6cmiJXn8H，读取于 2026-12-16）。
上游仓库 https://github.com/lichuanjie31-prog/cinematic-scroll-story 采用 MIT 许可；外部素材未 vendored。

## 进化记录

| 日期 | 版本 | 变更 |
| --- | --- | --- |
| 2026-12-16 | 0.1.0 | 从飞书文档按功能分类首次建卡并开分支 |
