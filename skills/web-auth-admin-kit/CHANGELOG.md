# Changelog

本文件记录 `web-auth-admin-kit` 的演进。格式参考 Keep a Changelog，版本号遵循 SemVer。

分支策略：一个技能一条分支（`skill/web-auth-admin-kit`），叠加不覆盖。
成熟后（连续 3 个版本审计全绿、且在两个以上真实项目验证）回主干 `main`。

---

## [1.0.0] — 2026-12-16

首版。从 `unknowfish-azy/Familyspace_Tongmeng` 的账号体系提取能力模型，
按该仓库 README 列出的 14 条不足逐条重写实现。

### Added

**文档**
- `SKILL.md`：五步落地流程、核心机制（令牌/防爆破/验证码/找回/审计）、接口速查、14 条对照表、常见坑、移植步骤
- `references/gap-analysis.md`：14 条不足逐条展开（原问题 / 为什么危险 / 整改 / 验收 / 优先级）
- `references/api-contract.md`：全部接口的请求响应、错误码语义、前端刷新时序
- `references/schema.md`：8 张表字段说明、索引设计意图、PostgreSQL 差异
- `references/security-checklist.md`：9 组 40+ 项上线清单，含快速自检命令与上线后日志观测点

**数据库**（`templates/sql/`）
- `V1__init.sql`：`auth_user` / `auth_refresh_token` / `auth_verification_code` / `auth_token_blacklist`
- `V2__login_protection.sql`：`auth_login_attempt` / `auth_password_reset_token` + 清理事件
- `V3__audit.sql`：`auth_audit_log`（JSON 快照）+ 180 天归档事件
- `V4__appeal.sql`：`auth_appeal` 申诉闭环
- `V5__admin_query_indexes.sql`：5 个后台查询复合索引

**后端**（`templates/java/`，32 个文件）
- 领域：`UserAccount` / `AuthRole` / `RefreshToken` / `LoginAttempt` / `VerificationCode` / `PasswordResetToken` / `AuditLog` / `TokenBlacklist`
- 仓库：8 个 `JpaRepository`
- 安全：`TokenService`（双令牌签发与解析）/ `JwtAuthFilter` / `CurrentUser` / `SecurityConfig` / `TokenBlacklistService` / `AuthKitConfig`
- 认证：`AuthService`（注册/登录/刷新轮换/重放检测/登出/找回/改密/批量吊销）/ `VerificationCodeService` / `VerificationSender` / `RateLimitService`
- 管理：`AdminUserController`（分页/封禁/解封/禁言/指派/撤销，全部 `@PreAuthorize` + `@Audited`）
- 审计：`Audited` / `AuditAspect` / `AuditService`（AOP 覆盖不到的补位入口，含敏感字段脱敏）
- 引导：`AdminBootstrap`（环境变量注入 + 弱密码 fail-fast）
- 异常：`GlobalExceptionHandler`（统一错误体，不含堆栈）

**前端**（`templates/vue/`）
- `authStore.ts`：TS 版 Pinia store，`hasAnyRole` / `bootstrap` / `mustChangePassword`
- `http.ts`：401 单次飞行刷新、并发去重、统一错误归一化
- `router-guard.ts`：登录守卫、角色守卫、强制改密守卫、菜单过滤
- `LoginView.vue`：禁用重复提交、开放重定向防护、`aria-live` 错误播报

**工程**
- `templates/application.yml`：Flyway + JWT + CORS + 管理员初始账号（全部环境变量）
- `tests/AuthFlowTest.java`：8 条核心回归
- `.github/workflows/auth-ci.yml`：五道门禁（迁移校验 / 迁移执行 / 测试 / 审计 / 依赖）
- `scripts/audit_auth.py`：14 项静态审计，支持 `--json` / `--strict` / `--verbose`

### Fixed（相对原仓库）

| 原问题 | 修法 |
| --- | --- |
| JWT 无失效 | access 15min + refresh 轮换 + jti 落库黑名单 |
| 管理权限靠手写 if | `@PreAuthorize` 方法级 + `@EnableMethodSecurity` |
| 登录无防爆破 | 账号/IP/设备三层阈值 + 落库计数 + 锁定 |
| 无密码找回 | 一次性哈希 token + 统一响应 |
| 验证码限流单一 | 邮箱/IP/设备三维 + 冷却 + 失败作废 |
| 默认凭据偏弱 | 环境变量注入 + 强度校验 + 弱则拒绝启动 |
| 靠 JPA 自动建表 | Flyway V1–V5，生产 `ddl-auto: validate` |
| 无测试与 CI | 8 条集成测试 + 五道 CI 门禁 |
| 管理操作无审计 | `@Audited` AOP + 补位 `AuditService` + 脱敏 |
| 前端纯 JS | TS 版 store + 拦截器 + 守卫 + 登录页 |
| 单点部署 | 令牌/黑名单/限流全部落库，可水平扩展 |
| 硬编码 50/100 条 | 全部 `Pageable` + size 上限 100 |

### 自查基线

对模板自身运行 `audit_auth.py`：**通过 12 · 待补 0 · 缺失 0 · 不适用 2**。

---

## 待办（下一个版本候选）

- [ ] 短信验证码通道（实现 `VerificationSender` 的第二实现）
- [ ] 登录设备管理（列出/踢出指定会话）
- [ ] 管理员操作二次确认（敏感操作要求重输密码）
- [ ] 审计导出（CSV / 按时间区间）
- [ ] 多因素认证（TOTP）
- [ ] 账号合并（同邮箱多来源）
- [ ] PostgreSQL 迁移脚本独立成套（当前只在 `schema.md` 说明差异）