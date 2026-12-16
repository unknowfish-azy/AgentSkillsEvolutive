#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
audit_auth.py — 账号体系静态审计

扫描一个后端（或全栈）代码目录，判断 `references/gap-analysis.md` 里 14 条
不足是否已经修复。纯静态扫描，不启动服务、不连数据库、不执行被扫描的代码。

用法：
    python audit_auth.py --root ./backend
    python audit_auth.py --root ./backend --json          # 机器可读
    python audit_auth.py --root ./backend --strict        # 有 FAIL 就退出码 2
    python audit_auth.py --root ./backend --verbose       # 打印命中/未命中的证据

退出码：
    0  全部 PASS 或 SKIP
    1  扫描出错（目录不存在、无文件可读）
    2  存在 FAIL（--strict 时）

判定是启发式的：它找的是「有没有做这件事的痕迹」，不是「做得对不对」。
所以 PARTIAL 一律当警示看，FAIL 才当阻断。
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

# ---------------------------------------------------------------- 常量

CODE_SUFFIXES = {
    ".java", ".kt", ".kts", ".groovy",
    ".ts", ".tsx", ".js", ".jsx", ".mjs", ".vue", ".svelte",
    ".py", ".go", ".rb", ".php", ".cs",
    ".sql", ".yml", ".yaml", ".properties", ".xml", ".toml", ".conf",
}

SKIP_DIRS = {
    ".git", ".svn", ".hg", "node_modules", "target", "build", "dist",
    ".idea", ".vscode", "__pycache__", ".venv", "venv", "env",
    ".gradle", ".mvn", "coverage", ".next", ".nuxt", "vendor",
}

# 自排除：本脚本的源码里到处是 "ddl-auto: update"、"refresh_token" 这类字样，
# 不排掉的话它会把自己判成待整改项目。
SELF_NAMES = {"audit_auth.py"}

PASS = "PASS"
PARTIAL = "PARTIAL"
FAIL = "FAIL"
SKIP = "SKIP"

STATUS_ICON = {PASS: "PASS", PARTIAL: "PART", FAIL: "FAIL", SKIP: "SKIP"}


# ---------------------------------------------------------------- 数据模型

@dataclass
class Corpus:
    """扫描到的全部文本文件。"""
    root: Path
    files: Dict[str, str] = field(default_factory=dict)
    blob: str = ""

    def find(self, pattern: str) -> List[str]:
        """返回匹配正则的文件路径列表。"""
        rx = re.compile(pattern)
        return [p for p, t in self.files.items() if rx.search(t)]

    def count(self, pattern: str) -> int:
        return len(re.findall(pattern, self.blob, flags=re.MULTILINE))

    def has(self, *patterns: str) -> bool:
        """所有 pattern 都至少命中一次才为 True。"""
        return all(re.search(p, self.blob, flags=re.MULTILINE) for p in patterns)

    def any(self, *patterns: str) -> bool:
        return any(re.search(p, self.blob, flags=re.MULTILINE) for p in patterns)


@dataclass
class Result:
    cid: str
    title: str
    status: str
    detail: str
    evidence: List[str] = field(default_factory=list)


Check = Callable[[Corpus], Tuple[str, str, List[str]]]


# ---------------------------------------------------------------- 注释剥离

def strip_comments(text: str, suffix: str = "") -> str:
    """去掉注释，避免「注释里写了 if (role == ...)」被判成手写鉴权。

    只做粗粒度处理：行注释 + 块注释。字符串里的 // 会被误伤，
    但对「有没有做某件事」这种存在性判断，误伤不会改变结论。
    """
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.DOTALL)
    if suffix in {".py", ".yml", ".yaml", ".toml", ".conf", ".properties", ".sh"}:
        text = re.sub(r"#[^\n]*", "", text)
    else:
        text = re.sub(r"//[^\n]*", "", text)
        text = re.sub(r"--[^\n]*", "", text)   # SQL
    return text


# ---------------------------------------------------------------- 扫描

def build_corpus(root: Path) -> Corpus:
    corpus = Corpus(root=root)
    for dirpath, dirnames, filenames in os.walk(root):
        # 跳过点目录，但 .github 里的 CI 配置必须扫
        dirnames[:] = [
            d for d in dirnames
            if d not in SKIP_DIRS and (not d.startswith(".") or d == ".github")
        ]
        for name in filenames:
            if name in SELF_NAMES:
                continue
            suffix = Path(name).suffix.lower()
            if suffix not in CODE_SUFFIXES:
                continue
            full = Path(dirpath) / name
            try:
                if full.stat().st_size > 2_000_000:   # 跳过超大文件（打包产物等）
                    continue
                text = full.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            rel = str(full.relative_to(root)).replace(os.sep, "/")
            corpus.files[rel] = text
    corpus.blob = "\n".join(corpus.files.values())
    return corpus


# ---------------------------------------------------------------- 14 项检查

def check_01_jwt_expiry(c: Corpus) -> Tuple[str, str, List[str]]:
    """1. JWT 无失效机制"""
    has_refresh = c.any(r"refresh[_\-]?token", r"refreshToken", r"/refresh")
    has_rotation = c.any(r"revoked_at", r"revokedAt", r"rotate", r"replaced_by", r"family_id", r"familyId")
    has_jti = c.any(r"\bjti\b", r"token_blacklist", r"tokenBlacklist", r"blacklist")
    has_expiry = c.any(r"expiresInSeconds", r"expires_in", r"expiration", r"validity", r"ACCESS_TTL")

    ev = []
    if has_refresh:
        ev.append("找到 refresh token 机制")
    if has_rotation:
        ev.append("找到轮换/吊销字段（revoked_at / family_id）")
    if has_jti:
        ev.append("找到 jti 黑名单")
    if has_expiry:
        ev.append("找到有效期配置")

    if has_refresh and has_rotation and (has_jti or has_expiry):
        return PASS, "短 access + 长 refresh + 轮换" + (" + jti 黑名单" if has_jti else ""), ev
    if has_refresh and (has_rotation or has_expiry):
        return PARTIAL, "有 refresh，但轮换或失效机制不完整", ev
    if has_refresh:
        return PARTIAL, "有 refresh 字样，但看不到轮换/吊销/黑名单", ev
    return FAIL, "找不到 refresh token 机制 —— access 一旦签发就无法失效", ev


def check_02_method_security(c: Corpus) -> Tuple[str, str, List[str]]:
    """2. 管理权限靠 service 手写 if"""
    admin_files = c.find(r"/api/admin")
    if not admin_files:
        return SKIP, "未发现 /api/admin 接口（项目可能还没有管理后台）", []

    mapping_rx = r"@(?:Get|Post|Put|Delete|Patch)Mapping"
    total_mappings = 0
    total_guard = 0
    unguarded: List[str] = []

    for path in admin_files:
        text = c.files[path]
        # 只看该文件自身声明为 admin 路由的类
        mappings = len(re.findall(mapping_rx, text))
        guards = len(re.findall(r"@PreAuthorize|@Secured|@RolesAllowed", text))
        total_mappings += mappings
        total_guard += guards
        if mappings and guards < mappings:
            unguarded.append(f"{path}（{mappings} 个端点 / {guards} 个鉴权注解）")

    enabled = c.any(r"@EnableMethodSecurity", r"@EnableGlobalMethodSecurity")

    ev = [f"管理端点 {total_mappings} 个，鉴权注解 {total_guard} 个"]
    if not enabled:
        ev.append("未找到 @EnableMethodSecurity —— 注解写了也不生效")

    if total_mappings == 0:
        return SKIP, "管理接口未使用标准 mapping 注解，无法静态判断", ev
    if unguarded:
        return FAIL, "存在未加方法级鉴权的管理端点：" + "；".join(unguarded[:3]), ev + unguarded[:5]
    if not enabled:
        return PARTIAL, "注解齐了，但没开启方法级安全（@EnableMethodSecurity）", ev

    # 手写角色判断只在后端代码里算数，且要排除注释
    hand_written = []
    for path, text in c.files.items():
        if not path.endswith((".java", ".kt")):
            continue
        code = strip_comments(text, Path(path).suffix)
        if re.search(r"getRole\(\)\s*\.\s*equals|role\s*==\s*AuthRole|\.equals\(\s*\"ROLE_", code):
            hand_written.append(path)
    if hand_written:
        return PARTIAL, "方法级鉴权已具备，但后端仍有手写 role 判断：" + ", ".join(hand_written[:2]), ev
    return PASS, "管理端点全部有方法级鉴权，且已开启 @EnableMethodSecurity", ev


def check_03_login_protection(c: Corpus) -> Tuple[str, str, List[str]]:
    """3. 登录无防爆破"""
    has_counter = c.any(r"login_attempt", r"LoginAttempt", r"failed_attempts", r"failedAttempts", r"attempt_count")
    has_lock = c.any(r"locked_until", r"lockedUntil", r"lockout", r"isLocked")
    has_window = c.any(r"Duration\.of(Minutes|Seconds)", r"plusMinutes", r"minusMinutes", r"window", r"threshold")
    has_ip_dim = c.any(r"identifier_type", r"identifierType", r"byIp", r"ip_limit", r"login.*ip")
    has_device_dim = c.any(r"device_hint", r"deviceHint", r"deviceFingerprint", r"device_id")

    dims = sum([has_counter, has_ip_dim, has_device_dim])
    ev = []
    if has_counter:
        ev.append("有失败计数")
    if has_lock:
        ev.append("有锁定字段")
    if has_window:
        ev.append("有时间窗")
    if has_ip_dim:
        ev.append("有 IP 维度")
    if has_device_dim:
        ev.append("有设备维度")

    if has_counter and has_lock and dims >= 2:
        return PASS, f"登录限流已覆盖 {dims} 个维度且有锁定", ev
    if has_counter and has_lock:
        return PARTIAL, "有计数与锁定，但只有单一维度（建议补 IP / 设备）", ev
    if has_counter or has_lock:
        return PARTIAL, "只做了计数或锁定的一半", ev
    return FAIL, "找不到任何登录失败计数或锁定逻辑 —— 可无限次试密码", ev


def check_04_password_reset(c: Corpus) -> Tuple[str, str, List[str]]:
    """4. 无密码找回"""
    has_forgot = c.any(r"forgot", r"reset[-_]?password", r"resetPassword", r"/password/forgot")
    has_token_store = c.any(r"password_reset_token", r"PasswordResetToken", r"reset_token", r"resetToken")
    has_hash = c.any(r"token_hash", r"tokenHash", r"sha256", r"SHA-256", r"digest")
    has_expiry = c.any(r"expires_at", r"expiresAt", r"expiresIn", r"plusMinutes")

    ev = []
    if has_forgot:
        ev.append("有找回入口")
    if has_token_store:
        ev.append("有重置 token 存储")
    if has_hash:
        ev.append("token 以哈希形式存储")
    if has_expiry:
        ev.append("token 有有效期")

    if has_forgot and has_token_store and has_expiry:
        if has_hash:
            return PASS, "一次性重置 token，哈希存储且有有效期", ev
        return PARTIAL, "有重置 token，但看不到哈希存储 —— 明文 token 泄露即失守", ev
    if has_forgot:
        return PARTIAL, "有找回入口，但没有对应的 token 存储", ev
    return FAIL, "找不到密码找回机制", ev


def check_05_verification_rate_limit(c: Corpus) -> Tuple[str, str, List[str]]:
    """5. 验证码限流单一"""
    code_files = c.find(r"verification|verifyCode|verificationCode|验证码")
    if not code_files:
        return SKIP, "未发现验证码相关代码", []

    text = "\n".join(c.files[p] for p in code_files)
    has_email = bool(re.search(r"email", text, re.I))
    has_ip = bool(re.search(r"\bip\b|requestIp|request_ip|clientIp|remoteAddr|X-Forwarded-For", text))
    has_device = bool(re.search(r"device|fingerprint|userAgent|user_agent", text, re.I))
    has_cooldown = bool(re.search(r"60|cooldown|间隔|throttle|lastSent|sentAt", text))
    has_consume = bool(re.search(r"used_at|usedAt|attempt_count|attemptCount|作废|consume", text))

    dims = [has_email, has_ip, has_device]
    ev = [f"发码代码位于 {len(code_files)} 个文件"]
    if has_cooldown:
        ev.append("有发送冷却")
    if has_consume:
        ev.append("有消费/作废标记")

    if sum(dims) >= 3 and has_cooldown:
        return PASS, "验证码三维限流（邮箱 / IP / 设备）齐备", ev
    if sum(dims) >= 2:
        return PARTIAL, f"限流只覆盖 {sum(dims)}/3 个维度", ev
    return FAIL, "验证码没有多维度限流 —— 可被批量轰炸邮箱", ev


def check_06_default_credentials(c: Corpus) -> Tuple[str, str, List[str]]:
    """6. 默认凭据偏弱"""
    bootstrap = [
        p for p in c.find(r"AdminBootstrap|DataInitializer|CommandLineRunner|ApplicationRunner|initAdmin|createAdmin")
        if p.endswith((".java", ".kt"))
    ]
    literal_pw = re.findall(
        r"""(?:password|passwd|pwd)\s*[:=]\s*["']([^"']{4,})["']""",
        c.blob, flags=re.I,
    )
    weak_literals = [p for p in literal_pw if p.lower() in {
        "admin", "admin123", "123456", "password", "12345678", "root", "test", "admin888", "123456789",
    }]

    env_based = c.any(r"@Value\s*\(", r"getenv", r"System\.getenv", r"Environment\b", r"\$\{ADMIN")
    strength = c.any(
        r"length\(\s*\)\s*<\s*8", r"length\s*<\s*8", r"passwordStrength", r"validatePassword",
        r"weak", r"mustChangePassword", r"must_change_password",
    )
    fail_fast = c.any(r"throw new \w*(IllegalStateException|IllegalArgumentException|BeanCreationException|RuntimeException)",
                      r"ApplicationFailedEvent", r"SpringApplication\.exit")

    ev = []
    if bootstrap:
        ev.append(f"初始化入口：{', '.join(bootstrap[:2])}")
    if env_based:
        ev.append("凭据来自环境变量/配置")
    if strength:
        ev.append("有密码强度校验或强制改密")
    if fail_fast:
        ev.append("校验失败会中断启动")

    if weak_literals:
        return FAIL, f"发现硬编码弱密码：{', '.join(sorted(set(weak_literals))[:3])}", ev
    if bootstrap and env_based and strength:
        return PASS, "初始凭据走环境变量，且有强度校验/强制改密", ev
    if env_based and strength:
        return PASS, "凭据外部化且有强度校验", ev
    if env_based:
        return PARTIAL, "凭据外部化了，但没有强度校验", ev
    return PARTIAL, "未发现显式初始化逻辑，无法确认默认凭据策略", ev


def check_07_migrations(c: Corpus) -> Tuple[str, str, List[str]]:
    """7. 靠 JPA 自动建表"""
    migration_files = sorted(
        p for p in c.files
        if re.search(r"(?:^|/)V\d+__.*\.sql$", p, re.I) or re.search(r"db/migration", p, re.I)
    )
    ddl_update = c.any(r"ddl-auto\s*:\s*update", r'hibernate\.hbm2ddl\.auto\s*=\s*update', r'ddl-auto:\s*create')
    flyway = c.any(r"flyway", r"liquibase")

    ev = []
    if migration_files:
        ev.append(f"迁移脚本 {len(migration_files)} 个：{migration_files[0]} …")
    if flyway:
        ev.append("引入 Flyway/Liquibase")
    if ddl_update:
        ev.append("仍存在 ddl-auto: update")

    if migration_files and not ddl_update:
        return PASS, f"版本化迁移 {len(migration_files)} 个，未使用自动建表", ev
    if migration_files and ddl_update:
        return PARTIAL, "有迁移脚本，但配置里仍有 ddl-auto: update（会与迁移冲突）", ev
    if ddl_update:
        return FAIL, "使用 ddl-auto: update 自动建表，无版本化迁移", ev
    if flyway:
        return PARTIAL, "引入了 Flyway 但没找到 V*__*.sql 迁移脚本", ev
    return FAIL, "既无迁移脚本也无版本化管理 —— 表结构靠自动同步", ev


def check_08_tests_ci(c: Corpus) -> Tuple[str, str, List[str]]:
    """8. 无测试与 CI"""
    test_files = [
        p for p in c.files
        if re.search(r"(?:^|/)(?:src/test/|tests?/|__tests__/)", p)
        or re.search(r"(?:Test|Tests|Spec)\.(?:java|kt|ts|js|py)$", p)
    ]
    ci_files = [p for p in c.files if re.search(r"\.github/workflows/.*\.ya?ml$", p)]
    ci_files += [p for p in c.files if re.search(r"(?:^|/)(?:gitlab-ci\.yml|Jenkinsfile|azure-pipelines\.yml)$", p)]

    ev = []
    if test_files:
        ev.append(f"测试文件 {len(test_files)} 个")
    if ci_files:
        ev.append(f"CI 配置：{', '.join(ci_files[:2])}")

    if test_files and ci_files:
        return PASS, f"测试 {len(test_files)} 个 + CI 已配置", ev
    if test_files:
        return PARTIAL, "有测试但没有 CI —— 测试不会被自动执行", ev
    if ci_files:
        return PARTIAL, "有 CI 但没有测试，流水线无实质门禁", ev
    return FAIL, "既无测试也无 CI", ev


def check_09_audit(c: Corpus) -> Tuple[str, str, List[str]]:
    """9. 管理操作无审计"""
    has_annotation = c.any(r"@Audited", r"@AuditLog", r"auditLog\(", r"AuditService", r"audit\(")
    has_table = c.any(r"audit_log", r"auditLog", r"AuditLog")
    has_aspect = c.any(r"@Aspect", r"ProceedingJoinPoint", r"HandlerInterceptor", r"OncePerRequestFilter")
    has_sensitive_guard = c.any(r"passwordHash", r"sanitize", r"mask", r"脱敏", r"\*\*\*")

    ev = []
    if has_annotation:
        ev.append("有审计注解/服务调用")
    if has_table:
        ev.append("有审计表或实体")
    if has_aspect:
        ev.append("有切面/拦截器实现")
    if has_sensitive_guard:
        ev.append("有敏感字段脱敏处理")

    if has_annotation and has_table:
        if has_sensitive_guard:
            return PASS, "审计落表，且做了敏感字段脱敏", ev
        return PARTIAL, "审计已落表，但没看到敏感字段过滤 —— 快照可能带出密码哈希", ev
    if has_annotation or has_table:
        return PARTIAL, "审计只做了一半（注解或表缺其一）", ev
    return FAIL, "管理操作没有任何审计留痕", ev


def check_10_ai_bot(c: Corpus) -> Tuple[str, str, List[str]]:
    """10. AI/Bot 规则（不在本 kit 范围）"""
    return SKIP, "AI/Bot 规则属于业务策略，本 kit 不覆盖（见 gap-analysis.md 第 10 条）", []


def check_11_frontend_ts(c: Corpus) -> Tuple[str, str, List[str]]:
    """11. 前端纯 JS"""
    frontend = [p for p in c.files if p.endswith((".ts", ".tsx", ".js", ".jsx", ".vue", ".svelte"))]
    if not frontend:
        return SKIP, "未发现前端代码（纯后端项目）", []

    auth_stores = [
        p for p in frontend
        if re.search(r"(?:auth|user|login|session)", Path(p).name, re.I)
        and re.search(r"defineStore|createStore|Vuex|reactive\(|useState|createContext", c.files[p])
    ]
    if not auth_stores:
        return SKIP, "未发现认证 store，无法判断", []

    ts_stores = [p for p in auth_stores if p.endswith((".ts", ".tsx"))]
    js_stores = [p for p in auth_stores if p.endswith((".js", ".jsx"))]
    any_typed = c.any(r"interface\s+\w+", r":\s*(?:string|number|boolean)\b", r"<[A-Z]\w*>")

    ev = [f"认证 store：{', '.join(auth_stores[:3])}"]
    if ts_stores:
        ev.append(f"TS 版 {len(ts_stores)} 个")
    if js_stores:
        ev.append(f"JS 版 {len(js_stores)} 个")

    if ts_stores and not js_stores and any_typed:
        return PASS, "认证 store 为 TypeScript 且有类型定义", ev
    if ts_stores:
        return PARTIAL, "有 TS 版 store，但仍存在 JS 版本", ev
    return FAIL, "认证 store 仍是纯 JS，无类型约束", ev


def check_12_stateless(c: Corpus) -> Tuple[str, str, List[str]]:
    """12. 单点部署（会话落内存）"""
    # 内存态只在真实代码里算数，注释里写「不要这么干」不该被判定
    in_memory = []
    for path, text in c.files.items():
        if not path.endswith((".java", ".kt", ".ts", ".js", ".py", ".go")):
            continue
        code = strip_comments(text, Path(path).suffix)
        if re.search(
            r"ConcurrentHashMap|static\s+final\s+Map<[^>]*[Tt]oken|Map<String,\s*(?:String|Object)>\s+\w*(?:token|session)",
            code,
        ):
            in_memory.append(path)
    persisted = c.any(
        r"refresh_token", r"redisTemplate", r"RedisTemplate", r"@Cacheable",
        r"JdbcTemplate", r"JpaRepository", r"token_blacklist",
    )
    ev = []
    if in_memory:
        ev.append(f"疑似内存态存储：{', '.join(in_memory[:3])}")
    if persisted:
        ev.append("令牌/会话有持久化（DB 或 Redis）")

    if in_memory and not persisted:
        return FAIL, "令牌存在内存 Map 中，多实例部署会各自为政", ev
    if in_memory and persisted:
        return PARTIAL, "有持久化，但仍存在内存态结构 —— 确认它不是令牌/黑名单存储", ev
    if persisted:
        return PASS, "会话/令牌落库或走 Redis，可水平扩展", ev
    return PARTIAL, "未找到明确的会话存储实现，无法确认", ev


def check_13_werewolf(c: Corpus) -> Tuple[str, str, List[str]]:
    """13. 狼人杀文字版（不在本 kit 范围）"""
    return SKIP, "狼人杀文字版属于具体业务，本 kit 不覆盖（见 gap-analysis.md 第 13 条）", []


def check_14_pagination(c: Corpus) -> Tuple[str, str, List[str]]:
    """14. 硬编码 50/100 条"""
    has_pageable = c.any(r"Pageable", r"PageRequest", r"Page<", r"@RequestParam\(defaultValue\s*=\s*\"0\"\)")
    has_max = c.any(r"MAX_PAGE_SIZE", r"maxPageSize", r"Math\.min\(", r"Math\.max\(", r"pageSize\s*>\s*\d+")
    hardcoded = re.findall(
        r"(?:limit|size|pageSize|LIMIT)\s*[:=]\s*(?:50|100|200|500)\b", c.blob
    )
    unbounded = c.find(r"findAll\(\)\s*;")   # 无参 findAll 常见于「拉全量再内存过滤」

    ev = []
    if has_pageable:
        ev.append("使用 Pageable / Page")
    if has_max:
        ev.append("有分页上限保护")
    if hardcoded:
        ev.append(f"发现硬编码分页值 {len(hardcoded)} 处")
    if unbounded:
        ev.append(f"疑似全量查询：{', '.join(unbounded[:2])}")

    if has_pageable and has_max and not unbounded:
        return PASS, "全部走 Pageable，且有 size 上限", ev
    if has_pageable and not unbounded:
        return PARTIAL, "用了分页，但缺 size 上限保护（可被传 size=100000 打爆）", ev
    if hardcoded or unbounded:
        return FAIL, "存在硬编码条数或全量查询", ev
    return FAIL, "找不到分页实现", ev


# ---------------------------------------------------------------- 注册表

CHECKS: List[Tuple[str, str, Check]] = [
    ("01", "JWT 无失效机制", check_01_jwt_expiry),
    ("02", "管理权限靠 service 手写 if", check_02_method_security),
    ("03", "登录无防爆破", check_03_login_protection),
    ("04", "无密码找回", check_04_password_reset),
    ("05", "验证码限流单一", check_05_verification_rate_limit),
    ("06", "默认凭据偏弱", check_06_default_credentials),
    ("07", "靠 JPA 自动建表", check_07_migrations),
    ("08", "无测试与 CI", check_08_tests_ci),
    ("09", "管理操作无审计", check_09_audit),
    ("10", "AI/Bot 规则实现（范围外）", check_10_ai_bot),
    ("11", "前端纯 JS", check_11_frontend_ts),
    ("12", "单点部署（会话在内存）", check_12_stateless),
    ("13", "狼人杀文字版（范围外）", check_13_werewolf),
    ("14", "硬编码 50/100 条", check_14_pagination),
]


# ---------------------------------------------------------------- 输出

def render_text(results: List[Result], root: Path, verbose: bool) -> str:
    lines: List[str] = []
    counts = {PASS: 0, PARTIAL: 0, FAIL: 0, SKIP: 0}
    for r in results:
        counts[r.status] += 1

    lines.append("")
    lines.append(f"账号体系静态审计  ·  {root}")
    lines.append("=" * 68)
    for r in results:
        icon = {PASS: "[PASS]", PARTIAL: "[PART]", FAIL: "[FAIL]", SKIP: "[SKIP]"}[r.status]
        lines.append(f"{icon} {r.cid}  {r.title}")
        lines.append(f"        {r.detail}")
        if verbose:
            for e in r.evidence:
                lines.append(f"          · {e}")
    lines.append("-" * 68)
    lines.append(
        f"合计 {len(results)} 项：通过 {counts[PASS]} · 待补 {counts[PARTIAL]} · "
        f"缺失 {counts[FAIL]} · 不适用 {counts[SKIP]}"
    )

    if counts[FAIL]:
        lines.append("")
        lines.append("阻断项（必须修）：")
        for r in results:
            if r.status == FAIL:
                lines.append(f"  · {r.cid} {r.title} —— {r.detail}")
    if counts[PARTIAL]:
        lines.append("")
        lines.append("待补项（建议修）：")
        for r in results:
            if r.status == PARTIAL:
                lines.append(f"  · {r.cid} {r.title} —— {r.detail}")

    lines.append("")
    return "\n".join(lines)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="账号体系静态审计：检查 14 条常见不足是否已修复",
    )
    parser.add_argument("--root", required=True, help="要扫描的项目根目录")
    parser.add_argument("--json", action="store_true", help="输出 JSON（供 CI 消费）")
    parser.add_argument("--strict", action="store_true", help="存在 FAIL 时退出码 2")
    parser.add_argument("--verbose", "-v", action="store_true", help="打印证据明细")
    args = parser.parse_args(argv)

    root = Path(args.root).expanduser().resolve()
    if not root.is_dir():
        print(f"错误：目录不存在或不是目录 —— {root}", file=sys.stderr)
        return 1

    corpus = build_corpus(root)
    if not corpus.files:
        print(f"错误：{root} 下没有可扫描的源码文件", file=sys.stderr)
        return 1

    results: List[Result] = []
    for cid, title, fn in CHECKS:
        try:
            status, detail, evidence = fn(corpus)
        except Exception as ex:   # 单项失败不影响整体
            status, detail, evidence = PARTIAL, f"检查自身出错：{ex}", []
        results.append(Result(cid=cid, title=title, status=status, detail=detail, evidence=evidence))

    if args.json:
        payload = {
            "root": str(root),
            "scanned_files": len(corpus.files),
            "summary": {
                PASS: sum(1 for r in results if r.status == PASS),
                PARTIAL: sum(1 for r in results if r.status == PARTIAL),
                FAIL: sum(1 for r in results if r.status == FAIL),
                SKIP: sum(1 for r in results if r.status == SKIP),
            },
            "results": [
                {
                    "id": r.cid,
                    "title": r.title,
                    "status": r.status,
                    "detail": r.detail,
                    "evidence": r.evidence,
                }
                for r in results
            ],
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(render_text(results, root, args.verbose))

    fails = sum(1 for r in results if r.status == FAIL)
    if args.strict and fails:
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())