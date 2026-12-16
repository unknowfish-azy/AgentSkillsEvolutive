package com.example.auth.repo;

import com.example.auth.domain.UserAccount;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.Optional;

public interface UserAccountRepository extends JpaRepository<UserAccount, Long> {

    Optional<UserAccount> findByEmail(String email);

    Optional<UserAccount> findByPublicId(String publicId);

    boolean existsByEmail(String email);

    /** 封禁邮箱不可重新注册。 */
    boolean existsByEmailAndStatus(String email, Integer status);

    /** 管理后台分页列表，按创建时间倒序。 */
    Page<UserAccount> findAllByOrderByCreatedAtDesc(Pageable pageable);

    Page<UserAccount> findByRole(String role, Pageable pageable);

    long countByStatus(Integer status);
}