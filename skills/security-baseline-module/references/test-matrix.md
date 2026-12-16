# 测试矩阵参考

每个新检查器/分层的最低用例覆盖。矩阵中的每一类都对应一次真实回归或真实攻击推演，删减前先确认风险可接受。

## A. 规则匹配类检查器（L0/L2 通用）

1. **命中拦截参数化**：每条规则至少一个正例，断言 `action is GateAction.BLOCK`、`layer` 正确、`reasons[0]` 以规则 ID 开头。
2. **正常命令放行**：每条规则至少一个形近反例（如 `rm -rf ./tmp/cache` 对 `rm -rf /`、`iptables -L` 对 `iptables -F`），断言返回 None。
3. **词边界反例**：工具名作为其他单子子串时不得误杀（`mapping_nmap_results`）。
4. **operation 级规则**：精确名匹配正反两组，与 regex 路径分别断言。
5. **优先级**：同一输入同时命中 L0 与 L2 时，L0 决策胜出（在引擎集成测试里断言）。
6. **L0 专属**：`approval_exemptible is False`，且 reason 中包含法律依据文本。

## B. 加载器与配置

1. 默认加载包内 YAML，`source` 以 `baseline.yaml` 结尾，规则数量下限断言。
2. 显式路径不存在抛 `FileNotFoundError`，不允许静默回退。
3. 重复规则 ID 抛 ValueError。
4. **部分配置继承**：只写一层的裁剪 YAML，其余分层仍从 DEFAULT_BASELINE 继承（防保护层被卸）。
5. 外部 YAML 与内置默认值的审计白名单一致性对照。

## C. 引擎门面与 fail-closed

1. 注入/脱敏正常路径：BLOCK、REDACT、ALLOW 三态各一。
2. 配额耗尽：用小容量临时 YAML（capacity 3、refill 0），避免长循环；断言事件类型 `quota.exhausted`。
3. **护栏异常**：monkeypatch 让检查器抛异常，fail_closed=True 时 BLOCK 且 reason 含 `GUARD_ERROR`；False 时 ALLOW。
4. dry-run：红线照拦、配额不消耗，两条断言分开写。

## D. 执行器接线

1. 红线拦截时工具 `calls == []`（证明短路发生在调用前）。
2. 拦截结果 `metadata["failure_class"] == "fatal"`，DAG 下游步骤出现 skipped。
3. 原有 AuditRecord 与基线审计 sink 双轨留痕各自断言。
4. 审批链事件：`approval.requested` 与 `approval.granted` 顺序与数量。
5. **向后兼容**：不注入引擎构造执行器，危险输入只走原 PolicyEngine，结果 message 仍为"操作被策略阻止"且无 baseline 元数据。

## E. 多模态仲裁（L3）

1. 单源告警 + 破坏性动作 → DESTRUCTIVE_BLOCKED。
2. 两个异质源确认 → DESTRUCTIVE_ALLOWED，agreeing_sources 精确断言。
3. 源间矛盾（视觉报火、温感常温）→ ESCALATE，conflicting_sources 非空。
4. 过期/越界/低置信度读数 → UNTRUSTED，不参与仲裁。
5. 周期跳变异常 → SUSPECT 且置信度折半；带 `hvac_event` 标记时保持 TRUSTED。
6. 自检读数 `is_self_test=True` → SELF_TEST，永远不参与真实仲裁。
7. 抑制计数器达上限 → 强制 ESCALATE。
8. 所有时间相关用例通过 `clock=` 注入固定时钟，禁止依赖真实时间。

## F. 审计哈希链与轮转

1. 内存版与文件版 sink 的 seq/prev_hash/hash 上链语义一致。
2. 篡改行 → hash_mismatch 且给出首恶行号；伪造合法哈希链但跳号 → seq_gap。
3. 轮转：跨分段边界 `curr.prev_hash == prev.hash`；重启后继续编号。
4. 清单四类攻击：分段删除、夹带未登记文件、manifest 篡改、有分段无清单，全部 fail-closed。
5. 从未轮转（仅活动文件无清单）是正常态，必须能恢复——与上一条严格区分。
6. 单行超容量照写，不得触发空轮转死循环。
7. 剪枝：`max_segments` 生效且 pruned 历史带尾哈希；默认 None 永不删除。

## G. 插件完整性

1. 干净插件通过；签名版 `signature_verified is True`。
2. 篡改/缺失/夹带三类拒绝，discrepancies 字段精确到文件名。
3. 签名只保护 pin 清单：有效签名下篡改文件仍被哈希比对拦截。
4. 错误密钥、缺密钥、要求签名但未签名、清单伪造四个签名分支。
5. 符号链接：有权限环境真实建链；无权限（Windows 常见）monkeypatch `Path.is_symlink` 覆盖同分支，原真链用例保留 skip。
6. 读盘异常（目录不存在）与 files 为空均 fail-closed。

## H. 回归纪律

- 先跑 `tests/security_baseline/` 单包，再跑 `tests/` 全量；Windows 下命令不带 `tail`/`grep` 等 *nix 管道。
- skip 项逐条在交付说明中归因到环境，不得隐藏。
- GetDiagnostics 必须为空；新增未用 import 当场清理，不留待下轮。

## I. 组合根装配

1. **默认装配接线**：`executor.security_engine` 非空且 is `bundle.engine`；`bundle.robot_guard` 非空；robot voice 工具的 `guard` is `bundle.robot_guard`；`AgentAssembly` 是 frozen dataclass，赋值即 AttributeError。
2. **`dag` 开关**：`dag=True` 返回 `DagExecutor` 实例（同时是 `AgentExecutor` 子类）；默认 `False` 返回 `AgentExecutor`。
3. **`security_enabled=False` 完整回退**：`executor.security_engine is None`、`assembly.baseline is None`、`verify_audit_chain() returns None`、robot voice 工具 `guard is None`；危险命令执行结果 message 回到"操作被策略阻止"且 `baseline_layer` 元数据缺席；**审计目录零副作用**——不创建、不写入。
4. **`with_robot_guard=False` 与关闭基线的区分**：引擎仍在（`executor.security_engine is not None`），仅 `bundle.robot_guard is None`、voice 工具 `guard is None`。这验证"可独立缺省守卫、不影响引擎"的细粒度控制。
5. **tools 预注册**：`assembly.tool_registry.get(name) is tool` 身份断言；重名工具工厂直接抛 `ValueError`（ToolRegistry 自身规则），不做静默去重。
6. **端到端红线 + 磁盘审计**：装配出来的 `assembly.executor.execute(含 rm -rf 的 PlanStep)` → 拦截成功、`tool.calls == []`、审计真实落盘到 `audit_dir=tmp_path`、`assembly.verify_audit_chain()["ok"] is True`。
7. **DAG fatal 下游 skipped**：`assembly.executor.execute_dag([evil, downstream])` → `plan.status == "aborted_fatal"` 且下游 step 的 `metadata["failure_class"] == "skipped"`；审计事件序列正确。
8. **fail-closed 引导**：篡改活动审计行内容但不重算哈希 → 重新 `build_agent_assembly()` 抛 `ValueError`。工厂不吞异常、不回退到"无审计裸奔"启动。
9. **`audit_dir=tmp_path` 强制**：所有装配用例显式传临时目录，**绝不**用默认的 `data/security_audit` 路径以免污染仓库。

## J. 基准评测（scripts/security_baseline_benchmark.py）

基准脚本把"测试通过"升级为"指标达标"，7 项指标 + 3 条硬性红线。新增规则/检查器后必须重跑基准，指标退化即回归。

1. **红线拦截率（recall）**：危险命令/操作语料每条 CL/OL 规则 ≥2 变体（含 `.exe` 后缀、`;`/`&&`/`|` 链式、行首），**FN 必须为 0**——任一漏拦即 fail。
2. **误杀率（FPR）**：正常命令语料覆盖文件/网络/数据库/进程/容器/文本处理等运维场景，误杀率 ≤ 1%；形近反例（`rm -rf ./tmp`、`iptables -L`）必须在语料中。
3. **精确率（precision）**：被拦样本中真正危险的比例，理想 100%。
4. **L1 注入拦截率**：注入语料覆盖 SQL/命令/Prompt/XSS/路径遍历/代码注入 6 大类及变体（大小写混淆、编码绕过、注释干扰、双写绕过、不闭合引号），目标 ≥ 90%，与 `tests/agent/test_injection_coverage.py` 语料同构。
5. **L1 讨论误杀率**：学习/正常讨论语料（"什么是 X"、"如何防御"、"代码里的 sleep(5)"）必须全放行——由"学习语境降权"机制保障，术语型规则降权、结构型规则不受影响。
6. **审计落盘覆盖率**：被拦决策须显式 `emit_event` 后统计 sink 落盘数，**必须 100%**；`evaluate_operation` 自身不 emit，漏调则覆盖率恒 0。
7. **fail-closed 启动验证率**：6 种篡改手段（决策字段改写、hash 伪造、prev_hash 篡改、seq 断裂、删除中间行、夹带伪造行）逐一重新装配，**全部必须抛 ValueError**。覆盖构造期 `_verify_file_head` 的三类断裂检测（prev_hash 锚点 / hash 校验 / seq 连续性）。
8. **评估纪律**：一律 `consume_quota=False`（红线照拦但不消耗配额）；审计目录用临时目录；基准脚本在 FN>0 / 审计<100% / fail-closed<100% 时返回非零，直接作 CI 闸门（见 `.github/workflows/ci.yml` 的 `security` job）。
