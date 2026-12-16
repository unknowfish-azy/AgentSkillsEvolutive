---
name: agent-skill-publish-github
description: 把本地建好的 Agent Skill / WorkBuddy 技能发布到 GitHub 仓库时使用本技能。产出命名唯一性核验、README.md 仓库说明（12 章结构）、LICENSE 分层、SemVer 版本规范、zip 分发包。触发词：把技能上传到 GitHub、给技能写仓库说明、README 怎么写、技能命名、技能发版、打包 skill。
agent_created: true
version: 0.1.0
status: beta
---

# 技能发布到 GitHub（命名 → 说明 → 许可 → 版本 → 打包）

## Overview

把技能推上 GitHub 前，有四件事必须一次做对：**名字不撞车**、**说明文档讲清楚**、**许可分层**、**版本号三处同步**。本技能给出可执行的规则与文档骨架，避免发布后改名（改名会破坏 frontmatter `name` 与目录名的绑定关系，代价很高）。

## 第 1 步：命名（唯一性是第一位的）

### 命名规则

```
<domain>-<modality>-<role>
  领域      输入模态     角色
```

- `domain`：`life` / `nba` / `doc` / `econ` / 业务域缩写
- `modality`：`cv`（视觉）/ `text` / `table` / `multi` / `audio`
- `role`：`advisor`（给建议）/ `tracer`（画链路）/ `bench`（评测）/ `radar`（监控）/ `parser`

**四处必须完全一致**：GitHub 仓库名 = `SKILL.md` frontmatter 的 `name` = 目录名 = zip 包名前缀。

### 唯一性核验（发布前必做）

联网检索以下四个渠道确认无同名：

1. GitHub（仓库名搜索）
2. LobeHub Skills
3. skillsMP
4. agentskills.codes

判定标准：同名即换名；**近名但领域不同可接受**（例：`visual-advisor` 是 UI 截图评审，`life-scene-cv-advisor` 是生活场景建议，不构成混淆），但要在 README 里写明这个判断。

### 主动回避的名字

- ❌ `<上游项目名>-*`：与上游仓库混同（例：HowToLiveBetter-Kit 已存在）
- ❌ 过于宽泛的泛名（`xxx-advisor` / `xxx-guide` / `xxx-helper` 单独使用）
- ❌ 中文仓库名（不利于 CLI、zip 名、frontmatter）
- ❌ 带版本号或 author 前缀的名字（`v2-xxx`、`my-xxx`）

## 第 2 步：README.md 十二章结构

按这个骨架写，顺序不要变：

1. **标题 + 一句话定位** + 徽章行（version / type / data / upstream / license）
2. **命名与唯一性**：仓库名-技能名-目录名-包名对照表；命名规则；预留兄弟项目名；唯一性核验结论（写明检索日期与渠道）；版本规范（SemVer 三级怎么升）
3. **解决什么问题**：与同类/已有项目的差异对照表（一句话差异）
4. **工作原理**：ASCII 流程图 + 架构层映射表
5. **目录结构**：文件树 + 每个文件「谁读 / 作用」表
6. **安装**：目录拷贝 / 解压 zip / 显式调用三种方式
7. **依赖与环境**：语言版本、第三方依赖（强调零依赖是卖点）、数据源准备、路径配置优先级、跨平台注意事项
8. **使用方法**：参数表 + 组合示例 + 输出契约模板 + 硬纪律清单
9. **数据说明**：实测统计数字表（必须实测，不写"大约"）
10. **局限性**：如实列出，不要藏
11. **许可证与署名**：代码许可 vs 数据许可分离表 + 数据侧署名要求
12. **更新与维护**：同步上游的方法、「改了什么→改哪个文件→版本怎么升」对照表 + CHANGELOG 表 + 路线图 + 致谢

**写作纪律**：
- 所有统计数字先跑脚本核实再写进文档，禁止凭记忆填。
- 示例代码里的路径要能改（用环境变量或 `--src`），不要把本机绝对路径写死成唯一选项。
- 明确区分「本仓库原创」与「外部数据」，这是许可合规的底线。

## 第 3 步：许可分层

| 内容 | 许可 |
|---|---|
| SKILL.md / scripts / references（原创） | MIT |
| 外部数据源（若是 CC BY 内容） | 保留原许可，仓库内**不 vendored**，只提供拉取脚本 |

数据许可与代码许可必须分开声明。若外部数据是 CC BY，README 要写明四件事：署名、许可链接、标注改动、标注同步日期。

LICENSE 文件用 MIT，版权人写 `<skill-name> contributors`（避免暴露个人姓名）；文件末尾加一段「数据许可与代码许可分离」的说明。

## 第 4 步：版本规范

SemVer `MAJOR.MINOR.PATCH`：

- `PATCH`：文案、bug 修复、补示例
- `MINOR`：新增能力、新增参数、新增场景
- `MAJOR`：改 frontmatter `name`、改输出契约、换数据源

**版本号写三处，必须同步**：
1. `SKILL.md` frontmatter 的 `version`
2. README 顶部徽章 + CHANGELOG 表
3. zip 包名 `<name>-v<version>.zip`

frontmatter 加 `version` 字段即可，其余字段不要动。

## 第 5 步：打包与校验

```python
# 用 Python zipfile 打包，目录前缀为技能名
with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as z:
    for root, _, files in os.walk(skill_dir):
        for f in files:
            p = os.path.join(root, f)
            z.write(p, os.path.join(skill_name, os.path.relpath(p, skill_dir)))
```

打包后必须校验 `namelist()` 包含：`SKILL.md` / `README.md` / `LICENSE` / `scripts/*` / `references/*`。

## 第 6 步：发布前最终检查清单

- [ ] 四处命名一致（仓库 / frontmatter name / 目录 / zip 前缀）
- [ ] 唯一性已联网核验并在 README 写明
- [ ] README 里的每个统计数字都实测过
- [ ] 示例代码路径可配置，无本机绝对路径硬依赖
- [ ] 许可分层写清，外部数据未 vendored
- [ ] 版本号三处同步
- [ ] CHANGELOG 有当前版本条目
- [ ] zip `namelist()` 完整
- [ ] 技能脚本跑一次回归（改过代码就必须跑）

## 附：本地路径约定

技能实体放 `<SKILLS_HOME>\<name>`（C 盘 `~/.workbuddy/skills` 是指向 E 盘的 junction，不占 C 盘）。写文件用任一路径等效。
