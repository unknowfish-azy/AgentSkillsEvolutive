-- V2__login_protection.sql
-- 登录防爆破与密码找回

CREATE TABLE IF NOT EXISTS auth_login_attempt (
    id              BIGINT       NOT NULL AUTO_INCREMENT,
    identifier      VARCHAR(190) NOT NULL COMMENT '邮箱 / IP / 设备指纹',
    identifier_type VARCHAR(16)  NOT NULL COMMENT 'EMAIL / IP / DEVICE',
    success         TINYINT(1)   NOT NULL DEFAULT 0,
    created_at      DATETIME(3)  NOT NULL,
    ip              VARCHAR(64)  NULL,
    user_agent      VARCHAR(255) NULL,
    PRIMARY KEY (id),
    KEY idx_attempt_lookup (identifier_type, identifier, created_at),
    KEY idx_attempt_created (created_at)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci
  COMMENT ='登录尝试流水，用于三层限流';

CREATE TABLE IF NOT EXISTS auth_password_reset_token (
    id         BIGINT       NOT NULL AUTO_INCREMENT,
    user_id    BIGINT       NOT NULL,
    token_hash CHAR(64)     NOT NULL,
    expires_at DATETIME(3)  NOT NULL,
    used_at    DATETIME(3)  NULL,
    request_ip VARCHAR(64)  NULL,
    created_at DATETIME(3)  NOT NULL,
    PRIMARY KEY (id),
    UNIQUE KEY uk_reset_hash (token_hash),
    KEY idx_reset_user (user_id, used_at),
    CONSTRAINT fk_reset_user FOREIGN KEY (user_id) REFERENCES auth_user (id) ON DELETE CASCADE
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci
  COMMENT ='密码找回 token，只存哈希';

-- 清理历史流水，避免表无限增长
CREATE EVENT IF NOT EXISTS ev_cleanup_login_attempt
    ON SCHEDULE EVERY 1 DAY
    DO DELETE FROM auth_login_attempt WHERE created_at < DATE_SUB(NOW(), INTERVAL 30 DAY);