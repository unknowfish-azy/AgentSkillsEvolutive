-- V4__appeal.sql
-- 封禁申诉闭环

CREATE TABLE IF NOT EXISTS auth_appeal (
    id           BIGINT       NOT NULL AUTO_INCREMENT,
    user_id      BIGINT       NOT NULL,
    reason       VARCHAR(1000) NOT NULL,
    status       VARCHAR(16)  NOT NULL DEFAULT 'PENDING' COMMENT 'PENDING / APPROVED / REJECTED',
    handled_by   BIGINT       NULL,
    handle_note  VARCHAR(1000) NULL,
    created_at   DATETIME(3)  NOT NULL,
    handled_at   DATETIME(3)  NULL,
    PRIMARY KEY (id),
    KEY idx_appeal_user (user_id, created_at),
    KEY idx_appeal_status (status, created_at),
    CONSTRAINT fk_appeal_user FOREIGN KEY (user_id) REFERENCES auth_user (id) ON DELETE CASCADE
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci
  COMMENT ='封禁申诉';