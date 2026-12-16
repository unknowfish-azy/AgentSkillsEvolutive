package com.example.auth.repo;

import com.example.auth.domain.LoginAttempt;
import org.springframework.data.jpa.repository.JpaRepository;

import java.time.LocalDateTime;

public interface LoginAttemptRepository extends JpaRepository<LoginAttempt, Long> {

    long countByIdentifierTypeAndIdentifierAndCreatedAtAfterAndSuccessFalse(
            String identifierType, String identifier, LocalDateTime since);

    long countByIdentifierTypeAndIdentifierAndCreatedAtAfter(
            String identifierType, String identifier, LocalDateTime since);
}