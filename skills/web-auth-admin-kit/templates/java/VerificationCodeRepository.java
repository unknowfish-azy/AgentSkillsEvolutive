package com.example.auth.repo;

import com.example.auth.domain.VerificationCode;
import org.springframework.data.jpa.repository.JpaRepository;

import java.time.LocalDateTime;
import java.util.Optional;

public interface VerificationCodeRepository extends JpaRepository<VerificationCode, Long> {

    long countByEmailAndCreatedAtAfter(String email, LocalDateTime since);

    long countByRequestIpAndCreatedAtAfter(String ip, LocalDateTime since);

    long countByDeviceHintAndCreatedAtAfter(String deviceHint, LocalDateTime since);

    Optional<VerificationCode> findFirstByEmailAndPurposeAndUsedAtIsNullOrderByIdDesc(
            String email, String purpose);

    long countByEmailAndPurposeAndCreatedAtAfterAndUsedAtIsNull(
            String email, String purpose, LocalDateTime since);
}