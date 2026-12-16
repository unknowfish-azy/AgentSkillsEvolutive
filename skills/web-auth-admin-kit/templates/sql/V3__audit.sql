-- V3__audit.sql
-- 管理操作审计：只增不改

CREATE TABLE IF NOT EXISTS auth_audit_log (
    id           BIGINT       NOT NULL AUTO_INCREMENT,
    actor_id     BIGINT       NULL COMMENT '操作者，系统任务为 NULL',
    actor_role   VARCHAR(24)  NULL,
    action       VARCHAR(48)  NOT NULL COMMENT 'USER_BAN / USER_UNBAN / ADMIN_ASSIGN ...',
    target_type  VARCHAR(32)  NULL COMMENT 'USER / ROLE / ROOM',
    target_id    VARCHAR(64)  NULL,
    before_json  JSON         NULL,
    after_json   JSON         NULL,
    ip           VARCHAR(64)  NULL,
    user_agent   VARCHAR(255) NULL,
    result       VARCHAR(16)  NOT NULL DEFAULT 'SUCCESS' COMMENT 'SUCCESS / FAILED',
    detail       VARCHAR(500) NULL,
    created_at   DATETIME(3)  NOT NULL,
    PRIMARY KEY (id),
    KEY idx_audit_actor (actor_id, created_at),
    KEY idx_audit_action (action, created_at),
    KEY idx_audit_target (target_type, target_id),
    KEY idx_audit_created (created_at)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci
  COMMENT ='管理操作审计，只允许 INSERT';

-- 审计表只允许插入：撤销 UPDATE/DELETE 权限（按实际部署账号调整）
-- REVOKE UPDATE, DELETE ON your_db.auth_audit_log FROM 'app_user'@'%';

-- 审计保留 180 天，超期归档而不是直接删
CREATE EVENT IF NOT EXISTS ev_cleanup_audit
    ON SCHEDULE EVERY 1 DAY
    DO DELETE FROM auth_audit_log WHERE created_at < DATE_SUB(NOW(), INTERVAL 180 DAY);