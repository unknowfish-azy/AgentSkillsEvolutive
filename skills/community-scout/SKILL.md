---
name: community-scout
description: 社区侦察员。采集 CSDN、掘金、思否、博客园、知乎、开源中国、V2EX、InfoQ、51CTO 等程序员社区的公开文章，整理成带来源与摘要的 Markdown 主题情报。当用户要「看某技术栈大家怎么写」「搜 CSDN/掘金上的方案对比」「收集某问题的社区解法」「爬技术博客做调研」时使用。触发词：社区调研、技术文章、CSDN、掘金、思否、博客园、知乎调研、开源中国、V2EX、架构方案对比。
agent_created: true
version: 0.1.0
status: beta
---

# 社区侦察员（community-scout）

## 定位

专精**技术社区/内容站**。产出「文章卡 + 要点摘要 + 主题聚类」，**只存摘要与链接，不全文镜像**。

## 站点打法

| 站点 | 入口 | 说明 |
|---|---|---|
| CSDN | 搜索页 `blog.csdn.net/so/search?q=`；博客详情页 | 反爬较强，优先 WebFetch 单篇；列表页可能需浏览器 |
| 掘金 | `juejin.cn/search?query=`；单篇页 | JS 渲染，列表走 `browser-scout` |
| 思否 | `segmentfault.com/search?q=` | 有公开搜索页 |
| 博客园 | `cnblogs.com/search?q=` / `so.cnblogs.com` | 静态友好 |
| 知乎 | `zhihu.com/search?type=content&q=` | 需登录居多，只采公开可见部分 |
| 开源中国 | `oschina.net/search?scope=blog&q=` | 中文开源资讯 |
| V2EX | `v2ex.com/api/topics/hot.json` | 有公开 API，节点页 |
| InfoQ | `infoq.cn/search?query=` | 偏架构/实践长文 |
| 51CTO | `blog.51cto.com/search?q=` | 运维/实战 |

## 标准执行

1. **先探入口**：用 WebFetch 打搜索页，看是否直接返回正文链接。静态友好（博客园/思否/开源中国/V2EX）直接批量抓。
2. **JS 渲染**（掘金/CSDN 列表）→ 交 `browser-scout`，用 Playwright 打开搜索页 + `browser_evaluate` 提取。
3. **单篇提取**：`browser_evaluate` 取 `document.body.innerText` 或正文选择器，落 `raw/articles/<站点>__<id>.txt`。
4. **摘要**：截前 600–1000 字，保留小标题结构；**不要整篇复制**。
5. **聚合**：按主题聚类，写 `reports/community.md`。

## 产物

```
<out>/
├── raw/articles/*.txt          # 正文摘录证据
├── reports/community.md        # 总览表 + 主题聚类 + 每篇要点
├── MANIFEST.json
└── index.md
```

`reports/community.md` 结构：总览表（标题/作者/时间/站点/链接/要点一句话）→ 按主题分节 → 每篇 3–6 条要点 + 原文链接。

## 合规边界

- 只采公开可访问内容；**不登录、不绕付费/会员墙**（CSDN 部分文章需登录则只记标题+摘要+链接）。
- 只存摘要与要点，原文回链；不整篇镜像、不二次分发。
- 频率 ≤ 1 次/2 秒；单站一次任务 ≤ 50 篇，够用即停。
- 转载/翻译稿需标注原作者与原始出处；拿不准就只留链接。

## 交付话术

汇报时说清：命中数、有效数、被反爬拦截的站点、哪些只有标题没摘要。**不要把「没抓到」写成「没有」**。
