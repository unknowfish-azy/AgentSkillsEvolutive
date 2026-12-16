package com.example.security;

import com.example.security.domain.TokenBlacklist;
import com.example.security.repo.TokenBlacklistRepository;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.Instant;
import java.util.Date;

/**
 * access token 黑名单（登出后立即失效）。
 *
 * 为什么落库而不是进程内 Map：
 *   多实例部署时，内存黑名单只在本进程生效 —— 用户在 A 实例登出，
 *   同一张 access 在 B 实例仍能用到过期。表结构 V1 已备好，直接用。
 *
 * 只存 jti，不存 token 全文，避免表里留下完整凭证。
 */
@Service
public class TokenBlacklistService {

    private final TokenBlacklistRepository repository;

    public TokenBlacklistService(TokenBlacklistRepository repository) {
        this.repository = repository;
    }

    /** 拉黑一张 access。重复调用幂等（主键冲突时忽略）。 */
    @Transactional
    public void revoke(String jti, Long userId, Instant expiresAt, String reason) {
        if (jti == null || jti.isBlank()) return;
        if (repository.existsValid(jti, Instant.now())) return;

        TokenBlacklist entry = new TokenBlacklist();
        entry.setJti(jti);
        entry.setUserId(userId);
        // access 过期后黑名单条目就没意义了，多给 1 分钟容错
        entry.setExpiresAt(expiresAt == null ? Instant.now().plusSeconds(900) : expiresAt);
        entry.setReason(reason);
        try {
            repository.save(entry);
        } catch (org.springframework.dao.DataIntegrityViolationException ignored) {
            // 并发重复登出，主键冲突，忽略即可
        }
    }

    public boolean contains(String jti) {
        if (jti == null || jti.isBlank()) return false;
        return repository.existsValid(jti, Instant.now());
    }

    /** 改密/封禁时批量清掉该用户的黑名单（条目本身已无意义）。 */
    @Transactional
    public int clearForUser(Long userId) {
        return repository.deleteByUserId(userId);
    }

    /** 每 10 分钟清理一次过期条目。多实例下重复删除也安全。 */
    @Scheduled(fixedDelay = 600_000L, initialDelay = 60_000L)
    @Transactional
    public int purgeExpired() {
        return repository.deleteExpired(Instant.now());
    }

    public static Instant expiryOf(Date expiration) {
        return expiration == null ? Instant.now().plusSeconds(900) : expiration.toInstant();
    }
}