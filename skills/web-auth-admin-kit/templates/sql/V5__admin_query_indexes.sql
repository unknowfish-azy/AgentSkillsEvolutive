-- V5__admin_query_indexes.sql
-- 管理后台列表与统计的复合索引，替代「先查全量再内存过滤」

-- 用户列表：按创建时间倒序分页，可叠加角色/状态筛选
CREATE INDEX idx_auth_user_admin_list
    ON auth_user (status, role, created_at DESC);

-- 封禁/禁言扫描：找出 muted_until 已过期的记录做清理
CREATE INDEX idx_auth_user_muted
    ON auth_user (muted_until);

-- 审计查询：按操作者 + 动作 + 时间区间
CREATE INDEX idx_audit_query
    ON auth_audit_log (actor_id, action, created_at DESC);

-- 刷新令牌清理：批量吊销某用户
CREATE INDEX idx_refresh_revoke
    ON auth_refresh_token (user_id, revoked_at, expires_at);

-- 验证码防刷：按 IP + 时间窗计数
CREATE INDEX idx_code_ip_window
    ON auth_verification_code (request_ip, created_at);