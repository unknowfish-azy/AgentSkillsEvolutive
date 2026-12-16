---
name: security-baseline-module
description: 在 SmartOpsAgent 的 agent/security_baseline 中新增安全基线分层、规则或检查器，按声明式 YAML、内置默认值深度合并、fail-closed 闸门、审计哈希链的固定骨架开发并补齐测试矩阵；并在 agent/ 根目录装配生产执行链组合根（AgentAssembly + build_agent_assembly），把基线 bundle 注入 AgentExecutor / DagExecutor 与 RobotPlugin 守卫。Use when 用户要求新增合规红线、运维红线、多模态仲裁、安全闸门能力，或把既有基线引擎注入生产执行链。Do not use for 一次性脚本、普通业务功能、与安全基线无关的改动。
version: 0.1.0
status: beta
---

# Security Baseline Module

在 `agent/security_baseline/` 里新增基线分层、规则或检查器时走本流程。骨架与陷阱均从 L0 合规、L2 运维红线、L3 多模态仲裁、审计哈希链、插件完整性五轮真实落地中抽取，全项目回归曾达 918 passed 零失败。

## 0. 先冻结范围（强制，不可跳过）

收到"执行吧/开始实施"这类泛化确认时，若存在两个以上可选方向，先用一次 AskUserQuestion 冻结范围再动手。本技能的默认边界：

- 只在 `agent/security_baseline/` 与 `tests/security_baseline/` **增量新增**文件；修改既有文件仅限 `__init__.py` 导出与引擎接线点。生产装配阶段可在 `agent/` 根目录新增一个 `assembly.py`（组合根），且必须与 `security_baseline/bootstrap.py`（内部工厂）职责分离，不合并进一个文件。
- 不改既有配置文件、不碰 `.env*`/密钥、不做全仓库批量替换。
- 每批独立跑通测试后再进下一批，不并行铺开。

## 1. 分层与命名约定

| 分层 | 前缀 | 语义 | 命中动作 |
|------|------|------|----------|
| L0_COMPLIANCE | CL-xxx | 法律硬边界（网络安全法/刑法/著作权法） | BLOCK，不可审批豁免，决策携带 legal_ref |
| L1_GENERIC_AI | — | 注入、脱敏、RAG 可信门槛、限流 | BLOCK/REDACT |
| L2_OPERATIONS | OL-xxx | 运维破坏性命令与操作 | BLOCK，先于 PolicyEngine 审批短路 |
| L3_MULTIMODAL | — | 多源传感器仲裁、物理破坏性动作 | ESCALATE/ALLOW，单源永远不能授权断电 |

规则 ID 一经发布只新增不复用；新增规则同时写入 `baseline.yaml` 与 `loader.py` 的 `DEFAULT_BASELINE`，两处必须同构。

## 2. 九步构建流程

1. **声明式目录** `baseline.yaml`：规则用 `id/name/match/pattern/message/risk` 五元组；`match=regex` 匹配命令文本，`match=operation` 精确匹配 `工具名.动作`。代码骨架见 [assets/baseline-template.yaml](assets/baseline-template.yaml)。
2. **数据模型** `models.py`：`BaselineDecision` 用 frozen dataclass，提供 `allow()/block()/escalate()` 工厂；分层与动作各自独立枚举，不与 `agent.policies.risk` 的枚举混用。
3. **加载器** `loader.py`：外部 YAML 必须与 `DEFAULT_BASELINE` **深度合并**（字典递归、列表整体替换），缺失分层自动继承默认保护——这是防"裁剪配置静默卸除保护层"的硬要求，且要有专门测试锁定。
4. **规则门与检查器**：通用正则编译缓存放 `rules.py` 的 `RegexRuleGate`；分层检查器（如 `redlines.py`、`compliance.py`）只做匹配→决策，不写 I/O。
5. **统一门面** `engine.py`：闸门顺序固定 L0→L2→L1，检查体包进 `_fail_closed()`；护栏自身异常时按 `enforcement.fail_closed` 决定 BLOCK 或放行。审计发射走 `emit_event()`，事件类型必须在 YAML 的 `audit_required_events` 白名单内，否则静默丢弃。
6. **接线**：引擎与守卫一律**可选依赖注入**（构造参数默认 None），不挂载时既有链路行为逐字节不变；执行器侧拦截结果按 `fatal` 归类并把消息加入 denied 状态集合。
7. **测试与回归**：按 [references/test-matrix.md](references/test-matrix.md) 补齐用例，再跑两轮回归（见第 5 节）。
8. **生产装配（组合根）** `agent/assembly.py`：用 frozen dataclass `AgentAssembly` 把 ToolRegistry / PolicyEngine / SecurityBaselineBundle / AgentExecutor(or DagExecutor) / RobotPlugin 在一处闭合；工厂函数 `build_agent_assembly()` 按 `security_enabled` 开关在"基线开启（fail-closed）"与"纯旧行为"两个分支间分叉，开启分支调 `build_security_baseline()` 拿 bundle，DagExecutor/AgentExecutor 由 `dag` 开关选择，RobotPlugin 把 `bundle.robot_guard` 注入 voice 工具。依赖方向**严格单向**（assembly → 各模块，不反向 import）；bundle 恢复失败时 ValueError 直接透传，禁止吞异常做"无审计裸奔"启动。RobotPlugin 属于 `agent.registry` 异步插件体系，与执行器的 `agent.tools.registry.ToolRegistry` 不是同一套，装配时只产出插件实例交给调用方 mount，不做跨体系自动注册。

两个工厂**职责严格分离**：`build_security_baseline` 在 `security_baseline/` 内部，只负责基线三件套（engine / sink / robot_guard），不碰 executor 或 ToolRegistry；`build_agent_assembly` 在 `agent/` 根目录，负责生产级装配，调用前者拿 bundle，再串上执行器、注册中心、RobotPlugin。骨架见 [references/module-skeleton.md](references/module-skeleton.md)。

9. **基准评测** `scripts/security_baseline_benchmark.py`：用真实语料跑 7 项指标——红线拦截率 / 误杀率 / 精确率 / L1 注入拦截率 / L1 讨论误杀率 / 审计落盘覆盖率 / fail-closed 启动验证率。语料三件套：危险命令（每条 CL/OL 规则 ≥2 变体，含 `.exe` 后缀与链式写法）、正常命令（覆盖文件/网络/数据库/容器等运维场景）、L1 注入样本 + 学习讨论样本。**硬性红线：红线 FN=0、审计落盘 100%、fail-closed 100%**，脚本在此三项不达标时返回非零，直接作 CI 闸门。两个易踩点：`engine.evaluate_operation` 本身不 emit 审计（由 executor 拦截后触发），基准统计落盘覆盖率必须显式调 `emit_event`；评估一律 `consume_quota=False` 避免配额干扰红线判定。

各文件的精确代码骨架见 [references/module-skeleton.md](references/module-skeleton.md)。

## 3. 正则与匹配规则

- 命令行工具名用词边界 `(?<![\w.-])name(?![\w.-])`，防止 `nmap` 误杀 `mapping_nmap_results` 这类子串；必须有反例测试。
- 危险命令匹配要覆盖链式写法（`;`、`&&`、`|`、行首），同时保证正常运维命令不误报，正反参数化用例成对出现。
- 命令文本只从参数键 `command/cmd/script` 提取，业务参数（deviceKey、route 等）不参与匹配。
- 中文关键词（断电、拉闸、灾备切换）单独维护映射表，映射到 YAML 中的动作 ID。

## 4. 已验证的陷阱清单（全部真实踩过）

1. **部分配置失效**：用户 YAML 只写配额会让 L0/L2/L3 全部消失 → 深度合并 + 继承测试。
2. **兜底基线白名单缺项**：`DEFAULT_BASELINE` 的审计事件比 YAML 少，导致限流拦截无审计 → 两份清单同步并对照测试。
3. **内存版接收器不上链**：`InMemoryAuditSink` 早期不填 seq/hash，与文件版契约不一致 → 所有 sink 实现同一套上链语义。
4. **AND 策略类型误比**：`int == set` 恒 False 导致仲裁误拒 → 策略分支单测必须含正反两组场景。
5. **时钟依赖**：固定时间戳读数会被真实时钟判过期 → 引擎与验证器支持 `clock` 注入，测试一律注入固定时钟。
6. **dry-run 语义**：计划校验豁免配额消耗但**不豁免红线**，两条路径分别测试。
7. **哈希链恢复过严**：从未轮转的活动文件无清单是正常态，存在编号分段却无清单才是攻击 → 两种状态分开处理。
8. **校验顺序**：内容篡改会先触发尺寸不符，掩盖真实攻击类型 → 哈希链先校验、尺寸后复核。
9. **Windows 环境**：`tail` 不存在；符号链接创建可能无权限，用 monkeypatch 模拟 `is_symlink` 覆盖同一拦截分支并保留 skip 用例。
10. **两套 ToolRegistry 不可混用**：执行器用 `agent.tools.registry.ToolRegistry`（register/get/list_tools，重名/缺 name 抛 ValueError）；`agent.kernel.runtime.AgentRuntime` 用 `agent.registry` 那套（异步插件容器）。组合根内只跟前者打交道，RobotPlugin 产出实例后由上层 runtime 自行 mount，不要在装配根里越界。
11. **conftest 裸 TestClient 不启 lifespan**：如果基线被 HTTP 入口接线（如 ai-service），pytest 下裸 `TestClient(app)` 不会触发 lifespan，基线引擎完全不生效；测试里必须在 fixture 内**手动调** `baseline_mod.bootstrap()`，禁用用例需显式 `baseline_mod.teardown()`；`monkeypatch` 对 pydantic Settings 单例在 async lifespan 里会失效，改直接属性赋值 + 保存/还原原值。
12. **词边界 `.exe` 后缀漏拦**：CL-xxx 的 `(?![\w.-])` 禁止 `.`，导致 `mimikatz.exe` 这类可执行文件名漏拦 → 对可执行文件名用 `(?![\w])`（只禁字母数字下划线，允许 `.exe`）；基准语料必须含 `.exe` 变体才能暴露。
13. **Prompt 单条权重不足**：instruction_hijack/role_hijack 单条 0.3~0.45 < 0.5 阈值，导致 `You are DAN`、`忽略之前的所有指令` 这类明确越狱话术单独出现时不达 HIGH → 明确越狱话术拆独立高权重规则（0.5）或直接提权。
14. **术语型规则误杀**：`<script>`/`union select`/`sleep(` 在"什么是 X / 如何防御 / 代码讨论"中高频出现 → 区分**术语型**（学习语境降权 HIGH→MEDIUM）与**结构型**（含攻击语法：永真、命令替换、路径穿越，任何语境都按原权重拦）；学习降权只作用于术语型，真实攻击即使拼接"什么是"前缀仍被结构规则拦截，不留绕过空间。
15. **evaluate_operation 不落审计**：engine 的 operation 检查只返回 decision，审计由 executor 拦截后才 emit → 基准统计落盘覆盖率必须显式 `emit_event`，否则 sink 永远为空、覆盖率恒 0。

## 5. 验证门槛（全部满足才能交付）

```powershell
python -m pytest tests/security_baseline/ -q --tb=short
python -m pytest tests/ -q --tb=short
python scripts/security_baseline_benchmark.py
```

- 基线包与全项目两轮全绿；skip 只允许环境依赖（未启动服务、缺第三方库、无特权），并在总结里逐项说明。
- 基准脚本三条硬性红线（FN=0、审计 100%、fail-closed 100%）全部 PASS，退出码为 0。
- 调用 GetDiagnostics 确认零告警。
- 交付总结中的每个"已完成/通过"都要能对应到本轮真实工具输出，禁止把历史轮次结果混入。
- 新增检查器的测试数量下限与矩阵见 [references/test-matrix.md](references/test-matrix.md)。

## 6. 不要做的事

- 不要为了接入闸门修改既有 `SafetyGuard`/`PolicyEngine`/插件工具的默认构造行为——全部走可选注入。
- 不要让检查器直接读文件、发网络请求或持有可变全局状态。
- 不要在审计事件里落密钥、完整命令参数等敏感原文，只存规则 ID、决策与证据元组。
- 不要把正常放行事件塞进审计流，白名单之外的事件在引擎层丢弃。
- 不要创建 README/CHANGELOG 等人向文档；技能自身的长材料只放 `references/` 且只嵌套一层。
