# aimy-skill

> 分支：`skill/aimy-skill` ｜ 版本：v0.1.0 ｜ 状态：beta ｜ 领域：security/pentest

AI 原生渗透测试工具包：统一 check() 接口与结构化 JSON，覆盖信息收集、注入检测、攻击链验证与报告；仅限授权环境。

## 它做什么

aimy-skill 是 **AI 原生、可嵌入 Agent 的渗透测试验证层**：上游 v3.8.1，149+ 模块、98 条顶层命令、104 份细分技能、2946 项测试。它把可疑点路由到具体命令，用统一 `check()` 接口返回结构化 JSON，供 Claude Code / Cursor / AutoGPT / MCP 客户端直接消费。

```text
可疑点 → 信息收集 → 攻击面 → 登录保活 → 定向检测 → 验证穿透 → 报告
```

## 输入 / 输出

| | 内容 |
| --- | --- |
| 输入 | 目标 URL / 主机、session-id、CLI 参数、MCP tool call |
| 输出 | 结构化 JSON（含 `_meta`）、JSONL、证据与 Markdown 报告 |
| 入口 | `python main.py <command>`；MCP：`python -m aimy_mcp.server` |

## 什么时候用

- 在**已授权**目标上做安全测试、CTF 或漏洞研究。
- 需要把发现的可疑点快速判定并取证，而不是全站盲扫。
- 需要把检测能力以 MCP 方式接入 Agent。

## 什么时候不要用

- 未授权目标、他人系统、生产环境盲扫。
- 把单次响应差异或 `confidence` 当成已确认漏洞。
- 没有人工复测就对外发布报告。

## 最小调用

```bash
python -m venv .venv
.venv/bin/pip install -e ".[dev]"     # Windows: .venv\Scripts\pip install -e ".[dev]"
python main.py --json doctor
python main.py recon TARGET --deep
python main.py sqlcheck "http://target/page?id=1" --session-id <id>
python -m aimy_mcp.server
```

## 目录要点

| 路径 | 作用 |
| --- | --- |
| `main.py` / `cli/` | 命令入口与解析器 |
| `tools/` | 各检测模块（统一 `check()` 契约） |
| `engine/` / `aimy_mcp/` | 编排与 MCP 服务 |
| `ai-mian/hack-skills/skills/` | 104 份细分攻防技能（VillanCh, MIT） |
| `data/tools.json` | 命令契约与清单 |
| `tests/` | 2946 项测试 |
| `payload_seeds/` / `wordlists/` | 载荷种子与字典（仅授权测试） |

## 关键约束

- 仅限自有资产、靶场或书面授权目标；记录授权范围与时间窗。
- unknown 优先；证据不足不猜、不补、不把模型分数写成校准概率。
- 每条结论带接口、参数、payload、响应差异、影响面与复现步骤。
- 原始资产只读；会话与产物写独立目录。
- 测试夹具里的 JWT/token 是示例，不是真实凭据；演示结果保留 DEMO 标识。
- 报告前必须人工复测一次。

## 来源与进化

- 上游：`https://github.com/Prohao42/aimy-skill`（MIT，Copyright 2026 yangdada863）
- 内嵌集合：`ai-mian/hack-skills`（MIT，Copyright 2026 VillanCh），原 LICENSE 保留
- 入库方式：整仓库原样登记，未 vendored 外部版权内容；详见 `references/PROVENANCE.md`

## 进化记录

| 日期 | 版本 | 变更 |
| --- | --- | --- |
| 2026-12-19 | 0.1.0 | 从上游 v3.8.1 首次登记入库，建立 `skill/aimy-skill` 分支 |

> 本地入库说明：本机安全软件拦截了 `tools/file_upload.py` 与 `ai-mian/hack-skills/skills/upload-insecure-files/SCENARIOS.md`，这两个文件未随本分支入库；依赖它们的上传相关命令需从上游仓库另行获取。
