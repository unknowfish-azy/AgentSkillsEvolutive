---
name: web-auth-admin-kit
description: Web 项目的账号体系与管理员后台参考实现。覆盖邮箱注册/验证码、登录与刷新令牌、密码找回、三级角色与 @PreAuthorize 鉴权、防爆破与限流、封禁禁言申诉、管理操作审计、Flyway 数据库迁移与分页查询。当用户要用 AI 搭建 Web 项目并需要「用户注册、用户登录、管理员管理账号」这类能力，或要审查/整改已有账号体系的安全与工程缺陷时使用。不用于纯静态站点、无账号体系的内容站，也不替代业务权限设计。
---

# Web Auth Admin Kit

> 版本 v1.0.0 ｜ 分支 `skill/web-auth-admin-kit` ｜ 来源：`unknowfish-azy/Familyspace_Tongmeng`

给 AI 建 Web 项目时直接套用的**账号体系 + 管理员后台**参考实现。默认栈：Spring Boot 3.x/4 + Spring Security 6 + Spring Data JPA + Flyway + MySQL/PostgreSQL + Vue 3。

它不是脚手架生成器，而是一套**带验收标准的写法**：每条能力都配了「怎么做 + 怎么验」，并且把常见账号体系的 14 个坑一次性补齐（见 `references/gap-analysis.md`）。

---

## 什么时候用

- 要新建一个带注册/登录/后台管理的 Web 项目（SaaS、后台系统、社区、课程设计）。
- 已有项目要补注册登录，或要把「手写 if 判角色」改成正规 RBAC。
- 要审查账号体系的安全缺陷：令牌不失效、无防爆破、无审计、无迁移版本。
- 要给管理员后台加封禁/禁言/申诉/审计/分页。

## 什么时候不要用

- 纯静态站点、文档站、无账号的内容站。
- 只需要第三方登录（GitHub/Google）而不需要自有账号体系 —— 直接用现成 IdP。
- 金融级强合规场景（需要 KYC、硬件密钥、独立审计服务）—— 本 kit 是基线，不是合规格。

---

## 目录

```text
skills/web-auth-admin-kit/
├── SKILL.md                      # 本文件
├── README.md                     # 定位、能力边界、进化记录
├── CHANGELOG.md
├── references/
│   ├── gap-analysis.md           # ★ 14 条不足 → 整改方案 → 验收标准
│   ├── api-contract.md           # 接口契约（请求/响应/错误码）
│   ├── schema.md                 # 表结构与字段说明
│   └── security-checklist.md     # 上线前安全清单
├── templates/
│   ├── sql/                      # Flyway 迁移（V1–V5）
│   ├── java/                     # 实体、安全配置、服务、控制器、切面
│   ├── vue/                      # 前端 store、路由守卫、HTTP 拦截器、登录页
│   └── application.yml           # 数据库 / JWT / CORS / 管理员初始账号
├── scripts/
│   └── audit_auth.py             # ★ 静态审计：扫代码判断 14 条是否已修
├── tests/
│   └── AuthFlowTest.java         # 认证流程集成测试（8 条回归）
└── .github/workflows/
    └── auth-ci.yml               # 五道门禁：迁移校验 / 迁移执行 / 测试 / 审计 / 依赖
```

---

## 五步落地

### 1. 先定角色模型

不要一上来就写代码。先回答：

| 问题 | 影响 |
| --- | --- |
| 有几个角色？ | 建议 `USER` / `ADMIN` / `SUPER_ADMIN` 三档起步，别一上来做细粒度权限表 |
| 管理员能不能被普通用户申请？ | 能 → 需要申诉/审批流；不能 → 只有超管分派 |
| 封禁要不要申诉？ | 要 → 加 `appeal` 表与处理流 |
| 账号用什么唯一标识？ | 邮箱 + 对外 `public_id`（6 位数字，给用户看），内部用自增主键 |

### 2. 建库（Flyway，不要 `ddl-auto: update`）

```bash
cp -r templates/sql/* src/main/resources/db/migration/
```

迁移脚本按 `V1__init.sql` → `V5__audit_and_pagination.sql` 顺序执行。生产环境把 `spring.jpa.hibernate.ddl-auto` 设为 `validate`。

### 3. 接安全层

```bash
cp templates/java/SecurityConfig.java      src/main/java/com/example/config/
cp templates/java/AuthKitConfig.java       src/main/java/com/example/config/
cp templates/java/TokenService.java        src/main/java/com/example/security/
cp templates/java/JwtAuthFilter.java       src/main/java/com/example/security/
cp templates/java/CurrentUser.java         src/main/java/com/example/security/
cp templates/java/TokenBlacklistService.java        src/main/java/com/example/security/
cp templates/java/TokenBlacklist.java               src/main/java/com/example/security/domain/
cp templates/java/TokenBlacklistRepository.java     src/main/java/com/example/security/repo/
```

关键点：

- `@EnableMethodSecurity` 打开方法级授权。
- 所有管理接口用 `@PreAuthorize("hasRole('ADMIN')")`，**不要**在 service 里手写 `if (role == ...)`。
- 放行路径只留 `/api/auth/**`、`/actuator/health`、静态资源。
- 安全链里的角色匹配必须 `hasAnyRole("ADMIN", "SUPER_ADMIN")`，写成 `hasRole("ADMIN")` 会把超管挡在外面。
- 黑名单落库（`TokenBlacklistService` + `TokenBlacklistRepository`），**不要**用 `ConcurrentHashMap`，多实例会失效。
- `AuthKitConfig` 提供 `@EnableScheduling`（黑名单与验证码清理依赖它）与 CORS 白名单。

### 4. 接业务层

```bash
cp templates/java/AuthService.java        src/main/java/com/example/auth/
cp templates/java/RateLimitService.java   src/main/java/com/example/auth/
cp templates/java/AuditService.java       src/main/java/com/example/audit/
cp templates/java/AuditAspect.java        src/main/java/com/example/audit/
cp templates/java/Audited.java            src/main/java/com/example/audit/
cp templates/java/AuditLog.java           src/main/java/com/example/audit/
cp templates/java/AuditLogRepository.java src/main/java/com/example/audit/
```

`AuthService` 里实现了四件原项目缺的事：刷新令牌轮换、令牌吊销、登录失败锁定、改密后全端下线。

`@Audited` 走 AOP，覆盖不到非 public 方法、同类内部调用、定时任务 —— 这些地方直接调 `AuditService.audit()`。

### 5. 跑审计

```bash
python scripts/audit_auth.py --root /path/to/your/backend
```

输出 14 项通过/缺失清单，退出码 0 表示全部通过。

---

## 核心机制

### 令牌：短 access + 长 refresh + 轮换

```text
access_token   15 分钟，无状态，带 jti
refresh_token  30 天，落库，一次性轮换
```

- 每次刷新：校验旧 refresh → 标记 `revoked` → 签发新 refresh。旧 refresh 再用即判定为盗用，**吊销该用户全部令牌**。
- 登出：吊销当前 refresh + 把 access 的 jti 拉黑（TTL = 剩余有效期）。
- 改密/解封/封禁：吊销该用户全部 refresh。

### 防爆破：三层

| 层 | 阈值 | 处置 |
| --- | --- | --- |
| 账号维度 | 5 次失败 / 15 分钟 | 锁定 15 分钟，第 6 次直接拒绝 |
| IP 维度 | 30 次失败 / 10 分钟 | 该 IP 全部登录请求延迟 + 拒绝 |
| 设备维度 | 10 次失败 / 10 分钟 | 要求验证码 |

计数用 `login_attempt` 表（可换 Redis），成功登录后清零。

### 验证码：三维限流

- 同邮箱 60 秒 1 次。
- 同 IP 10 分钟 20 次。
- 同设备指纹 10 分钟 10 次。
- 验证码 6 位数字、10 分钟有效、一次性消费（`used_at`）。
- 失败 5 次作废，不无限试。

### 密码找回

```text
POST /api/auth/password/forgot  {email}
  → 生成 32 字节随机 token，存哈希，30 分钟有效
  → 发邮件带链接 /reset-password?token=xxx
POST /api/auth/password/reset   {token, newPassword}
  → 校验哈希与有效期 → 改密 → 吊销全部 refresh → 作废 token
```

**不要**在响应里区分「邮箱存在/不存在」，统一返回「如果该邮箱已注册，重置邮件已发送」。

### 审计

用 AOP 拦截 `@Audited` 注解的方法，落 `audit_log`：

```text
actor_id / actor_role / action / target_type / target_id / before / after / ip / ua / result / created_at
```

封禁、解封、指派管理员、撤销管理员、批量清理、改密、重置密码**必须**打注解。

---

## 接口契约速查

| 方法 | 路径 | 权限 | 说明 |
| --- | --- | --- | --- |
| POST | `/api/auth/verification-code` | 公开 | 发验证码（三维限流） |
| POST | `/api/auth/register` | 公开 | 注册，返回 access + refresh |
| POST | `/api/auth/login` | 公开 | 登录，带失败锁定 |
| POST | `/api/auth/refresh` | 公开 | 刷新，轮换 refresh |
| POST | `/api/auth/logout` | 登录 | 吊销 refresh + 拉黑 access |
| POST | `/api/auth/password/forgot` | 公开 | 申请重置（不暴露邮箱是否存在） |
| POST | `/api/auth/password/reset` | 公开 | 用 token 重置 |
| POST | `/api/auth/password/change` | 登录 | 旧密码改新密码 |
| GET | `/api/admin/users` | ADMIN | 分页 + 筛选 |
| POST | `/api/admin/users/{publicId}/ban` | ADMIN | 封禁（写审计） |
| POST | `/api/admin/users/{publicId}/unban` | ADMIN | 解封（写审计） |
| POST | `/api/admin/users/{publicId}/mute` | ADMIN | 禁言 |
| POST | `/api/admin/admins` | SUPER_ADMIN | 指派管理员 |
| DELETE | `/api/admin/admins/{publicId}` | SUPER_ADMIN | 撤销管理员 |
| GET | `/api/admin/audit-logs` | SUPER_ADMIN | 审计查询 |

完整字段见 `references/api-contract.md`。

---

## 14 条不足 → 整改对照

| # | 原项目不足 | 本 kit 的做法 | 验证 |
| --- | --- | --- | --- |
| 1 | JWT 无失效机制 | access 15 分钟 + refresh 轮换 + jti 黑名单 | `audit_auth.py` 检查 `refresh` / `jti` |
| 2 | 管理权限靠 service 手写 | `@PreAuthorize` + 方法级授权 | 检查 `@PreAuthorize` 覆盖所有 admin 接口 |
| 3 | 登录无防爆破 | 账号/IP/设备三层阈值 + 锁定 | 检查 `login_attempt` 表与锁定逻辑 |
| 4 | 无密码找回 | 一次性重置 token + 邮件链接 | 检查 `password_reset_token` 表 |
| 5 | 验证码限流单一 | 邮箱/IP/设备三维 + 失败作废 | 检查 `RateLimitService` |
| 6 | 默认凭据偏弱 | 启动时校验密码强度，弱则拒绝启动 | 检查 `AdminBootstrap` |
| 7 | 靠 JPA 自动建表 | Flyway 版本化迁移 | 检查 `db/migration` |
| 8 | 无测试与 CI | JUnit 集成测试 + GitHub Actions | 检查 `tests/` 与 workflow |
| 9 | 管理操作无审计 | `@Audited` + AOP 落表 | 检查 `audit_log` 与切面 |
| 10 | AI/Bot 规则实现 | 不在本 kit 范围 | — |
| 11 | 前端纯 JS | 提供 TS 版 store 模板 | 检查 `authStore.ts` |
| 12 | 单点部署 | 会话/令牌落库，可水平扩展 | 检查无本地内存态 |
| 13 | 狼人杀文字版 | 不在本 kit 范围 | — |
| 14 | 硬编码 50/100 条 | 全部 `Pageable` 分页 | 检查 `Page<` 返回 |

逐条展开见 `references/gap-analysis.md`。

---

## 落地检查

```bash
# 1. 静态审计
python scripts/audit_auth.py --root ./backend

# 2. 迁移能跑
mvn flyway:migrate

# 3. 集成测试
mvn test

# 4. 手工验四条
#    - 改密后旧 refresh 失效
#    - 连续 5 次错密码被锁
#    - 普通用户访问 /api/admin/users 返回 403
#    - 封禁操作在 audit_log 有记录
```

---

## 常见坑

| 现象 | 原因 | 处理 |
| --- | --- | --- |
| 刷新令牌一直成功 | 没做轮换，或轮换后没吊销旧的 | 旧 token 必须置 `revoked_at` |
| 403 但角色是对的 | 角色存的是 `ADMIN`，`hasRole('ADMIN')` 需要 `ROLE_ADMIN` | 存 `ROLE_ADMIN`，或改用 `hasAuthority('ADMIN')` |
| 锁定不生效 | 计数写在内存 Map，多实例失效 | 落库或走 Redis |
| 改密后旧令牌还能用 | 只改了密码，没吊销 refresh | 改密事务里调 `revokeAllForUser` |
| Flyway 报 checksum 不一致 | 改已执行的迁移文件 | 新建 `V6__xxx.sql`，不要改历史 |
| 审计日志缺失 | 方法没加 `@Audited`，或切面没被代理 | 确认调用方是外部类，不是同类内部调用 |
| 分页查询慢 | 缺索引 | `email`、`public_id`、`created_at` 建索引 |

---

## 移植到新项目

1. 改 `package` 名与 `@Table` 前缀。
2. `templates/sql` 里的表名按你的规范调整（建议保留 `auth_` 前缀）。
3. 邮件服务换成你的 SMTP/短信服务商，接口保持 `VerificationSender`。
4. 管理员初始账号走环境变量，首次登录强制改密。
5. 跑 `audit_auth.py`，14 项全绿再上线。