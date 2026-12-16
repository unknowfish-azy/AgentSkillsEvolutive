---
name: opensource-dataset-harvest
description: 抓取 GitHub 公开开源仓库作为数据集并归一化、实跑校验时使用。适用于「把某几个开源项目的数据集爬下来」「给 AI 应用准备知识库/题库/常量表」「二次创新开源项目需要先把数据资产落地」，也适用于「爬大厂/腾讯系开源项目做技术选型数据集」这类只要仓库元数据的场景。产出 raw 原始副本 + normalized 统一 JSON + MANIFEST + 校验日志，每条数据带来源与协议。触发词：爬取开源项目数据集、抓取 GitHub 数据集、把开源项目数据落地、数据集归一化、爬大厂开源项目、GitHub 技术选型调研。
agent_created: true
version: 0.1.0
status: beta
---

# 开源数据集抓取与归一化

## Overview

把公开 GitHub 开源仓库变成**可直接喂给 LLM / 后端的数据集**。四步：
抓取 → 勘察 → 归一化 → 实跑校验。
核心纪律：**只搬运不编造**，每条数据带来源（url / commit / license），产出必须可运行验证。

## 第 0 步：授权与协议门禁

- 只抓**公开开源仓库**。Fork/镜像优先用主仓库，主仓库挂了才用镜像。
- 落地时保留 `LICENSE` 文件，在 MANIFEST 里记协议。
- **GPL/AGPL 系仓库要单独标红**：若宿主项目是 MIT/Apache，GPL 依赖不兼容，须找 MIT 替代并在报告里写明（本项目踩过：`python-lunardate` GPL-3.0、`ziwei-chart` GPL-3.0）。
- 协议只约束代码与正文：如《高性价比人生指南》正文 CC BY 4.0、代码另有一份 LICENSE-CODE，要分开记。

## 第 1 步：抓取（本机必须用 Python 驱动 git）

本机 Bash 的 coreutils 全挂，`mkdir` / `cd` / `ls` 都不可用（详见 `win-broken-shell-workaround`）。
**不要**用 `mkdir -p x && cd x && git clone ...`，`cd` 失败会让 clone 落到工作区根目录，污染项目结构。

正确写法（Python 一把梭）：

```python
import os, subprocess
os.makedirs(dest, exist_ok=True)                      # 建目录用 Python
subprocess.run('git clone --depth 1 "%s" "%s"' % (url, dest),
               capture_output=True, text=True, shell=True,
               encoding="utf-8", errors="replace")     # 绝对路径，不用 cd
```

- 已有 `.git` 就 `git pull --ff-only`，幂等。
- 一个脚本抓多个仓库，日志**重定向到文件**再用 Read 读，不要靠 stdout。
- 记录 `git rev-parse HEAD` 与 `git log -1 --format=%cI` 作为数据版本证据。

## 第 1 步 B：只要元数据、不克隆源码时（仓库选型类数据集）

若目标是「给项目找可复用的开源项目」这类**仓库元数据数据集**，不要 git clone
（几十个仓库就是 GB 级）。改用 GitHub REST API，注意以下几点。

### 配额铁律（未认证）

| 接口 | 限额 |
|---|---|
| `/search/repositories` | 10 次/分钟（**与 core 分开计**） |
| 其余 core 接口 | 60 次/小时 |

→ search 串行限速 7–8 秒即可跑满；core 是稀缺资源，**先规划好再发请求**。
`GET /rate_limit` 不算配额，可随时自检。有 `gh` CLI 且 `gh auth status` 通过时
优先走 `gh api`（5000 次/小时），本机没装 gh，只能未认证。

### 组织扫描优于关键词宽查询

`org:XXX stars:>N` + `sort=stars` + `per_page=100`，一次拿 100 条，
且「归属维度」不会跑偏——关键词宽查询会把 awesome 列表、网盘搜索全捞进来。

- `per_page` 上限 100，大组织（Tencent/bytedance/google/microsoft…）必然截断，
  需要补 `&page=2`。
- 腾讯系不止 `Tencent` 一个 org，漏了会少一半：`TencentCloud`、`TencentARC`、
  `TencentBlueKing`、`TarsCloud`、`AlloyTeam`、`polarismesh`、`TencentCloudBase`、
  `TencentYoutuResearch`。
- **组织名会写错**：`Tencent-BlueKing`→`TencentBlueKing`、`TencentAlloyTeam`→`AlloyTeam`
  （写错返回 422，不是 404，容易误判成权限问题）。
- 403 是限流不是故障：退避 20 秒重试即可，不要直接记为失败。

### ⚠️ `NOASSERTION` 是假警报，必须逐字读 LICENSE

大厂（尤其腾讯系）普遍用自有前置声明：
「Tencent is pleased to support the open source community by making X available.
Copyright (C) … All rights reserved.」
GitHub 的识别器遇到这段就失败，输出 `NOASSERTION`——**照抄会误判为不可用**。

解法（1 个 core 请求，还顺带返回 base64 正文）：

```python
GET /repos/{owner}/{repo}/license        # 200 -> .license.spdx_id + .content(base64)
base64.b64decode(content).decode("utf-8")   # 真条款在第二段，各项目不同
```

实测腾讯系：WeKnora=MIT、spring-cloud-tencent=BSD-3、weui=MIT、matrix=BSD-3、
wwsearch=Apache-2.0、CodeAnalysis=MIT、bk-sops=MIT、polaris=BSD-3 —— 全是宽松许可。
**不要在报告里把 `NOASSERTION` 当成「无许可证」汇报。**

### 关键词打分会被高星无关仓库淹没

按「能力域关键词命中 + 按 ★ 排序」出 Top N，`microsoft/terminal` 会混进中文 NLP 组。
改用**精确术语表 + 噪声黑名单**（教学仓库 / awesome / 论文代码 / CTF），并按命中数
而非星标排序。

**黑名单会误伤**：`PaddlePaddle/PaddleNLP` 因为描述里有 "Awesome pretrained models"
被过滤掉过，是逐仓核验阶段才发现补入的。人工精选前要扫一眼被过滤掉的头部项。

## 第 2 步：勘察（先看清再动手）

用 Python 打印：目录树、JSON 顶层结构、`len()`、样例首条。
对 Python 源用 AST 列出模块级常量名与大小，判断"数据在哪"：

```python
tree = ast.parse(src)
for node in tree.body:
    if isinstance(node, ast.Assign):
        for t in node.targets:
            if isinstance(t, ast.Name):
                try: val = ast.literal_eval(node.value)   # 只收能字面求值的
                except Exception: continue
```

判断准则：
- **数据驱动型仓库**（题库/类型库在 JSON 或大写常量里）→ 直接提取成表；
- **算法型仓库**（常量写在函数内、AST 提取为空）→ 表很少是正常的，价值在代码，**整仓保留**并在说明里写清局限。

## 第 3 步：归一化

输出 `normalized/*.json`，统一带四段：`module / name / upstream(url+commit+license) / stats / 数据本体`。
规模统计顺手做掉（分级计数、覆盖率校验），能在早期暴露脏数据。

必做的完整性校验（逐项核对，不跳项）：
- 维度/类目覆盖：如题库应每个维度恰好 N 题，列出异常项；
- 模式串合法性：如人格 pattern 应恰好 15 位且字符集受限；
- 关键表存在性：列 KEY 清单逐项 `in tables`，打印 True/False 表。

### 两个必踩的 JSON 坑

1. `isinstance(val, str) or len(val) > 0` 对 **int 会崩**（`or` 不短路到 len）。改成：空容器才跳过，其余照收。
2. dict 用 **tuple 作键**，json.dump 报 `keys must be str...`。导出前递归 sanitize：
   tuple 键 → `"|".join(map(str, k))`；tuple → list；set → sorted list。

## 第 4 步：实跑校验（缺这步等于没交付）

写 `verify.py`，按确定性槽位编号（V1/V2/V3…）逐项跑，输出日志：

| 槽位 | 内容 |
|---|---|
| V1 | 核心算法实算一组样例输入（如八字排盘给出四柱） |
| V2 | **交叉校验**：用提取出的常量表反算同一输入，看与权威库是否一致（不一致要注明流派差异，不许掩盖） |
| V3 | 衍生能力（如大运 + 流年） |
| V4 | 引擎复刻：按官方源码逻辑在 Python 里重实现，跑极端/边界样例，验证分支（含彩蛋/兜底分支） |
| V5 | 检索可用性：关键词 + 过滤条件能命中预期条目 |

**元数据型数据集**改用这套槽位（无算法可实算时）：

| 槽位 | 内容 |
|---|---|
| V1 | 可达性：逐条 `GET /repos/{o}/{r}` 返回 200 且 `full_name` 与预期一致 |
| V2 | 协议可判定：`license.spdx_id` 非空比例；`NOASSERTION` 走 `/license` 逐字解析（见第 1 步 B） |
| V3 | 活跃度：`pushed_at` 距今天数 + `archived` 标记，**超 800 天的单独标注**（别让人引入停更依赖） |
| V4 | 归属校验：`owner.login` 在白名单内（做「大厂项目」数据集时这条是命门） |
| V5 | 覆盖完整性：每个能力域 ≥1 项，列出空域 |
| V6 | 版本证据：`GET /repos/{o}/{r}/commits/{default_branch}` 取 HEAD SHA |

## 第 5 步：交付物

```
datasets/
├── MANIFEST.json      # 三模块来源/commit/协议/记录数 + 融合公式
├── README.md          # 总览表、字段说明、校验证据、局限、下游接口建议
├── raw/               # 上游浅克隆（证据保全，含 LICENSE）
└── normalized/        # 归一 JSON，直接给 LLM 用
```

README 的「局限」一节必须写：协议约束、原作者免责声明、流派分歧/参数取值来源、
未覆盖的部分（如未做真太阳时校正、AST 只取到模块级常量）。

## 收尾

- 误建的目录要清理，但**先校验正式副本完整再删**，并在日志里打印删除前后状态。
- 把本次踩到的环境坑追加到项目日志，别只存在脑子里。

## 边界

- 只处理公开开源资产；需要授权的目标不做。
- 不修改上游数据语义；只做结构转换。转换损失（如 AST 提取不到的常量）必须写明。
