# GAP ANALYSIS — 账号体系 14 条不足的整改方案

来源：`unknowfish-azy/Familyspace_Tongmeng` 的「项目评估：优点、不足与改进」。
这份文档把每条不足拆成「为什么危险 → 怎么改 → 怎么验」，可直接作为 code review 清单。

---

## 1. JWT 缺少失效机制

**原问题**：只有 access token，默认 7 天有效，无刷新令牌、无黑名单。登出或改密后旧令牌仍可用到过期。

**为什么危险**：令牌泄露后无法止损。用户改密、被封禁、设备丢失，攻击者手里的 token 照样能用 7 天。

**整改**：

- access token 缩到 **15 分钟**，带 `jti`（唯一 ID）与 `type=access`。
- refresh token **30 天**，落库 `auth_refresh_token`，每次使用**轮换**：旧记录置 `revoked_at`，签发新记录。
- 刷新时若发现用的是已吊销的 refresh，判定为**令牌盗用**：吊销该用户全部 refresh 并告警。
- 登出：吊销当前 refresh + 把 access 的 jti 写入黑名单，TTL = access 剩余有效期。
- 改密 / 封禁 / 解封 / 撤销管理员：`revokeAllForUser(userId)`。

**验收**：

```text
登录 → 改密 → 用旧 refresh 换新 access → 必须 401
登录 → 登出 → 用旧 access 访问受保护接口 → 必须 401
同一 refresh 连续刷新两次 → 第二次必须 401 且该用户全部 refresh 被吊销
```

---

## 2. 管理权限依赖服务层手写校验

**原问题**：`AdminService.requireAdmin()` 里 `if (!"ADMIN".equals(role)) throw ...`。新增接口忘记调用就裸奔。

**为什么危险**：鉴权散落在业务代码里，靠人记忆。接口一多必然漏，且漏了没有编译期提示。

**整改**：

- 开启 `@EnableMethodSecurity`。
- 控制器方法上标 `@PreAuthorize("hasRole('ADMIN')")` / `@PreAuthorize("hasRole('SUPER_ADMIN')")`。
- 角色存 `ROLE_ADMIN`（Spring 约定前缀），或统一用 `hasAuthority("ADMIN")`。
- service 层不再重复校验，只保留**业务级**保护（如「不能封禁超管」）。
- 加一条测试：普通用户打每个 admin 接口都必须 403。

**验收**：

```java
@PreAuthorize("hasRole('ADMIN')")
@GetMapping("/users")
public Page<UserView> list(@PageableDefault(size = 20) Pageable page) { ... }
```

```text
普通用户 GET /api/admin/users → 403
ADMIN  GET /api/admin/admins → 403（需要 SUPER_ADMIN）
SUPER_ADMIN GET /api/admin/audit-logs → 200
```

---

## 3. 登录无防爆破

**原问题**：无失败次数限制、无锁定、无验证码，仅靠 BCrypt 慢哈希。

**为什么危险**：6 位数字密码 + 无锁定 = 可暴力枚举。BCrypt 只能拖慢，不能阻止。

**整改**：三层阈值，落 `auth_login_attempt` 表（或 Redis）。

| 维度 | 阈值 | 处置 |
| --- | --- | --- |
| 账号 | 5 次 / 15 分钟 | 锁定 15 分钟，返回「账号已临时锁定」 |
| IP | 30 次 / 10 分钟 | 该 IP 登录请求全部拒绝 |
| 设备指纹 | 10 次 / 10 分钟 | 要求验证码 |

- 成功登录后清零该账号计数。
- 锁定期间即使密码正确也拒绝。
- 返回信息不区分「账号不存在」与「密码错误」，统一「账号或密码错误」。

**验收**：

```text
同一账号连续 5 次错密码 → 第 6 次返回 429 且提示锁定
锁定期间用正确密码登录 → 仍被拒绝
15 分钟后 → 可正常登录
日志中不出现「该邮箱未注册」这类可枚举信息
```

---

## 4. 无密码找回流程

**原问题**：忘记密码只能找管理员后台重置。

**为什么危险**：管理员成为单点，且重置密码没有用户侧确认，容易被社工。

**整改**：

- `POST /api/auth/password/forgot`：生成 32 字节随机 token，**只存 SHA-256 哈希**，30 分钟有效，一次性。
- 邮件里放 `/reset-password?token=xxx`，不在邮件里放明文密码。
- `POST /api/auth/password/reset`：校验哈希 + 有效期 → 改密 → 吊销全部 refresh → 作废 token。
- 响应统一「如果该邮箱已注册，重置邮件已发送」，不暴露邮箱是否存在。
- 同一邮箱 10 分钟内只允许申请 1 次。

**验收**：

```text
对已注册与未注册邮箱调用 forgot → 响应完全一致
用同一 token 重置两次 → 第二次 400
token 过期后使用 → 400
重置成功后旧 refresh 全部失效
```

---

## 5. 验证码限流维度单一

**原问题**：只按邮箱 1 分钟 1 次。攻击者可换邮箱轰炸，或对同一邮箱换 IP 绕过。

**整改**：三维限流，全部落表计数。

| 维度 | 阈值 |
| --- | --- |
| 邮箱 | 60 秒 1 次 |
| IP | 10 分钟 20 次 |
| 设备指纹 | 10 分钟 10 次 |

- 验证码 6 位、10 分钟有效、一次性消费。
- 校验失败 5 次作废，不无限试。
- 记录 `request_ip`、`device_hint` 便于风控排查。

**验收**：

```text
同邮箱 60 秒内第二次请求 → 429
同 IP 10 分钟内第 21 次请求（不同邮箱）→ 429
同一验证码错 5 次 → 作废，需重新获取
```

---

## 6. 默认凭据偏弱

**原问题**：配置里保留 `Admin123456` 等默认值，生产环境容易照抄上线。

**整改**：

- 初始管理员账号**只从环境变量读**：`ADMIN_EMAIL` / `ADMIN_PASSWORD`。
- 启动时校验：密码长度 ≥ 12、不能是常见弱口令、不能与邮箱同名。
- 不满足则**拒绝启动**并打印明确错误，而不是「带默认值继续跑」。
- 首次登录强制跳改密页（`must_change_password=true`）。
- 数据库里不存明文，只存 BCrypt 哈希。

**验收**：

```text
未设置 ADMIN_PASSWORD 启动 → 启动失败，日志说明缺什么
设置 ADMIN_PASSWORD=123456 启动 → 启动失败，提示弱口令
首次登录后 must_change_password=true 的接口被拦截
```

---

## 7. 数据库结构靠 JPA 自动更新

**原问题**：`ddl-auto: update`，无迁移版本管理。改字段类型、加索引、删列都靠 Hibernate 猜。

**为什么危险**：生产环境 `update` 不会删列、不会改类型、不会加唯一约束；多实例同时启动可能互相打架；回滚无路径。

**整改**：

- 引入 Flyway，迁移脚本放 `src/main/resources/db/migration`。
- 生产 `ddl-auto: validate`（只校验不修改）。
- 每次 schema 变更新建 `V{n}__描述.sql`，**不改已执行的文件**。
- 迁移脚本进 code review，和代码同一次提交。

**验收**：

```text
空库执行 mvn flyway:migrate → 表结构完整
修改 V1 文件 → 启动报 checksum 不一致（符合预期）
新需求 → 新增 V6__xxx.sql，不改历史
```

---

## 8. 缺少测试与 CI

**原问题**：后端无单元/集成测试，前端无组件测试，无自动化流水线。

**整改**：

- 认证流程集成测试（`tests/AuthFlowTest.java`）：注册 → 登录 → 刷新 → 登出 → 旧令牌失效。
- 权限矩阵测试：三个角色 × 每个 admin 接口，断言 200/403。
- 限流测试：并发打验证码接口，断言第 N 次被拒。
- GitHub Actions：`mvn test` + `npm run test` + `npm run build`。
- 测试用 Testcontainers 起真实 MySQL，不用 H2 代替（H2 的 SQL 方言会掩盖问题）。

**验收**：

```text
PR 触发 CI，测试全绿才能合并
权限矩阵测试覆盖所有 admin 接口
限流测试在并发下稳定复现
```

---

## 9. 管理操作无审计日志

**原问题**：封禁、指派、清理等操作不落审计表，出问题无法追责。

**整改**：

- `@Audited(action = "USER_BAN", targetType = "USER")` 注解 + AOP 切面。
- 落 `audit_log`：`actor_id`、`actor_role`、`action`、`target_type`、`target_id`、`before`、`after`、`ip`、`ua`、`result`、`created_at`。
- 必须打注解的操作：封禁、解封、禁言、指派管理员、撤销管理员、批量清理、改密、重置密码、修改角色。
- 审计表**只增不改**，不给普通管理员删除权限。
- 审计查询仅 `SUPER_ADMIN`。

**验收**：

```text
封禁一个用户 → audit_log 有一条 USER_BAN，含 before/after
撤销管理员 → 有 USER_ROLE_REVOKE
审计表无 UPDATE/DELETE 权限
普通 ADMIN 查 audit-logs → 403
```

---

## 10. AI 与 Bot 为规则实现

**不在本 kit 范围**。本 kit 只管账号与后台。AI 能力单独做技能，避免把「账号安全」和「模型效果」混在一起验收。

---

## 11. 前端为纯 JavaScript

**原问题**：无 TypeScript 类型约束，大型迭代维护成本高。

**整改**：

- 提供 `templates/vue/authStore.ts`，`AuthUser`、`TokenPair`、`LoginPayload` 全部有类型。
- `http.ts` 拦截器统一处理 401 刷新与 403 跳转。
- 路由守卫用 `meta.roles` 声明式鉴权。
- 存量 JS 项目可先加 `// @ts-check` 与 JSDoc，再逐步迁移。

**验收**：

```text
tsc --noEmit 无错误
401 自动刷新，刷新失败跳登录
无权限路由跳 403 页而不是白屏
```

---

## 12. 单点部署

**原问题**：房间/WebSocket 状态在单机内存，令牌无状态但无法吊销。

**整改**：

- 令牌与刷新记录落库（或 Redis），不依赖本地内存。
- 登录锁定计数落库，多实例共享。
- 验证码计数落库。
- WebSocket 多实例用 STOMP broker relay（RabbitMQ/Redis）。
- 会话无状态，任意实例可处理任意请求。

**验收**：

```text
起两个实例，A 登录后 B 能刷新令牌
A 封禁用户后 B 立即生效
```

---

## 13. 狼人杀为文字流程版

**不在本 kit 范围**。

---

## 14. 部分硬编码上限

**原问题**：用户列表、房间统计固定取前 50/100 条。

**整改**：

- 所有列表返回 `Page<T>`，参数 `page` / `size` / `sort`。
- `size` 上限 100，默认 20。
- 统计接口用聚合查询，不拉全量再内存计数。
- 导出走异步任务，不阻塞请求。

**验收**：

```text
GET /api/admin/users?page=0&size=20 → 返回 Page 结构
size=1000 → 被限制为 100
10 万用户下列表响应 < 500ms（有索引）
```

---

## 优先级

| 优先级 | 条目 | 理由 |
| --- | --- | --- |
| P0 | 1 令牌失效、2 方法级鉴权、3 防爆破、4 密码找回 | 直接影响账号安全，可导致账号被盗或批量撞库 |
| P0 | 6 默认凭据 | 上线即被扫 |
| P1 | 7 Flyway、9 审计、14 分页 | 工程可维护性与追责能力 |
| P2 | 5 三维限流、8 测试 CI、11 TS、12 分布式 | 规模化后必需 |
| — | 10 AI、13 狼人杀 | 不属账号体系 |