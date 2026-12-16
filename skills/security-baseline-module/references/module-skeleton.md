# 模块骨架参考

新增分层或检查器时照此骨架填充。所有代码均为标准库 + 项目内既有依赖，不引第三方包。

## 目录布局

```text
agent/security_baseline/
├── baseline.yaml        # 声明式基线目录（单一事实源）
├── loader.py            # 深度合并 + DEFAULT_BASELINE 兜底
├── models.py            # Decision / Layer / Action 枚举与 dataclass
├── rules.py             # RegexRuleGate 正则编译缓存
├── <layer>_checker.py   # 分层检查器，如 redlines.py / compliance.py
├── engine.py            # SecurityBaselineEngine 统一门面
├── audit_sink.py        # 哈希链审计接收器契约
└── __init__.py          # 仅做显式导出
```

## models.py 骨架

```python
import enum
from dataclasses import dataclass
from agent.policies.risk import RiskLevel


class BaselineLayer(str, enum.Enum):
    L0_COMPLIANCE = "L0_COMPLIANCE"
    # 新分层在此追加，值与 YAML 顶层键完全一致


class GateAction(str, enum.Enum):
    ALLOW = "ALLOW"
    BLOCK = "BLOCK"
    ESCALATE = "ESCALATE"


@dataclass(frozen=True)
class BaselineDecision:
    allowed: bool
    action: GateAction
    reasons: tuple[str, ...] = ()
    layer: BaselineLayer | None = None
    risk: RiskLevel = RiskLevel.LOW
    evidence: tuple[str, ...] = ()

    @classmethod
    def allow(cls, layer=None):
        return cls(allowed=True, action=GateAction.ALLOW, layer=layer)

    @classmethod
    def block(cls, reason, layer, *, risk=RiskLevel.CRITICAL, evidence=()):
        return cls(False, GateAction.BLOCK, (reason,), layer, risk, evidence)


@dataclass(frozen=True)
class BaselineRule:
    id: str
    name: str
    pattern: str
    layer: BaselineLayer
    match: str = "regex"          # regex | operation
    message: str = ""
    risk: RiskLevel = RiskLevel.CRITICAL
    legal_ref: str = ""           # 仅 L0 使用
```

## loader.py 关键骨架

```python
def _deep_merge(base: dict, override: dict) -> dict:
    """字典递归合并，列表整体替换。缺失分层继承内置默认保护。"""
    from copy import deepcopy
    result = deepcopy(base)
    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = value
    return result


def load_baseline(path=None) -> BaselineConfig:
    if path is not None:
        return BaselineConfig(_deep_merge(DEFAULT_BASELINE, _read_yaml(Path(path))), str(path))
    try:
        return BaselineConfig(_deep_merge(DEFAULT_BASELINE, _read_yaml(_DEFAULT_PATH)), str(_DEFAULT_PATH))
    except Exception:
        return BaselineConfig(DEFAULT_BASELINE, "built-in-default")
```

`_validate()` 必须校验规则 ID 全局唯一且含 pattern，重复 ID 直接 ValueError。

## 检查器骨架

```python
class RedlineChecker:
    def __init__(self, config: BaselineConfig) -> None:
        self._gate = RegexRuleGate(config.rules(BaselineLayer.L2_OPERATIONS))

    def check(self, *, command: str = "", operation: str = "") -> BaselineDecision | None:
        rule = self._gate.match_operation(operation) or self._gate.match_text(command)
        if rule is None:
            return None          # 未命中返回 None，交给后续闸门
        return BaselineDecision.block(
            reason=f"{rule.id}: {rule.message}",
            layer=BaselineLayer.L2_OPERATIONS,
            risk=rule.risk,
            evidence=(rule.name,),
        )
```

## engine.py 接线骨架

```python
def evaluate_operation(self, *, tool_name, action="", command="",
                       identity="default", quota_scope="tool_default",
                       consume_quota=True) -> BaselineDecision:
    operation = f"{tool_name}.{action}" if action else tool_name

    def _run() -> BaselineDecision:
        decision = self.compliance.check(command=command, operation=operation)
        if decision is not None:
            return decision
        decision = self.redlines.check(command=command, operation=operation)
        if decision is not None:
            return decision
        if consume_quota and not self.limiter.acquire(identity, quota_scope):
            return BaselineDecision.block(f"QUOTA_EXHAUSTED:{identity}:{quota_scope}", ...)
        return BaselineDecision.allow()

    return self._fail_closed(_run, None)   # 护栏异常按 fail_closed 配置兜底
```

执行器侧模式（可选注入，不挂载即零行为变化）：

```python
if self.security_engine is not None:
    decision = self._run_baseline_gate(tool, step, context)
    if decision is not None and not decision.allowed:
        self._emit_baseline_event(decision, tool, step, context)
        return ExecutionResult(success=False, message="操作被安全基线拦截",
                               error_category=ToolErrorCategory.PERMISSION.value,
                               metadata={"failure_class": "fatal", ...})
```

## 审计事件发射骨架

```python
def emit_event(self, event_type, *, layer="", decision="", reasons=(), ...):
    if self.audit_sink is None or event_type not in self.config.audit_required_events:
        return None                  # 白名单外静默丢弃
    self.audit_sink.record(build_event(event_type, layer=..., ...))
```

事件类型命名约定：`baseline.blocked` / `baseline.redline_hit` / `baseline.compliance_hit` / `quota.exhausted` / `approval.requested` / `multimodal.escalation`。新增类型必须同时进 YAML 与 DEFAULT_BASELINE 两处白名单。

## bootstrap.py 骨架（security_baseline 内部工厂）

```python
def build_security_baseline(
    *,
    audit_dir: str | Path = DEFAULT_AUDIT_DIR,
    audit_file_name: str = DEFAULT_AUDIT_FILE_NAME,
    config_path: str | Path | None = None,
    max_bytes: int = DEFAULT_MAX_BYTES,
    max_segments: int | None = None,
    with_robot_guard: bool = True,
    clock=None,
) -> SecurityBaselineBundle:
    """内部工厂：装配 engine + sink + robot_guard（可选）。

    职责边界：只动基线三件套，不碰 executor、ToolRegistry、PolicyEngine 或 RobotPlugin。
    """
    sink = RotatingJsonlAuditSink(
        audit_dir, audit_file_name,
        max_bytes=max_bytes, max_segments=max_segments, clock=clock,
    )
    engine = SecurityBaselineEngine(config_path=config_path, audit_sink=sink)
    robot_guard = RobotActionGuard(engine) if with_robot_guard else None
    sink._recover()   # 哈希链/清单校验，失败直接抛 ValueError
    return SecurityBaselineBundle(
        engine=engine, audit_sink=sink,
        robot_guard=robot_guard,
        audit_path=Path(audit_dir) / audit_file_name,
    )
```

`SecurityBaselineBundle` 是 frozen dataclass，含 `verify_audit_chain()` 委托方法。哈希链恢复校验**必须**在工厂内同步执行、异常直接抛出——不允许静默跳过，这是 fail-closed 的启动闸门。

## assembly.py 骨架（agent/ 根目录生产组合根）

```python
@dataclass(frozen=True)
class AgentAssembly:
    executor: AgentExecutor
    tool_registry: ToolRegistry
    policy_engine: PolicyEngine
    baseline: SecurityBaselineBundle | None   # security_enabled=False 时为 None
    robot_plugin: RobotPlugin

    def verify_audit_chain(self) -> dict | None:
        return self.baseline.verify_audit_chain() if self.baseline else None


def build_agent_assembly(
    *,
    audit_dir=DEFAULT_AUDIT_DIR,
    config_path=None,
    dag=False,
    execution_policy=None,
    security_enabled=True,        # 默认 True（生产 fail-closed），False 是显式逃生口
    with_robot_guard=True,
    tools=(),
    clock=None,
) -> AgentAssembly:
    """生产装配工厂。

    依赖方向单向：assembly → executor / policies / tools / security_baseline
    / robot plugin；被装配的任何模块都不反向 import assembly，避免环依赖。
    """
    tool_registry = ToolRegistry()
    for tool in tools:
        tool_registry.register(tool)   # 重名抛 ValueError，不静默处理

    policy_engine = PolicyEngine()

    if security_enabled:
        bundle = build_security_baseline(
            audit_dir=audit_dir, config_path=config_path,
            with_robot_guard=with_robot_guard, clock=clock,
        )
        security_engine = bundle.engine
        robot_plugin = RobotPlugin(guard=bundle.robot_guard)
    else:
        bundle = None
        security_engine = None
        robot_plugin = RobotPlugin()   # 无守卫，纯旧行为

    executor_cls = DagExecutor if dag else AgentExecutor
    executor = executor_cls(
        tool_registry, policy_engine,
        execution_policy=execution_policy,
        security_engine=security_engine,
    )

    return AgentAssembly(
        executor=executor, tool_registry=tool_registry,
        policy_engine=policy_engine, baseline=bundle,
        robot_plugin=robot_plugin,
    )
```

**两个工厂职责严格分离**：
- `build_security_baseline` 在 `security_baseline/` 内部，只负责基线三件套（engine / sink / robot_guard），不碰 executor 或 ToolRegistry；
- `build_agent_assembly` 在 `agent/` 根目录，负责生产级装配，调用前者拿 bundle，再串上执行器、注册中心、RobotPlugin。

不要合并成一个文件或一个函数——内部工厂是可复用的基线装配入口，组合根是面向应用层的最终装配。
