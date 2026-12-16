---
name: oss-hunter
description: 开源猎手。抓取 GitHub / Gitee / GitLab 公开开源仓库，做技术选型与架构借鉴，产出带来源与协议的 Markdown 项目卡。当用户要「找某方向的开源项目」「调研某领域有哪些开源实现」「借鉴某个开源项目的架构」「爬 GitHub 项目做技术选型」时使用。内置可运行脚本 scripts/gh_harvest.py（GitHub REST API + README 架构摘录）。触发词：找开源项目、GitHub 调研、开源选型、借鉴架构、爬 GitHub、Gitee 项目、开源竞品。
agent_created: true
version: 0.1.0
status: beta
---

# 开源猎手（oss-hunter）

## 定位

专精**代码托管平台上的公开仓库**。产出「项目卡 + 架构借鉴要点 + 协议风险」，不做数据集归一化（那是 `opensource-dataset-harvest` 的活）。

## 首选通道

| 平台 | 通道 | 备注 |
|---|---|---|
| GitHub | REST API + `scripts/gh_harvest.py` | 页面 DOM 不稳，实测 `article` 选择器取不到；一律走 API |
| Gitee | `https://gitee.com/api/v5/search/repositories?q=` | 中文项目覆盖好；配额宽松 |
| GitLab | `https://gitlab.com/api/v4/projects?search=` | 需自建实例时换 base |

有 `GITHUB_TOKEN` 环境变量就带上（5000/h）；没有则未认证（core 60/h、search 10/min）。**先跑脚本自检配额**，core 剩余 < 20 时只做 search、不拉 README。

## 标准执行

```bash
python <本技能目录>/scripts/gh_harvest.py \
  --query "agent memory" --min-stars 300 --max-age-days 800 \
  --limit 20 --out <PROJECTS>/_IntelHarvest/<slug>
```

- 多关键词：`--query "agent" --query "memory"`（脚本内是 AND）。
- 组织扫描优于关键词宽查询：`--org TencentCloud --org TencentARC`，一次 100 条且不跑偏。
- 只要列表不要 README：加 `--no-readme`。
- 协议存疑逐字解析：加 `--license-check`（耗 core 配额，限量）。

## 硬规则（踩过的坑）

1. **配额**：search 10 次/分，脚本已内置 7s 间隔；core 60/h，是稀缺资源，规划好再请求。403 是限流不是故障，退避重试。
2. **`NOASSERTION` 是假警报**：腾讯系等自有前置声明会让 GitHub 识别失败。**绝不可当「无许可证」汇报**，需 `--license-check` 逐字读 LICENSE 正文。
3. **组织名会写错**：`Tencent-BlueKing`→`TencentBlueKing`、`TencentAlloyTeam`→`AlloyTeam`；写错返回 422 而非 404，别误判成权限问题。
4. **腾讯系不止 Tencent**：`TencentCloud`、`TencentARC`、`TencentBlueKing`、`TarsCloud`、`AlloyTeam`、`polarismesh`、`TencentCloudBase`、`TencentYoutuResearch`。
5. **黑名单会误伤**：按描述过滤 awesome/教学仓库时，人工扫一眼被过滤的头部项（`PaddleNLP` 曾被误杀）。
6. **别把高星无关仓库当命中**：`microsoft/terminal` 会混进中文 NLP 组。用精确术语表 + 按命中数排序，不要只看星。

## 产物

```
<out>/
├── index.md
├── MANIFEST.json          # url / fetched_at / license / raw 路径
├── raw/repos.json         # 结构化记录
├── raw/readmes/*.md       # README 原文证据
└── reports/oss.md         # 总览表 + 每项目卡 + 架构借鉴
```

## 架构借鉴写法

从 README 摘「架构 / Architecture / 设计 / Pipeline / 技术栈」段落，**照抄不编造**，注明「摘自 README」。
再补三行自己的判断：① 分层方式；② 可复用的设计点；③ 引入风险（协议/依赖/活跃度）。
判断部分必须标注为「分析」，与原文摘录区分开。

## 合规边界

- 只采公开仓库；保留 LICENSE 证据；GPL/AGPL 系单独标红（宿主 MIT/Apache 时不兼容）。
- 不镜像整站、不绕过分页/限流；不做商业再分发。
- 需要私有仓库 → 让用户自备 token，且只做用户有权访问的范围。
