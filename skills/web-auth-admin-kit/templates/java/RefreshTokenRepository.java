package com.example.auth.repo;

import com.example.auth.domain.RefreshToken;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import java.time.LocalDateTime;
import java.util.List;
import java.util.Optional;

public interface RefreshTokenRepository extends JpaRepository<RefreshToken, Long> {

    Optional<RefreshToken> findByTokenHash(String tokenHash);

    List<RefreshToken> findByUserIdAndRevokedAtIsNull(Long userId);

    /** 吊销某用户全部有效令牌：改密、封禁、解封、撤销管理员时调用。 */
    @Modifying
    @Query("""
            update RefreshToken t
               set t.revokedAt = :now, t.revokedReason = :reason
             where t.userId = :userId and t.revokedAt is null
            """)
    int revokeAll(@Param("userId") Long userId, @Param("now") LocalDateTime now, @Param("reason") String reason);

    /** 吊销同一条轮换链上所有令牌：检测到重放时调用。 */
    @Modifying
    @Query("""
            update RefreshToken t
               set t.revokedAt = :now, t.revokedReason = 'REPLAY_DETECTED'
             where t.familyId = :familyId and t.revokedAt is null
            """)
    int revokeFamily(@Param("familyId") String familyId, @Param("now") LocalDateTime now);

    @Modifying
    @Query("delete from RefreshToken t where t.expiresAt < :before")
    int deleteExpired(@Param("before") LocalDateTime before);
}