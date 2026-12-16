# chinese-fulltext-zero-results

> 分支：`skill/chinese-fulltext-zero-results` ｜ 版本：v0.1.0 ｜ 状态：beta ｜ 领域：data/search

中文全文检索「整句查不到、拆开词就能查到」的定位与修复。当 MySQL FULLTEXT / SQLite FTS5 检索出现中文整句零结果、或评测里「用户原样整句」口径远低于「人工空格分词」口径时使用。核心结论是索…

## 它解决什么

中文全文检索「整句查不到、拆开词就能查到」的定位与修复。当 MySQL FULLTEXT / SQLite FTS5 检索出现中文整句零结果、或评测里「用户原样整句」口径远低于「人工空格分词」口径时使用。核心结论是索引端与查询端分词粒度不匹配，通常不需要引入 jieba/IK 等分词器。

## 输入 / 输出

| | 内容 |
| --- | --- |
| 输入 | fts5-index, fulltext-query, mysql-fulltext |
| 输出 | diagnosis, index/query fix |
| 入口 | `SKILL.md` |

## 什么时候用

- 当 MySQL FULLTEXT / SQLite FTS5 检索出现中文整句零结果、或评测里「用户原样整句」口径远低于「人工空格分词」口径时使用。

## 什么时候不要用

- 盲目引入 jieba/IK 分词器
- 把零结果当成无数据

## 关键约束

- unknown 优先：证据不足就输出 unknown / unverifiable，不猜、不补、不四舍五入。
- 证据可追溯：每条结论写清来源、时间、模型/版本与置信度口径，分数不得写成校准概率。
- 不覆盖原始资产：原始文件只读，新产物写独立运行目录。
- 演示不等于真实：演示数据、模拟帧、未接真机的部分必须保留标识。

## 来源与进化

- 原始来源：WorkBuddy 用户技能库（本地入库，未 vendored 外部版权数据）
- 入库路径已脱敏，剔除二进制、缓存与大于 1 MB 的产物；大文件只保留指针。
- 完整做法与脚本见分支 `skill/chinese-fulltext-zero-results` 内的 `SKILL.md`。

## 进化记录

| 日期 | 版本 | 变更 |
| --- | --- | --- |
| 2026-12-16 | 0.1.0 | 从本地技能资产登记入库，建立分支与契约卡 |
