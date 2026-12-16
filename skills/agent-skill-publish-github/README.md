# agent-skill-publish-github

> 分支：`skill/agent-skill-publish-github` ｜ 版本：v0.1.0 ｜ 状态：beta ｜ 领域：dev/release

把本地建好的 Agent Skill / WorkBuddy 技能发布到 GitHub 仓库时使用本技能。产出命名唯一性核验、README.md 仓库说明（12 章结构）、LICENSE 分层、SemVer 版本规范…

## 它解决什么

把本地建好的 Agent Skill / WorkBuddy 技能发布到 GitHub 仓库时使用本技能。产出命名唯一性核验、README.md 仓库说明（12 章结构）、LICENSE 分层、SemVer 版本规范、zip 分发包。触发词：把技能上传到 GitHub、给技能写仓库说明、README 怎么写、技能命名、技能发版、打包 skill。

## 输入 / 输出

| | 内容 |
| --- | --- |
| 输入 | skill-directory, SKILL.md, local-docs |
| 输出 | repo README, skill.json, LICENSE, zip package |
| 入口 | `SKILL.md` |

## 什么时候用

- 触发词：把技能上传到 GitHub、给技能写仓库说明、README 怎么写、技能命名、技能发版、打包 skill。

## 什么时候不要用

- 未做唯一性核验就发布
- 发布后随意改 frontmatter name

## 关键约束

- unknown 优先：证据不足就输出 unknown / unverifiable，不猜、不补、不四舍五入。
- 证据可追溯：每条结论写清来源、时间、模型/版本与置信度口径，分数不得写成校准概率。
- 不覆盖原始资产：原始文件只读，新产物写独立运行目录。
- 演示不等于真实：演示数据、模拟帧、未接真机的部分必须保留标识。

## 来源与进化

- 原始来源：WorkBuddy 用户技能库（本地入库，未 vendored 外部版权数据）
- 入库路径已脱敏，剔除二进制、缓存与大于 1 MB 的产物；大文件只保留指针。
- 完整做法与脚本见分支 `skill/agent-skill-publish-github` 内的 `SKILL.md`。

## 进化记录

| 日期 | 版本 | 变更 |
| --- | --- | --- |
| 2026-12-16 | 0.1.0 | 从本地技能资产登记入库，建立分支与契约卡 |
