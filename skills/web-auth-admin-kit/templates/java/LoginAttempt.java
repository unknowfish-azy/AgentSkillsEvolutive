package com.example.auth.domain;

import jakarta.persistence.*;
import java.time.LocalDateTime;

/**
 * 登录尝试流水，用于账号 / IP / 设备三层限流。
 *
 * 不落内存 Map：多实例部署时内存计数会失效。
 */
@Entity
@Table(name = "auth_login_attempt")
public class LoginAttempt {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    /** 邮箱 / IP / 设备指纹。 */
    @Column(nullable = false, length = 190)
    private String identifier;

    /** EMAIL / IP / DEVICE。 */
    @Column(name = "identifier_type", nullable = false, length = 16)
    private String identifierType;

    @Column(nullable = false)
    private Boolean success = false;

    @Column(name = "created_at", nullable = false)
    private LocalDateTime createdAt;

    @Column(length = 64)
    private String ip;

    @Column(name = "user_agent", length = 255)
    private String userAgent;

    @PrePersist
    void prePersist() {
        if (createdAt == null) createdAt = LocalDateTime.now();
    }

    public Long getId() { return id; }
    public void setId(Long id) { this.id = id; }

    public String getIdentifier() { return identifier; }
    public void setIdentifier(String identifier) { this.identifier = identifier; }

    public String getIdentifierType() { return identifierType; }
    public void setIdentifierType(String identifierType) { this.identifierType = identifierType; }

    public Boolean getSuccess() { return success; }
    public void setSuccess(Boolean success) { this.success = success; }

    public LocalDateTime getCreatedAt() { return createdAt; }
    public void setCreatedAt(LocalDateTime createdAt) { this.createdAt = createdAt; }

    public String getIp() { return ip; }
    public void setIp(String ip) { this.ip = ip; }

    public String getUserAgent() { return userAgent; }
    public void setUserAgent(String userAgent) { this.userAgent = userAgent; }
}