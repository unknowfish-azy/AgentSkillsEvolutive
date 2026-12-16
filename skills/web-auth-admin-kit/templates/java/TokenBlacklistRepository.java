package com.example.security.repo;

import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;
import org.springframework.stereotype.Repository;

import java.time.Instant;

/**
 * access token 黑名单。
 *
 * 用 DB 而不是进程内 Map：多实例部署时内存黑名单各自为政，
 * 用户在 A 实例登出，B 实例仍认那张 access。
 */
@Repository
public interface TokenBlacklistRepository extends JpaRepository<TokenBlacklist, String> {

    @Query("select count(b) > 0 from TokenBlacklist b where b.jti = :jti and b.expiresAt > :now")
    boolean existsValid(@Param("jti") String jti, @Param("now") Instant now);

    /** 过期条目已无意义（access 本身也过期了），可安全删除。 */
    @Modifying
    @Query("delete from TokenBlacklist b where b.expiresAt <= :now")
    int deleteExpired(@Param("now") Instant now);

    @Modifying
    @Query("delete from TokenBlacklist b where b.userId = :userId")
    int deleteByUserId(@Param("userId") Long userId);
}