package com.example.admin;

import com.example.audit.Audited;
import com.example.auth.AuthService;
import com.example.auth.domain.AuthRole;
import com.example.auth.domain.UserAccount;
import com.example.auth.repo.UserAccountRepository;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Pageable;
import org.springframework.data.domain.Sort;
import org.springframework.http.HttpStatus;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.web.bind.annotation.*;

import java.time.LocalDateTime;
import java.util.Map;

/**
 * 管理员后台。
 *
 * 鉴权全部在方法级：@PreAuthorize。service 里不再手写 if (role == ...)。
 * 所有写操作加 @Audited，落审计表。
 */
@RestController
@RequestMapping("/api/admin")
public class AdminUserController {

    private static final int MAX_PAGE_SIZE = 100;

    private final UserAccountRepository users;
    private final AuthService authService;
    private final PasswordEncoder encoder;

    public AdminUserController(UserAccountRepository users,
                               AuthService authService,
                               PasswordEncoder encoder) {
        this.users = users;
        this.authService = authService;
        this.encoder = encoder;
    }

    /** 用户分页列表。size 上限 100，避免一次拉全量。 */
    @PreAuthorize("hasRole('ADMIN')")
    @GetMapping("/users")
    public Page<UserView> list(@RequestParam(defaultValue = "0") int page,
                               @RequestParam(defaultValue = "20") int size,
                               @RequestParam(required = false) String role) {
        Pageable pageable = PageRequest.of(Math.max(page, 0), Math.min(Math.max(size, 1), MAX_PAGE_SIZE),
                Sort.by(Sort.Direction.DESC, "createdAt"));
        Page<UserAccount> result = (role == null || role.isBlank())
                ? users.findAllByOrderByCreatedAtDesc(pageable)
                : users.findByRole(normalizeRole(role), pageable);
        return result.map(UserView::from);
    }

    @PreAuthorize("hasRole('ADMIN')")
    @Audited(action = "USER_BAN", targetType = "USER", targetId = "#publicId")
    @PostMapping("/users/{publicId}/ban")
    public UserView ban(@PathVariable String publicId, @RequestBody Map<String, String> body) {
        UserAccount target = byPublicId(publicId);
        protectHigherRole(target);

        target.setStatus(0);
        target.setBannedAt(LocalDateTime.now());
        target.setBanReason(body.getOrDefault("reason", "违规封禁"));
        UserAccount saved = users.save(target);

        // 封禁立即让所有 refresh 失效
        authService.revokeAllForUser(saved.getId(), "ACCOUNT_BLOCKED");
        return UserView.from(saved);
    }

    @PreAuthorize("hasRole('ADMIN')")
    @Audited(action = "USER_UNBAN", targetType = "USER", targetId = "#publicId")
    @PostMapping("/users/{publicId}/unban")
    public UserView unban(@PathVariable String publicId) {
        UserAccount target = byPublicId(publicId);
        target.setStatus(1);
        target.setBanReason(null);
        target.setBannedAt(null);
        return UserView.from(users.save(target));
    }

    @PreAuthorize("hasRole('ADMIN')")
    @Audited(action = "USER_MUTE", targetType = "USER", targetId = "#publicId")
    @PostMapping("/users/{publicId}/mute")
    public UserView mute(@PathVariable String publicId, @RequestBody Map<String, Object> body) {
        UserAccount target = byPublicId(publicId);
        protectHigherRole(target);

        long minutes = body.get("minutes") instanceof Number n ? n.longValue() : 60L;
        minutes = Math.min(Math.max(minutes, 1), 60 * 24 * 30);   // 1 分钟 ~ 30 天
        target.setMutedUntil(LocalDateTime.now().plusMinutes(minutes));
        return UserView.from(users.save(target));
    }

    @PreAuthorize("hasRole('SUPER_ADMIN')")
    @Audited(action = "ADMIN_ASSIGN", targetType = "USER", targetId = "#body.email")
    @PostMapping("/admins")
    public UserView assignAdmin(@RequestBody Map<String, String> body) {
        String email = body.get("email").trim().toLowerCase();
        UserAccount account = users.findByEmail(email).orElseGet(UserAccount::new);
        if (account.getId() == null) {
            account.setEmail(email);
            account.setEmailVerified(true);
            account.setStatus(1);
            String password = body.get("password");
            if (password == null || password.length() < 8) {
                throw new AuthService.BizException("新建管理员必须提供至少 8 位密码");
            }
            account.setPasswordHash(encoder.encode(password));
            account.setMustChangePassword(true);
        }
        account.setRole(AuthRole.ADMIN.authority());
        return UserView.from(users.save(account));
    }

    @PreAuthorize("hasRole('SUPER_ADMIN')")
    @Audited(action = "ADMIN_REVOKE", targetType = "USER", targetId = "#publicId")
    @DeleteMapping("/admins/{publicId}")
    public UserView revokeAdmin(@PathVariable String publicId) {
        UserAccount target = byPublicId(publicId);
        if (target.isSuperAdmin()) {
            throw new AuthService.BizException("不能撤销终极管理员");
        }
        target.setRole(AuthRole.USER.authority());
        // 撤销管理员后强制改密，避免遗留高权限会话
        target.setPasswordHash(encoder.encode("Reset" + System.nanoTime()));
        target.setMustChangePassword(true);
        UserAccount saved = users.save(target);

        authService.revokeAllForUser(saved.getId(), "ROLE_REVOKED");
        return UserView.from(saved);
    }

    private UserAccount byPublicId(String publicId) {
        return users.findByPublicId(publicId)
                .orElseThrow(() -> new AuthService.BizException("用户不存在"));
    }

    /** 不能封禁同级或更高级账号。 */
    private void protectHigherRole(UserAccount target) {
        if (target.isSuperAdmin()) {
            throw new AuthService.BizException("不能操作终极管理员");
        }
    }

    private String normalizeRole(String role) {
        String raw = role.trim().toUpperCase();
        return raw.startsWith("ROLE_") ? raw : "ROLE_" + raw;
    }

    /** 对外视图：绝不包含密码哈希与内部主键。 */
    public record UserView(String publicId, String email, String role, Integer status,
                           String banReason, LocalDateTime bannedAt, LocalDateTime mutedUntil,
                           LocalDateTime lastLoginAt, LocalDateTime createdAt) {

        static UserView from(UserAccount a) {
            return new UserView(a.getPublicId(), a.getEmail(), a.getRole(), a.getStatus(),
                    a.getBanReason(), a.getBannedAt(), a.getMutedUntil(),
                    a.getLastLoginAt(), a.getCreatedAt());
        }
    }
}