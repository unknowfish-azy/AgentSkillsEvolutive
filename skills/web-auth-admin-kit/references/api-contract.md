# 接口契约

> 与本 kit 的 `templates/java/AuthController.java`、`AdminUserController.java` 一一对应。
> 路径里的 `{publicId}` 是对外 6 位编号，**不是**数据库自增主键。

---

## 0. 通用约定

### 请求头

| 头 | 何时带 | 说明 |
| --- | --- | --- |
| `Authorization: Bearer <accessToken>` | 除公开接口外全部 | 缺失或过期返回 401 |
| `X-Forwarded-For` | 网关自动写入 | 用于 IP 限流与审计；**不要**信任客户端伪造，需由网关覆写 |

### 统一错误体

```json
{
  "timestamp": "2026-12-16T22:04:40.123+08:00",
  "status": 400,
  "error": "BAD_REQUEST",
  "message": "邮箱或密码不正确",
  "path": "/api/auth/login",
  "traceId": "9f1c2a"
}
```

错误码只用于程序分支，文案给用户看。**不要**在 `message` 里塞 SQL、堆栈、内部 ID。

### 状态码语义

| 码 | 含义 | 前端动作 |
| --- | --- | --- |
| 200 | 成功 | — |
| 201 | 创建成功（注册、指派管理员） | 跳转 |
| 400 | 参数不合法 | 表单内联提示 |
| 401 | 未认证 / 令牌过期 | 触发一次 refresh；仍失败则跳登录 |
| 403 | 已认证但权限不足 | 403 页，不要跳登录页 |
| 404 | 资源不存在（或**故意**用来隐藏存在性） | 提示「不存在」 |
| 409 | 状态冲突（邮箱已注册、token 已用） | 提示具体冲突 |
| 423 | 账号被锁定 | 显示剩余锁定时间 |
| 429 | 触发限流 | 显示「稍后再试」，不区分维度 |
| 500 | 服务异常 | 通用兜底文案 |

---

## 1. 认证接口 `/api/auth`

### 1.1 发验证码

```http
POST /api/auth/verification-code
Content-Type: application/json

{ "email": "user@example.com", "purpose": "REGISTER" }
```

- `purpose`：`REGISTER` / `RESET` / `BIND`
- 响应 `200`：`{ "message": "如果该邮箱可用，验证码已发送" }`
- 限流：同邮箱 60s/1、同 IP 10min/20、同设备 10min/10 → `429`
- 已注册邮箱申请 `REGISTER` 时**仍返回 200**，不暴露存在性

### 1.2 注册

```http
POST /api/auth/register
{ "email": "user@example.com", "password": "S3cure!pass", "verificationCode": "123456" }
```

响应 `201`：

```json
{
  "accessToken": "eyJhbGciOi...",
  "refreshToken": "8f2a...",
  "expiresInSeconds": 900,
  "userId": 42,
  "publicId": "318204",
  "email": "user@example.com",
  "role": "ROLE_USER",
  "mustChangePassword": false
}
```

错误：

| 场景 | 码 | message |
| --- | --- | --- |
| 验证码错/过期 | 400 | `验证码不正确或已过期` |
| 邮箱已注册 | 409 | `该邮箱已注册` |
| 密码强度不足 | 400 | `密码至少 8 位，且需包含字母与数字` |

### 1.3 登录

```http
POST /api/auth/login
{ "account": "user@example.com", "password": "S3cure!pass" }
```

`account` 可以是邮箱或 6 位 `publicId`。

| 场景 | 码 | 说明 |
| --- | --- | --- |
| 账号或密码错 | 401 | `邮箱或密码不正确`（不区分） |
| 第 6 次失败 | 423 | `账号已锁定，请 15 分钟后再试` |
| IP 维度超限 | 429 | `请求过于频繁，请稍后再试` |
| 设备维度超限 | 401 | `请输入验证码` + `requireCaptcha: true` |
| 已封禁 | 403 | `账号已被封禁：<reason>` |

### 1.4 刷新

```http
POST /api/auth/refresh
{ "refreshToken": "8f2a..." }
```

| 场景 | 码 | 说明 |
| --- | --- | --- |
| 正常 | 200 | 返回**新的** access + refresh（旧 refresh 已吊销） |
| 已用过（重放） | 401 | `refresh token 已被使用，请重新登录`，并吊销该 family 全部令牌 |
| 已吊销/过期 | 401 | `请重新登录` |

### 1.5 登出

```http
POST /api/auth/logout
Authorization: Bearer <accessToken>
{ "refreshToken": "8f2a..." }
```

- 吊销该 refresh
- 把 access 的 `jti` 写入黑名单，TTL = access 剩余有效期
- 幂等：repeat 调用返回 200

### 1.6 密码找回

```http
POST /api/auth/password/forgot
{ "email": "user@example.com" }
```

恒返回 `200` `{ "message": "如果该邮箱已注册，重置邮件已发送" }`。

```http
POST /api/auth/password/reset
{ "token": "<链接里的 token>", "newPassword": "NewS3cure!pass" }
```

| 场景 | 码 |
| --- | --- |
| token 无效/过期/已用 | 400 `重置链接无效或已过期` |
| 密码强度不足 | 400 |
| 成功 | 200，并吊销该用户全部 refresh |

### 1.7 改密（登录态）

```http
POST /api/auth/password/change
Authorization: Bearer <accessToken>
{ "oldPassword": "old", "newPassword": "new" }
```

成功后吊销全部 refresh，前端需重新登录。

### 1.8 当前用户

```http
GET /api/auth/me
```

```json
{
  "userId": 42,
  "publicId": "318204",
  "email": "user@example.com",
  "role": "ROLE_ADMIN",
  "mustChangePassword": false
}
```

---

## 2. 管理接口 `/api/admin`

所有接口都要 `Authorization`。`ADMIN` 与 `SUPER_ADMIN` 的边界如下。

| 方法 | 路径 | 权限 | 审计 action |
| --- | --- | --- | --- |
| GET | `/api/admin/users` | ADMIN | — |
| POST | `/api/admin/users/{publicId}/ban` | ADMIN | `USER_BAN` |
| POST | `/api/admin/users/{publicId}/unban` | ADMIN | `USER_UNBAN` |
| POST | `/api/admin/users/{publicId}/mute` | ADMIN | `USER_MUTE` |
| POST | `/api/admin/admins` | SUPER_ADMIN | `ADMIN_ASSIGN` |
| DELETE | `/api/admin/admins/{publicId}` | SUPER_ADMIN | `ADMIN_REVOKE` |
| GET | `/api/admin/audit-logs` | SUPER_ADMIN | — |
| POST | `/api/admin/appeals/{id}/handle` | ADMIN | `APPEAL_HANDLE` |

### 2.1 用户列表

```http
GET /api/admin/users?page=0&size=20&role=ADMIN
```

| 参数 | 默认 | 约束 |
| --- | --- | --- |
| `page` | 0 | ≥ 0 |
| `size` | 20 | 1–100，超过按 100 截断 |
| `role` | 全部 | `USER` / `ADMIN` / `SUPER_ADMIN`，带不带 `ROLE_` 都行 |

响应（Spring `Page` 结构）：

```json
{
  "content": [
    {
      "publicId": "318204",
      "email": "user@example.com",
      "role": "ROLE_USER",
      "status": 1,
      "banReason": null,
      "bannedAt": null,
      "mutedUntil": null,
      "lastLoginAt": "2026-12-16T10:22:01",
      "createdAt": "2026-11-01T09:00:00"
    }
  ],
  "pageable": { "pageNumber": 0, "pageSize": 20 },
  "totalElements": 1382,
  "totalPages": 70,
  "last": false
}
```

**响应里永远没有** `passwordHash`、`failedAttempts`、`lockedUntil`。

### 2.2 封禁

```http
POST /api/admin/users/318204/ban
{ "reason": "发布违规内容" }
```

- 副作用：`status=0`、写 `banned_at`、**吊销该用户全部 refresh**（立即生效，不等 token 过期）
- 保护：目标为 `SUPER_ADMIN` 时返回 400 `不能操作终极管理员`

### 2.3 禁言

```http
POST /api/admin/users/318204/mute
{ "minutes": 60 }
```

`minutes` 限制在 1 – 43200（30 天）。

### 2.4 指派管理员

```http
POST /api/admin/admins
{ "email": "a@example.com", "password": "InitS3cure!pass" }
```

- 邮箱不存在 → 自动建号，`emailVerified=true`，`mustChangePassword=true`
- 已存在 → 仅提权
- 新建时必须给 ≥8 位密码，否则 400

### 2.5 撤销管理员

```http
DELETE /api/admin/admins/318204
```

- 目标为 `SUPER_ADMIN` → 400 `不能撤销终极管理员`
- 副作用：降为 `ROLE_USER`、随机化密码哈希、置 `mustChangePassword`、吊销全部 refresh

---

## 3. 前端消费约定

### 3.1 刷新时序

```text
请求 → 401
  ├─ 是 /refresh 自身 → 清态，跳登录
  └─ 否则 → 单次飞行刷新
        ├─ 成功 → 用新 access 重放原请求（最多 1 次）
        └─ 失败 → 清态，跳登录
```

关键点：**并发 401 只能发一次 `/refresh`**。多个并发刷新会触发轮换重放检测，把账号全家吊销 —— 这是本 kit 最容易踩的坑。

### 3.2 角色判断

后端返回 `ROLE_ADMIN`（带前缀）。前端判断：

```ts
auth.hasAnyRole(['ROLE_ADMIN'])        // ✅
auth.user.role === 'ADMIN'             // ❌ 永远 false
```

### 3.3 403 与 401 的区别

- 401 → 身份问题 → 刷新/重登
- 403 → 权限问题 → 刷新**没有用**，直接提示无权限

把 403 当 401 处理会导致「普通用户点管理按钮 → 无限刷新 → 被限流」的雪崩。