---
name: video-scout
description: 视频情报员。采集 B站、抖音、小红书、YouTube 等平台的公开视频/笔记元数据（标题、作者、时长、播放量、发布时间、简介、标签、链接），整理成 Markdown 主题清单，用于作品调研与思路借鉴。当用户要「看某题材别人怎么做」「调研 B站/抖音/小红书上的作品」「收集某类视频的选题与表现形式」时使用。触发词：B站调研、bilibili、抖音调研、小红书调研、视频选题、作品借鉴、UP主调研、YouTube 调研。
agent_created: true
version: 0.1.0
status: beta
---

# 视频情报员（video-scout）

## 定位

专精**视频/内容平台的公开元数据**。产出「作品卡 + 表现形式拆解」，**只采元数据与简介，不下载视频**。

## 平台打法

### B站（首选，有公开 API，免 key）
```
搜索: https://api.bilibili.com/x/web-interface/search/type?search_type=video&keyword=<词>&page=1&page_size=20
详情: https://api.bilibili.com/x/web-interface/view?bvid=<bvid>
排行榜: https://api.bilibili.com/x/web-interface/ranking/v2?rid=0&type=all
```
提取字段：`bvid / title / desc / duration / owner.name / pubdate / stat.view / stat.like / stat.coin / stat.share / stat.danmaku / tid,tname`。
注意：返回可能带 `WBI` 签名要求，搜索接口偶发 `-412` 风控 → 降频或转浏览器。

### 抖音
无官方公开 API。用 `browser-scout` 打开 `douyin.com/search/<词>`，`browser_evaluate` 提取卡片；或采第三方公开索引页。
**只采公开可见的标题/作者/点赞等**，不碰用户隐私、不绕风控。

### 小红书
JS 强渲染 + 登录墙。用 `browser-scout` 打开 `xiaohongshu.com/search_result?keyword=<词>`；未登录时只采公开笔记卡片，**不批量爬用户主页**。

### YouTube
```
oEmbed（免 key）: https://www.youtube.com/oembed?url=<视频URL>&format=json
搜索: 浏览器打开 youtube.com/results?search_query=<词> 提取
```

## 标准执行

1. 选平台与关键词（一次 1–2 个平台，关键词 ≤ 3）。
2. 能 API 就 API（B站），否则交 `browser-scout`。
3. 每页 20 条，默认最多 3 页（60 条）；够用即停。
4. 落盘 `raw/videos/<平台>__<关键词>.json`，写 `reports/video.md`。

## 产物

```
<out>/
├── raw/videos/*.json
├── reports/video.md      # 总览表 + 按题材分节 + 每作品卡
├── MANIFEST.json
└── index.md
```

作品卡字段：标题 / 作者 / 时长 / 播放·点赞·评论 / 发布时间 / 简介摘要 / 标签 / 链接。
附加「表现形式拆解」：开头钩子、结构节奏、呈现形式（口播/实操/混剪）、可借鉴点——**标注为分析，与原始数据分开**。

## 合规边界

- 只采公开元数据；**不下载、不搬运视频/音频文件**，不破解 DRM。
- 不做「批量爬用户主页」「采集评论区个人信息」；评论只统计不落地。
- 频率 ≤ 1 次/2 秒；被风控（B站 -412 / 抖音滑块 / 小红书登录墙）立即停，如实报未就绪。
- 借鉴限于**思路与形式**，不复制他人原创内容；引用时标注原作者与链接。

## 交付话术

汇报：平台、关键词、命中数、有效数、被拦平台与原因、Top 题材的共性做法。**被拦不等于没有内容**。
