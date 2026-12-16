# 上线前安全清单

> 用法：逐项打勾。**任何一项打不上，就不要上线。**
> 每一项后面标了「为什么」—— 不是走过场，是为了知道漏了会怎样。

---

## A. 令牌与会话

- [ ] **A1** access token 有效期 ≤ 15 分钟
      为什么：access 一旦泄露，窗口期就是攻击者的操作时间。
- [ ] **A2** refresh token 落库，且只存 SHA-256 哈希
      为什么：数据库泄露时明文 refresh 等于全部账号失守。
- [ ] **A3** 每次 refresh 都轮换，旧 refresh 立即置 `revoked_at`
      为什么：不轮换 = refresh 变成永久密码。
- [ ] **A4** 已吊销的 refresh 再被使用 → 吊销整个 `family_id`
      为什么：这是判断「token 被盗用」的唯一信号，必须以自重为代价换发现。
- [ ] **A5** 登出把 access 的 `jti` 拉黑，TTL = 剩余有效期
      为什么：否则登出后 access 还能用满 15 分钟。
- [ ] **A6** 改密 / 封禁 / 撤销管理员 / 重置密码 → 吊销全部 refresh
      为什么：不改这一条，被改密的账号仍能靠旧 refresh 续命。
- [ ] **A7** 令牌不写 localStorage
      为什么：任何 XSS 都能一次性拿走长期凭证。
- [ ] **A8** JWT 签名密钥从环境变量注入，长度 ≥ 32 字节，且不在仓库里
      为什么：密钥进 git 历史 = 任何人可伪造任意角色 token。

## B. 鉴权与授权

- [ ] **B1** `@EnableMethodSecurity` 已开启
- [ ] **B2** 所有 `/api/admin/**` 方法都有 `@PreAuthorize`，无遗漏
      怎么查：`grep -L PreAuthorize $(grep -rl "/api/admin" src)`
- [ ] **B3** 角色库里统一存 `ROLE_` 前缀
      为什么：`hasRole('ADMIN')` 实际匹配 `ROLE_ADMIN`，混用会永远 403。
- [ ] **B4** 不存在「前端隐藏按钮就算权限控制」的接口
- [ ] **B5** 不能封禁 / 撤销同级或更高级账号
      为什么：否则管理员互相踢，最后没人管。
- [ ] **B6** 越权测试：用普通用户 token 打每个 admin 接口，全部 403
- [ ] **B7** 越权测试：用 ADMIN token 打 SUPER_ADMIN 接口，全部 403

## C. 防爆破与限流

- [ ] **C1** 登录失败计数落库（或 Redis），不是内存 Map
      为什么：多实例部署时内存计数各自为政，限流形同虚设。
- [ ] **C2** 三层阈值生效：账号 5/15min、IP 30/10min、设备 10/10min
- [ ] **C3** 锁定期间**不校验密码**，直接拒绝
      为什么：先校验再拒绝会泄露「这个账号存在」。
- [ ] **C4** 验证码三维限流：邮箱 60s/1、IP 10min/20、设备 10min/10
- [ ] **C5** 验证码 6 位数字、10 分钟有效、一次性消费、失败 5 次作废
- [ ] **C6** 注册/发码/找回密码/登录 四个接口都有独立限流
- [ ] **C7** 压测：单 IP 每秒 20 次登录，10 分钟内被 429

## D. 密码与凭据

- [ ] **D1** 密码用 BCrypt（cost ≥ 10）或 Argon2id，不是 SHA/MD5
- [ ] **D2** 密码最小 8 位，且要求字母+数字（不要强制特殊字符，会逼用户写 `Pass123!` 这类可预测组合）
- [ ] **D3** 密码**永不明文落库、永不出现在日志**
      怎么查：`grep -rn "password" src/main/resources/logback*.xml`
- [ ] **D4** 初始管理员密码走环境变量，且首次登录强制改密
- [ ] **D5** 默认密码强度不足时**拒绝启动**（fail-fast），不是警告
- [ ] **D6** 改密需校验旧密码
- [ ] **D7** 密码找回 token 只存哈希、30 分钟有效、一次性
- [ ] **D8** 密码找回接口对「邮箱存在/不存在」返回完全相同的响应与耗时
      为什么：响应耗时差异也能枚举邮箱（用户枚举）。

## E. 审计

- [ ] **E1** `auth_audit_log` 表存在，且应用账号**无 UPDATE/DELETE 权限**
      为什么：能改的审计等于没有审计。
- [ ] **E2** 封禁、解封、禁言、指派管理员、撤销管理员、重置密码、改密 都有 `@Audited`
- [ ] **E3** 审计记录含 actor / action / target / before / after / ip / ua / result / 时间
- [ ] **E4** before/after 里**没有** passwordHash、token、secret
      怎么查：抽查一条含 `USER_BAN` 的记录，`grep -i password`
- [ ] **E5** 审计写入失败不影响主流程，但会打 error 日志
- [ ] **E6** 审计保留 ≥ 180 天，超期归档而非直接删

## F. 数据库

- [ ] **F1** 用 Flyway / Liquibase 版本化迁移，**不是** `ddl-auto: update`
      为什么：`update` 不会删列、不会改类型，生产库会慢慢长成四不像。
- [ ] **F2** 生产 `spring.jpa.hibernate.ddl-auto: validate`
- [ ] **F3** 迁移脚本已执行的**没有**被修改（checksum 变了 Flyway 直接拒绝启动）
- [ ] **F4** 应用账号只有必要权限，无 `DROP` / `GRANT`
- [ ] **F5** `auth_user.email`、`public_id`、`refresh_token.token_hash` 有唯一索引
- [ ] **F6** 列表查询有分页上限（本 kit 是 100），不存在「一次拉全量再内存过滤」
- [ ] **F7** 敏感字段（email）在日志与异常里脱敏

## G. 传输与部署

- [ ] **G1** 全站 HTTPS，HTTP 301 到 HTTPS
- [ ] **G2** 反向代理覆写 `X-Forwarded-For`，不信任客户端传的值
      为什么：不覆写就能伪造 IP 绕过 IP 限流。
- [ ] **G3** CORS 白名单写死域名，不用 `*`，且 `allowCredentials` 不为 true + `*` 组合
- [ ] **G4** 安全响应头：`X-Content-Type-Options: nosniff`、`X-Frame-Options: DENY`、`Referrer-Policy`
- [ ] **G5** CSP 至少 `default-src 'self'`
- [ ] **G6** `/actuator/**` 只暴露 `health`，其余需认证或内网
- [ ] **G7** 错误响应不含堆栈（生产 `include-message: never` 或自定义 `ErrorController`）
- [ ] **G8** 容器内非 root 运行，镜像以 `non-root` 用户启动

## H. 依赖与供应链

- [ ] **H1** 依赖版本锁定（`pom.xml` 不写 `LATEST` / `RELEASE`）
- [ ] **H2** 跑一次 `mvn dependency-check:check` 或 `trivy fs .`
- [ ] **H3** 无明文密钥、无 `.env` 入库（`.gitignore` 已覆盖）
- [ ] **H4** CI 里跑 `audit_auth.py` 且失败即阻断合并

## I. 业务一致性（容易漏但最常出事）

- [ ] **I1** 封禁后**立即**失效：吊销 refresh + 下一次请求校验 `status`
      为什么：只改数据库不改令牌，被封的人还能用 30 天。
- [ ] **I2** 撤销管理员后**立即**失效：同上
- [ ] **I3** 被封账号的 `publicId` 仍可被搜索到（用于申诉核对），但不出现在公开列表
- [ ] **I4** 禁言到期自动解除，不依赖人工
- [ ] **I5** 申诉有唯一状态机，`PENDING` 只能转 `APPROVED` / `REJECTED`
- [ ] **I6** 同一用户不能重复提交未处理申诉（唯一索引或前置查询）
- [ ] **I7** 管理员操作自己 → 拒绝（不能封自己、不能撤自己）

---

## 快速自检命令

```bash
# 1. 14 条不足是否都已修
python scripts/audit_auth.py --root ./backend

# 2. 有没有裸的 admin 接口漏了注解
grep -rn "api/admin" --include=*.java ./backend/src | grep -v PreAuthorize

# 3. 密码有没有进日志
grep -rn "password" ./backend/src/main/resources/logback*.xml

# 4. 密钥有没有进仓库
git grep -nE "(secret|password|api[_-]?key)\s*=\s*[\"'][^\"']{8,}" -- '*.yml' '*.yaml' '*.properties'

# 5. 迁移脚本是否被改过（checksum 漂移）
mvn flyway:validate
```

## 上线后 24 小时要看的日志

| 看什么 | 正常 | 异常信号 |
| --- | --- | --- |
| `REPLAY_DETECTED` 吊销 | 偶发（用户多设备登录） | 单账号短时间多次 → 令牌泄露 |
| 401 比例 | < 5% | 骤升 → 前端刷新逻辑有 bug 或密钥轮换 |
| 429 比例 | < 1% | 骤升 → 有人在爆破，或限流阈值太紧 |
| `audit_log` 写入失败 | 0 | 任何一条都要查，可能是权限被收 |
| 登录成功但 `failed_attempts` 不归零 | 0 | 计数逻辑有 bug，会把正常用户锁死 |