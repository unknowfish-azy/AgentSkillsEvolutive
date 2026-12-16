package com.example.security.domain;

import jakarta.persistence.*;
import java.time.Instant;

/**
 * 登出后的 access token 黑名单。
 *
 * 主键就是 jti，所以同一张 access 重复登出不会产生重复行（幂等）。
 * 只在「登出」和「改密/封禁后强制失效」时写入，量级很小。
 */
@Entity
@Table(name = "auth_token_blacklist")
public class TokenBlacklist {

    @Id
    @Column(length = 36, nullable = false)
    private String jti;

    @Column(name = "user_id", nullable = false)
    private Long userId;

    /** 与 access token 的 exp 一致；到期即无意义，可清理。 */
    @Column(name = "expires_at", nullable = false)
    private Instant expiresAt;

    @Column(name = "created_at", nullable = false)
    private Instant createdAt;

    @Column(name = "reason", length = 64)
    private String reason;

    @PrePersist
    void prePersist() {
        if (createdAt == null) createdAt = Instant.now();
    }

    public String getJti() { return jti; }
    public void setJti(String jti) { this.jti = jti; }

    public Long getUserId() { return userId; }
    public void setUserId(Long userId) { this.userId = userId; }

    public Instant getExpiresAt() { return expiresAt; }
    public void setExpiresAt(Instant expiresAt) { this.expiresAt = expiresAt; }

    public Instant getCreatedAt() { return createdAt; }
    public void setCreatedAt(Instant createdAt) { this.createdAt = createdAt; }

    public String getReason() { return reason; }
    public void setReason(String reason) { this.reason = reason; }
}