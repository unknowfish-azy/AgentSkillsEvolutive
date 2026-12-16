package com.example.audit;

import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import java.time.LocalDateTime;

public interface AuditLogRepository extends JpaRepository<AuditLog, Long> {

    Page<AuditLog> findAllByOrderByCreatedAtDesc(Pageable pageable);

    Page<AuditLog> findByAction(String action, Pageable pageable);

    @Query("""
            select a from AuditLog a
             where (:action is null or a.action = :action)
               and (:actorId is null or a.actorId = :actorId)
               and (:since is null or a.createdAt >= :since)
             order by a.createdAt desc
            """)
    Page<AuditLog> search(@Param("action") String action,
                          @Param("actorId") Long actorId,
                          @Param("since") LocalDateTime since,
                          Pageable pageable);

    long countByActionAndCreatedAtAfter(String action, LocalDateTime since);
}