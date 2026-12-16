package com.example.admin;

import com.example.auth.domain.AuthRole;
import com.example.auth.domain.UserAccount;
import com.example.auth.repo.UserAccountRepository;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.boot.context.event.ApplicationReadyEvent;
import org.springframework.context.event.EventListener;
import org.springframework.core.env.Environment;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Component;

import java.time.LocalDateTime;
import java.util.List;
import java.util.Locale;
import java.util.Set;

/**
 * 初始超管引导。
 *
 * 三条铁律：
 * 1. 账号密码只从环境变量读，代码里不留默认值。
 * 2. 弱口令直接拒绝启动，而不是「带默认值继续跑」。
 * 3. 已存在则只校正角色，不覆盖密码（避免每次重启把管理员密码重置）。
 */
@Component
public class AdminBootstrap {

    private static final Logger log = LoggerFactory.getLogger(AdminBootstrap.class);

    private static final Set<String> WEAK = Set.of(
            "admin", "admin123", "admin1234", "admin123456", "123456", "12345678",
            "password", "password123", "qwerty123", "letmein", "root1234", "abc12345"
    );

    private final UserAccountRepository users;
    private final PasswordEncoder encoder;
    private final Environment env;

    public AdminBootstrap(UserAccountRepository users, PasswordEncoder encoder, Environment env) {
        this.users = users;
        this.encoder = encoder;
        this.env = env;
    }

    @EventListener(ApplicationReadyEvent.class)
    public void bootstrap() {
        String email = env.getProperty("ADMIN_EMAIL", "").trim().toLowerCase(Locale.ROOT);
        String password = env.getProperty("ADMIN_PASSWORD", "");

        if (email.isBlank() || password.isBlank()) {
            throw new IllegalStateException("""
                    缺少初始管理员配置，拒绝启动。
                    请设置环境变量：
                      ADMIN_EMAIL    初始超管邮箱
                      ADMIN_PASSWORD 初始超管密码（≥12 位，含字母与数字，不能是常见弱口令）
                    """);
        }

        validatePassword(password, email);

        users.findByEmail(email).ifPresentOrElse(
                existing -> {
                    if (!existing.isSuperAdmin()) {
                        existing.setRole(AuthRole.SUPER_ADMIN.authority());
                        existing.setStatus(1);
                        users.save(existing);
                        log.info("已将 {} 校正为 SUPER_ADMIN", email);
                    }
                },
                () -> {
                    UserAccount admin = new UserAccount();
                    admin.setEmail(email);
                    admin.setPasswordHash(encoder.encode(password));
                    admin.setRole(AuthRole.SUPER_ADMIN.authority());
                    admin.setStatus(1);
                    admin.setEmailVerified(true);
                    admin.setMustChangePassword(true);   // 首次登录强制改密
                    admin.setPasswordChangedAt(LocalDateTime.now());
                    users.save(admin);
                    log.info("已创建初始超管 {}，首次登录后必须改密", email);
                }
        );
    }

    private void validatePassword(String password, String email) {
        if (password.length() < 12) {
            throw new IllegalStateException("ADMIN_PASSWORD 至少 12 位，当前 " + password.length() + " 位");
        }
        boolean digit = password.chars().anyMatch(Character::isDigit);
        boolean letter = password.chars().anyMatch(Character::isLetter);
        if (!digit || !letter) {
            throw new IllegalStateException("ADMIN_PASSWORD 必须同时包含字母和数字");
        }
        String lower = password.toLowerCase(Locale.ROOT);
        if (WEAK.contains(lower)) {
            throw new IllegalStateException("ADMIN_PASSWORD 属于常见弱口令，请更换");
        }
        if (lower.contains(email.substring(0, Math.min(5, email.length()))) || lower.contains("admin")) {
            throw new IllegalStateException("ADMIN_PASSWORD 不能包含邮箱前缀或 admin 字样");
        }
        if (password.chars().distinct().count() < 6) {
            throw new IllegalStateException("ADMIN_PASSWORD 字符种类过少，请增加复杂度");
        }
    }
}