-- V1__init.sql
-- 账号体系基线：用户、刷新令牌、验证码
-- 方言：MySQL 8.0+。PostgreSQL 差异见 references/schema.md。

CREATE TABLE IF NOT EXISTS auth_user (
    id                    BIGINT       NOT NULL AUTO_INCREMENT,
    public_id             VARCHAR(6)   NULL,
    email                 VARCHAR(190) NOT NULL,
    password_hash         VARCHAR(100) NOT NULL,
    role                  VARCHAR(24)  NOT NULL DEFAULT 'ROLE_USER',
    status                TINYINT      NOT NULL DEFAULT 1 COMMENT '1 正常 0 封禁',
    email_verified        TINYINT(1)   NOT NULL DEFAULT 0,
    must_change_password  TINYINT(1)   NOT NULL DEFAULT 0,
    ban_reason            VARCHAR(500) NULL,
    banned_at             DATETIME(3)  NULL,
    muted_until           DATETIME(3)  NULL,
    failed_attempts       INT          NOT NULL DEFAULT 0,
    locked_until          DATETIME(3)  NULL,
    last_login_at         DATETIME(3)  NULL,
    password_changed_at   DATETIME(3)  NULL,
    created_at            DATETIME(3)  NOT NULL,
    updated_at            DATETIME(3)  NOT NULL,
    PRIMARY KEY (id),
    UNIQUE KEY uk_auth_user_email (email),
    UNIQUE KEY uk_auth_user_public_id (public_id),
    KEY idx_auth_user_role (role),
    KEY idx_auth_user_status (status),
    KEY idx_auth_user_created (created_at)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci
  COMMENT ='账号主表';

CREATE TABLE IF NOT EXISTS auth_refresh_token (
    id            BIGINT       NOT NULL AUTO_INCREMENT,
    user_id       BIGINT       NOT NULL,
    token_hash    CHAR(64)     NOT NULL COMMENT 'SHA-256 of refresh token',
    family_id     CHAR(36)     NOT NULL COMMENT '同一轮换链的家族 ID',
    expires_at    DATETIME(3)  NOT NULL,
    revoked_at    DATETIME(3)  NULL,
    revoked_reason VARCHAR(64) NULL,
    replaced_by   BIGINT       NULL COMMENT '轮换后被哪条记录取代',
    ip            VARCHAR(64)  NULL,
    user_agent    VARCHAR(255) NULL,
    created_at    DATETIME(3)  NOT NULL,
    PRIMARY KEY (id),
    UNIQUE KEY uk_refresh_hash (token_hash),
    KEY idx_refresh_user (user_id, revoked_at),
    KEY idx_refresh_family (family_id),
    KEY idx_refresh_expires (expires_at),
    CONSTRAINT fk_refresh_user FOREIGN KEY (user_id) REFERENCES auth_user (id) ON DELETE CASCADE
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci
  COMMENT ='刷新令牌，一次性轮换';

CREATE TABLE IF NOT EXISTS auth_verification_code (
    id            BIGINT       NOT NULL AUTO_INCREMENT,
    email         VARCHAR(190) NOT NULL,
    purpose       VARCHAR(24)  NOT NULL COMMENT 'REGISTER / RESET / BIND',
    code_hash     CHAR(64)     NOT NULL COMMENT 'SHA-256 of 6-digit code',
    expires_at    DATETIME(3)  NOT NULL,
    used_at       DATETIME(3)  NULL,
    attempt_count INT          NOT NULL DEFAULT 0,
    request_ip    VARCHAR(64)  NULL,
    device_hint   VARCHAR(255) NULL,
    created_at    DATETIME(3)  NOT NULL,
    PRIMARY KEY (id),
    KEY idx_code_lookup (email, purpose, used_at, id),
    KEY idx_code_expires (expires_at),
    KEY idx_code_ip (request_ip, created_at)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci
  COMMENT ='邮箱验证码';

CREATE TABLE IF NOT EXISTS auth_token_blacklist (
    jti        CHAR(36)    NOT NULL,
    user_id    BIGINT      NOT NULL,
    expires_at DATETIME(3) NOT NULL COMMENT '与 access token 过期时间一致，便于清理',
    reason     VARCHAR(64) NULL COMMENT 'LOGOUT / PASSWORD_CHANGED / ACCOUNT_BLOCKED',
    created_at DATETIME(3) NOT NULL,
    PRIMARY KEY (jti),
    KEY idx_blacklist_expires (expires_at),
    KEY idx_blacklist_user (user_id)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci
  COMMENT ='登出后的 access token 黑名单';