# 表结构与字段说明

> 迁移脚本在 `templates/sql/`，按 `V1 → V5` 顺序执行。
> 方言：**MySQL 8.0+**。PostgreSQL 差异在最后一节。

---

## 总览

| 表 | 用途 | 写入方 | 生命周期 |
| --- | --- | --- | --- |
| `auth_user` | 账号主表 | 注册、管理员 | 长期 |
| `auth_refresh_token` | 刷新令牌（一次性轮换） | 登录、刷新 | 30 天，过期清理 |
| `auth_verification_code` | 邮箱验证码 | 注册、改密 | 10 分钟，过期清理 |
| `auth_token_blacklist` | 登出后的 access jti | 登出 | 与 token 同期，过期清理 |
| `auth_login_attempt` | 登录流水（三层限流） | 每次登录尝试 | 30 天 |
| `auth_password_reset_token` | 密码找回 token | 申请、重置 | 30 分钟 |
| `auth_audit_log` | 管理操作审计 | AOP 切面 | 180 天，超期归档 |
| `auth_appeal` | 封禁申诉 | 用户、管理员 | 长期 |

---

## auth_user

账号主表。对外只暴露 `public_id`，内部自增主键不进任何 JSON。

| 字段 | 类型 | 约束 | 说明 |
| --- | --- | --- | --- |
| `id` | BIGINT | PK, AUTO_INCREMENT | 内部主键，**永不外泄** |
| `public_id` | VARCHAR(6) | UNIQUE | 对外编号，6 位数字，给用户看 |
| `email` | VARCHAR(190) | UNIQUE, NOT NULL | 登录标识，存小写 |
| `password_hash` | VARCHAR(100) | NOT NULL | BCrypt，**只写不读** |
| `role` | VARCHAR(24) | NOT NULL, DEFAULT `ROLE_USER` | `ROLE_USER` / `ROLE_ADMIN` / `ROLE_SUPER_ADMIN` |
| `status` | TINYINT | NOT NULL, DEFAULT 1 | 1 正常，0 封禁 |
| `email_verified` | TINYINT(1) | NOT NULL, DEFAULT 0 | 邮箱是否已验证 |
| `must_change_password` | TINYINT(1) | NOT NULL, DEFAULT 0 | 首次登录 / 管理员重置后强制改密 |
| `ban_reason` | VARCHAR(500) | NULL | 封禁原因，展示给用户 |
| `banned_at` | DATETIME(3) | NULL | 封禁时间 |
| `muted_until` | DATETIME(3) | NULL | 禁言到期时间，过期即自动解除 |
| `failed_attempts` | INT | NOT NULL, DEFAULT 0 | 连续失败次数，成功登录清零 |
| `locked_until` | DATETIME(3) | NULL | 锁定到期时间 |
| `last_login_at` | DATETIME(3) | NULL | 最近成功登录 |
| `password_changed_at` | DATETIME(3) | NULL | 最近改密时间，用于「改密后旧 token 失效」判定 |
| `created_at` / `updated_at` | DATETIME(3) | NOT NULL | 由 `@PrePersist` / `@PreUpdate` 维护 |

**索引设计意图**

| 索引 | 服务场景 |
| --- | --- |
| `uk_auth_user_email` | 登录查询、注册查重 |
| `uk_auth_user_public_id` | 管理接口按对外编号定位 |
| `idx_auth_user_role` | 按角色筛选 |
| `idx_auth_user_status` | 按状态筛选 |
| `idx_auth_user_created` | 列表倒序分页 |
| `idx_auth_user_admin_list` (V5) | `(status, role, created_at DESC)` 覆盖后台组合筛选 |
| `idx_auth_user_muted` (V5) | 扫描到期禁言 |

> `email` 长度 190 而非 255：utf8mb4 下唯一索引 255×4=1020 字节，超过 InnoDB 旧版 767 限制。

---

## auth_refresh_token

一次一条，**一次性轮换**。

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `id` | BIGINT PK | 内部主键 |
| `user_id` | BIGINT FK | 所属账号 |
| `token_hash` | CHAR(64) UNIQUE | refresh token 的 SHA-256，**明文不落库** |
| `family_id` | CHAR(36) | 同一轮换链的家族 ID；重放检测时整族吊销 |
| `expires_at` | DATETIME(3) | 30 天 |
| `revoked_at` | DATETIME(3) NULL | 吊销时间；非空即失效 |
| `revoked_reason` | VARCHAR(64) | `ROTATED` / `LOGOUT` / `PASSWORD_CHANGED` / `ACCOUNT_BLOCKED` / `ROLE_REVOKED` / `REPLAY_DETECTED` |
| `replaced_by` | BIGINT NULL | 轮换后指向新记录的 id |
| `ip` / `user_agent` | | 签发时的客户端信息，便于异常排查 |
| `created_at` | DATETIME(3) | 签发时间 |

**轮换流程**

```text
收到 refresh R1
  → 按 token_hash 查库
  → 命中且 revoked_at IS NULL 且未过期
      → 置 revoked_at = now, revoked_reason = 'ROTATED', replaced_by = newId
      → 签发 R2（同 family_id）
  → 命中但 revoked_at 非空  ← 重放！
      → revokeFamily(family_id, 'REPLAY_DETECTED')
      → 抛 TokenReplayException，前端清态
  → 未命中
      → 401（可能是伪造或已被清理）
```

`replaced_by` 是为了事后能画出轮换链，定位「哪个 token 被谁用了」。

---

## auth_verification_code

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `id` | BIGINT PK | |
| `email` | VARCHAR(190) | 目标邮箱 |
| `purpose` | VARCHAR(24) | `REGISTER` / `RESET` / `BIND`，**不同用途的码不通用** |
| `code_hash` | CHAR(64) | 6 位验证码的 SHA-256，明文不落库 |
| `expires_at` | DATETIME(3) | 10 分钟 |
| `used_at` | DATETIME(3) NULL | 一次性消费标记 |
| `attempt_count` | INT | 校验失败次数，≥5 作废 |
| `request_ip` / `device_hint` | | 发码来源 |
| `created_at` | DATETIME(3) | |

查询走 `idx_code_lookup (email, purpose, used_at, id)`：取该邮箱该用途最新一条未使用的码。

---

## auth_token_blacklist

登出后 access token 的 `jti` 拉黑。

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `jti` | CHAR(36) PK | JWT 里的 `jti` claim |
| `user_id` | BIGINT | 便于按用户批量清理 |
| `expires_at` | DATETIME(3) | 与 access 过期时间一致，到期即无意义 |
| `reason` | VARCHAR(64) | `LOGOUT` / `PASSWORD_CHANGED` / `ACCOUNT_BLOCKED` |
| `created_at` | DATETIME(3) | |

access token 只有 15 分钟，所以这张表通常很小 —— 这是「短 access + 长 refresh」的收益之一。

---

## auth_login_attempt

三层限流的计数来源。**不做内存 Map**，多实例会失效。

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `identifier` | VARCHAR(190) | 邮箱 / IP / 设备指纹 |
| `identifier_type` | VARCHAR(16) | `EMAIL` / `IP` / `DEVICE` |
| `success` | TINYINT(1) | 成功与否；成功登录后该邮箱计数清零（或按时间窗自然滑出） |
| `created_at` | DATETIME(3) | 时间窗依据 |
| `ip` / `user_agent` | | 辅助排查 |

| 维度 | 阈值 | 处置 |
| --- | --- | --- |
| EMAIL | 5 次失败 / 15 分钟 | `locked_until = now + 15min`，第 6 次直接 423 |
| IP | 30 次失败 / 10 分钟 | 该 IP 全部登录请求 429 |
| DEVICE | 10 次失败 / 10 分钟 | 要求验证码 |

索引 `idx_attempt_lookup (identifier_type, identifier, created_at)` 让「最近 15 分钟该邮箱失败几次」走覆盖扫描。

`ev_cleanup_login_attempt` 每天删 30 天前的流水。

---

## auth_password_reset_token

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `id` | BIGINT PK | |
| `user_id` | BIGINT FK | |
| `token_hash` | CHAR(64) UNIQUE | 32 字节随机数的 SHA-256 |
| `expires_at` | DATETIME(3) | 30 分钟 |
| `used_at` | DATETIME(3) NULL | 一次性 |
| `request_ip` | VARCHAR(64) | 谁申请的 |
| `created_at` | DATETIME(3) | |

申请时**不作废旧 token** 也可以，但更好的做法是作废该用户所有未使用的 reset token，只留最新一条。

---

## auth_audit_log

只增不改。封禁、解封、指派管理员、撤销管理员、批量清理、改密、重置密码**必须**留痕。

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `id` | BIGINT PK | |
| `actor_id` | BIGINT NULL | 操作者；系统任务为 NULL |
| `actor_role` | VARCHAR(24) NULL | 操作时的角色快照 |
| `action` | VARCHAR(48) | `USER_BAN` / `USER_UNBAN` / `USER_MUTE` / `ADMIN_ASSIGN` / `ADMIN_REVOKE` / `PASSWORD_RESET` / `APPEAL_HANDLE` |
| `target_type` | VARCHAR(32) NULL | `USER` / `ROLE` / `APPEAL` |
| `target_id` | VARCHAR(64) NULL | 用 `public_id`，不写内部主键 |
| `before_json` / `after_json` | JSON NULL | 变更前后快照；**必须剔除 passwordHash/token/secret** |
| `ip` / `user_agent` | | 操作来源 |
| `result` | VARCHAR(16) | `SUCCESS` / `FAILED` |
| `detail` | VARCHAR(500) NULL | 失败原因或补充说明 |
| `created_at` | DATETIME(3) | |

索引：`idx_audit_actor (actor_id, created_at)`、`idx_audit_action (action, created_at)`、`idx_audit_target (target_type, target_id)`、`idx_audit_query (actor_id, action, created_at DESC)`。

> **不要把实体对象直接序列化进 before/after** —— `UserAccount` 带着 `passwordHash`，一序列化就泄进审计表了。`AuditService.sanitize()` 就是干这个的。

---

## auth_appeal

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `id` | BIGINT PK | |
| `user_id` | BIGINT FK | 申诉人 |
| `reason` | VARCHAR(1000) | 申诉理由 |
| `status` | VARCHAR(16) | `PENDING` / `APPROVED` / `REJECTED` |
| `handled_by` | BIGINT NULL | 处理人 |
| `handle_note` | VARCHAR(1000) NULL | 处理说明 |
| `created_at` / `handled_at` | DATETIME(3) | |

索引：`idx_appeal_user (user_id, created_at)`、`idx_appeal_status (status, created_at)` —— 后者服务「待处理申诉」列表。

---

## PostgreSQL 差异

| 项 | MySQL | PostgreSQL |
| --- | --- | --- |
| 自增 | `BIGINT AUTO_INCREMENT` | `BIGINT GENERATED ALWAYS AS IDENTITY` |
| 布尔 | `TINYINT(1)` | `BOOLEAN` |
| JSON | `JSON` | `JSONB`（推荐） |
| 索引 | 建表内 `KEY idx_x (...)` | 单独 `CREATE INDEX idx_x ON ...` |
| 倒序索引 | `created_at DESC` 直接写 | 需 `CREATE INDEX ... (created_at DESC)`，8.2+ 原生支持 |
| 定时清理 | `CREATE EVENT` | 用 `pg_cron` 或应用侧 `@Scheduled` |
| 字符集 | `utf8mb4_unicode_ci` | 无需指定，用 `COLLATE "C"` 可加速 LIKE |

迁移文件按方言拆成 `V1__init.sql`（MySQL）与 `V1__init_pg.sql` 两套，用 Flyway 的 `locations` 按 profile 切换。