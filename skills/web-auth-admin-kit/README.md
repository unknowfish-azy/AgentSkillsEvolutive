# web-auth-admin-kit

> Web 项目的账号体系与管理员后台参考实现
> 版本 v1.0.0 ｜ 分支 `skill/web-auth-admin-kit`
> 来源：[`unknowfish-azy/Familyspace_Tongmeng`](https://github.com/unknowfish-azy/Familyspace_Tongmeng)
> 默认栈：Spring Boot 3.x/4 + Spring Security 6 + Spring Data JPA + Flyway + MySQL 8 + Vue 3 + TypeScript

---

## 它解决什么问题

大多数 AI 生成的 Web 项目，账号体系长这样：

- JWT 签发后永不失效，没有 refresh，没有黑名单
- 管理接口在 service 里 `if (role == "admin")` 判一下
- 登录接口无限次试密码，没有锁定
- 没有密码找回
- 验证码只有一个「60 秒」限制
- 初始管理员密码硬编码在代码里
- 靠 `ddl-auto: update` 建表，没有迁移版本
- 没有任何测试
- 封禁、指派管理员这些操作查不到谁做的
- 列表接口 `findAll()` 拉全量再内存过滤

这 10 条在 `Familyspace_Tongmeng` 里逐条列过（该仓库 README 的「不足与改进」）。
本 kit 就是把它们**一次性补齐**，并且每条都配了验收方式。

另外 4 条（AI/Bot 规则、狼人杀文字版）属于具体业务，不在本 kit 范围。

完整对照见 [`references/gap-analysis.md`](references/gap-analysis.md)。

---

## 能力边界

**覆盖**

| 能力 | 做法 |
| --- | --- |
| 邮箱注册 | 验证码（三维限流）→ 建号 → 直接发双令牌 |
| 登录 | 邮箱或 publicId，三层防爆破，锁定 |
| 令牌 | access 15min + refresh 30d，一次性轮换，重放检测 |
| 登出 | 吊销 refresh + jti 拉黑（落库，多实例有效） |
| 密码找回 | 一次性 token（哈希存储，30min），不暴露邮箱存在性 |
| 改密 | 校验旧密码，改完吊销全部 refresh |
| 角色 | `ROLE_USER` / `ROLE_ADMIN` / `ROLE_SUPER_ADMIN`，方法级 `@PreAuthorize` |
| 管理员后台 | 分页列表、封禁、解封、禁言、指派/撤销管理员 |
| 申诉 | 封禁申诉表 + 状态机 |
| 审计 | `@Audited` AOP 落表，敏感字段自动脱敏 |
| 迁移 | Flyway V1–V5，生产 `ddl-auto: validate` |
| 前端 | TS 版 Pinia store、401 单次飞行刷新、路由守卫、登录页 |
| 测试 | 8 条核心回归（含「超管被 hasRole(ADMIN) 误挡」这类经典 bug） |
| CI | 五道门禁，14 条审计 `--strict` 阻断 |

**不覆盖**

- AI/Bot 行为规则（业务策略）
- 狼人杀等具体玩法
- 第三方登录（GitHub/OAuth）—— 用现成 IdP
- 金融级合规（KYC、硬件密钥、独立审计服务）
- 短信验证码厂商对接 —— 实现 `VerificationSender` 接口即可

---

## 目录

```text
skills/web-auth-admin-kit/
├── SKILL.md                        # 主文档：五步落地、核心机制、接口速查、常见坑
├── README.md                       # 本文件
├── CHANGELOG.md
├── references/
│   ├── gap-analysis.md             # 14 条不足 → 整改 → 验收
│   ├── api-contract.md             # 接口契约：请求/响应/错误码/前端时序
│   ├── schema.md                   # 8 张表的字段与索引意图 + PG 差异
│   └── security-checklist.md       # 上线前 9 组 40+ 项清单
├── templates/
│   ├── application.yml
│   ├── sql/                        # V1–V5 迁移
│   ├── java/                       # 30 个文件：实体/仓库/服务/控制器/切面/配置
│   └── vue/                        # authStore.ts / http.ts / router-guard.ts / LoginView.vue
├── scripts/
│   └── audit_auth.py               # 14 项静态审计，--strict 可接 CI
├── tests/
│   └── AuthFlowTest.java
└── .github/workflows/auth-ci.yml
```

---

## 30 秒上手

```bash
# 1. 把模板铺进你的项目
cd skills/web-auth-admin-kit
cp -r templates/sql/*        ~/your-project/src/main/resources/db/migration/
cp    templates/application.yml ~/your-project/src/main/resources/

# 2. 按 SKILL.md 的五步接代码（安全层 → 业务层 → 审计 → 前端）

# 3. 跑审计
python scripts/audit_auth.py --root ~/your-project --strict
```

---

## 三条最容易踩的坑

### 1. 并发刷新会把自己锁死

前端多个请求同时 401，各发一次 `/refresh`：

```text
请求 A 401 → POST /refresh (R1) → 成功，R1 置 revoked，签发 R2
请求 B 401 → POST /refresh (R1) → 命中已吊销 → 判定重放 → 吊销全家
```

结果：用户被强制登出，且新签发的 R2 也废了。
`templates/vue/http.ts` 用「单次飞行」Promise 解决 —— 并发 401 只发一次刷新。

### 2. `hasRole("ADMIN")` 会把超管挡在门外

`hasRole` 匹配的是 `ROLE_ADMIN` 这一个值，`ROLE_SUPER_ADMIN` 不满足它。
安全链必须写 `hasAnyRole("ADMIN", "SUPER_ADMIN")`。
`AuthFlowTest` 里第 7 条专门回归这个。

### 3. 审计快照会把密码哈希写进审计表

`AuditService.sanitize()` 会递归把含 `password` / `hash` / `token` / `secret` 的键替换成 `***`。
不要图省事直接 `objectMapper.writeValueAsString(userAccount)`。

---

## 审计脚本

```bash
python scripts/audit_auth.py --root ./backend           # 人类可读
python scripts/audit_auth.py --root ./backend --json    # CI 消费
python scripts/audit_auth.py --root ./backend --strict  # 有 FAIL 退出码 2
python scripts/audit_auth.py --root ./backend -v        # 打印证据
```

14 项里 10 项、13 项标为 SKIP（范围外），其余 12 项必须全 PASS。

自检基线（对本 kit 自身模板）：**通过 12 · 待补 0 · 缺失 0 · 不适用 2**。

判定是启发式的 —— 它看「有没有做这件事的痕迹」，不看「做得对不对」。
所以 PARTIAL 当警示、FAIL 当阻断，最终以 `references/security-checklist.md` 的手工清单为准。

---

## 演进记录

| 版本 | 变化 |
| --- | --- |
| v1.0.0 | 首版。14 条不足全部给出实现 + 验收；30 个 Java 模板、5 个迁移、4 个 Vue 模板、审计脚本、8 条集成测试、五道 CI 门禁 |

后续演进在 `CHANGELOG.md`。新分支从 `skill/web-auth-admin-kit` 切出，叠加不覆盖。

---

## 来源与许可

能力模型提取自 [`unknowfish-azy/Familyspace_Tongmeng`](https://github.com/unknowfish-azy/Familyspace_Tongmeng) 的账号体系与其 README 中列出的不足点；实现代码为重新编写，不复制原仓库源码。

许可：MIT。