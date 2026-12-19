---
name: aimy-skill
description: AI 原生渗透测试工具包，提供 98 条顶层命令与 MCP 接入，覆盖信息收集、攻击面发现、定向检测、验证穿透与报告。当任务是在明确授权的目标上做安全测试、CTF 或漏洞研究时使用；不用于未授权目标或生产环境盲扫。
version: 0.1.0
status: beta
---

# aimy-skill

> 版本 v0.1.0 ｜ 分支 `skill/aimy-skill` ｜ 上游 v3.8.1（MIT）｜ 仅限授权环境

这是一个 **验证判定层** 工具包：人工或爬虫发现可疑点后，用它快速确认、取证据、出报告；它不是全站盲扫器。所有命令输出结构化 JSON（含 `_meta`，JSONL 每行均有），便于 Agent 直接解析。

## 什么时候用

- 在**已获得明确书面授权**的目标上做安全测试、CTF 或漏洞研究。
- 需要把可疑点路由到具体检测命令，并拿到结构化证据。
- 需要以 MCP 方式把渗透检测能力接进 Agent。

## 什么时候不要用

- 未授权目标、他人系统、生产环境全量盲扫。
- 把工具的 `confidence` 或单次响应差异当成已确认漏洞。
- 没有人工复测就对外发布报告。

## 运行方式

```bash
python main.py <command> [args]
python main.py --json doctor        # 装后自检：依赖 / Kali / 浏览器 / OOB / 目录权限
python main.py list                 # 列出全部命令
python main.py --json manifest      # 命令契约（与 data/tools.json 同 schema）
python -m tools.export_manifest     # 从运行时解析器再生成 data/tools.json
python -m aimy_mcp.server           # MCP 接入（默认排除本地执行类，见 aimy_mcp/server.py）
```

安装：

```bash
python -m venv .venv
.venv/bin/pip install -e ".[dev]"     # Windows: .venv\Scripts\pip install -e ".[dev]"
```

## 六步工作流

1. **信息收集**：`recon TARGET --deep` / `waf TARGET` / `portscan` / `dirfuzz`
2. **攻击面**：`crawl` / `param-mine` / `graphql` / `api-surface`
3. **登录保活**：`login --auth-url URL --auth-type form --auth-user U --auth-pass P` → 返回 `session_id`（会话写入已忽略的 `data/sessions/`）
4. **定向检测**：按路由表选命令，追加 `--session-id <id>` 保持登录态
5. **验证穿透**：工具自带负对照与误报过滤，报告前人工复测一次
6. **报告**：接口 + 参数 + payload + 响应差异 + 影响面 + 复现步骤

## 可疑点路由（节选）

| 可疑点 | 命令 | 技能文件 |
| --- | --- | --- |
| 数字 id 参数 | `sqlcheck` / `sqli-weaponize` | `sqli-sql-injection/SKILL.md` |
| 输出/回显点 | `xsscheck` / `xss-validate` | `xss-cross-site-scripting/SKILL.md` |
| swagger / api-docs | `api-surface` | `api-authorization-and-bola/SKILL.md` |
| 上传接口 | `upload-shell` | `upload-insecure-files/SKILL.md` |
| 命令执行点 | `cmdi` | `cmdi-command-injection/SKILL.md` |
| 模板渲染点 | `ssti` | `ssti-server-side-template-injection/SKILL.md` |
| 文件下载/路径参数 | `lfi` | `path-traversal-lfi/SKILL.md` |
| 外联请求参数 | `ssrf` / `ssrf-pwn` | `ssrf-server-side-request-forgery/SKILL.md` |
| 双账号越权 | `idor` | `idor-broken-object-authorization/SKILL.md` |
| JWT/Token | `jwt` / `jwt-exploit` | `jwt-oauth-token-attacks/SKILL.md` |
| WAF 拦截 | `waf` / `waf-heavy` / `poja` | `waf-bypass-techniques/SKILL.md` |

完整路由表见 `AGENTS.md`。104 份细分技能在 `ai-mian/hack-skills/skills/`。

## 铁律

- **授权先行**：仅在自有资产、靶场或书面授权目标上使用；记录授权范围与时间窗。
- **unknown 优先**：证据不足返回 `unknown` / `unverifiable`，不猜、不补、不把分数写成校准概率。
- **证据可追溯**：每条结论带接口、参数、payload、响应差异与复现步骤。
- **不覆盖原始资产**：会话、扫描产物写入独立目录；不改动目标系统数据。
- **演示不等于真实**：测试夹具中的 JWT / token 均为示例，不是真实凭据；演示结果必须标注。
- **报告前人工复测**：工具输出是线索，不是最终结论。

## 来源与许可

上游 `https://github.com/Prohao42/aimy-skill`，MIT（Copyright 2026 yangdada863）。
内嵌的 `ai-mian/hack-skills` 为 VillanCh 的 MIT 项目，原 LICENSE 已保留。详见 `references/PROVENANCE.md`。
