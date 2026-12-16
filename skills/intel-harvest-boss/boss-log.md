# boss-log

## 2026-12-02 首测：Agent 架构主题

- 任务特征：技术选型 + 架构借鉴，指定「GitHub + CSDN 等技术社区」。
- 选择：`oss-hunter`（GitHub REST API + gh_harvest.py）+ `community-scout`（CSDN 搜索，WebFetch）。
- 结果：
  - GitHub 8 个项目（★1000+，近 900 天活跃），README 架构摘录成功。
  - CSDN 搜索页 WebFetch 直接可用，返回结构化摘要；博客园两个搜索入口均 404。
- 教训：
  - GitHub 搜索页 DOM 里没有 `article`，`browser_evaluate` 取不到，**GitHub 一律走 API**。
  - `agent-browser` / Playwright 对 GitHub 搜索页不是最优通道，别用它抓 GitHub。
  - 未认证 GitHub 配额：core 60/h，一次 8 项目带 README 耗 8 core，够用；批量前先查 `/rate_limit`。
- 待补：B站/抖音/小红书通道未实测（需真实关键词与风控验证）。
