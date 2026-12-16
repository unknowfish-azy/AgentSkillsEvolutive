package com.example.auth;

import com.example.auth.domain.*;
import com.example.auth.repo.*;
import com.example.security.CurrentUser;
import com.example.security.TokenBlacklistService;
import com.example.security.TokenService;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;
import java.util.Locale;
import java.util.UUID;
import java.util.regex.Pattern;

/**
 * 认证业务。
 *
 * 四条硬规则：
 * 1. 密码只存 BCrypt，永不返回。
 * 2. 登录失败计数落库，达阈值锁定；锁定期间密码正确也拒绝。
 * 3. refresh 一次性轮换；旧 refresh 被重放则吊销整条链。
 * 4. 改密 / 封禁 / 解封 / 撤销管理员，一律 revokeAllForUser。
 */
@Service
public class AuthService {

    private static final Pattern EMAIL = Pattern.compile("^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\\.[A-Za-z]{2,}$");
    private static final int MIN_PASSWORD_LENGTH = 8;

    private final UserAccountRepository users;
    private final RefreshTokenRepository refreshTokens;
    private final VerificationCodeRepository codes;
    private final PasswordResetTokenRepository resetTokens;
    private final PasswordEncoder encoder;
    private final TokenService tokenService;
    private final TokenBlacklistService blacklist;
    private final RateLimitService rateLimit;
    private final VerificationSender sender;

    public AuthService(UserAccountRepository users,
                       RefreshTokenRepository refreshTokens,
                       VerificationCodeRepository codes,
                       PasswordResetTokenRepository resetTokens,
                       PasswordEncoder encoder,
                       TokenService tokenService,
                       TokenBlacklistService blacklist,
                       RateLimitService rateLimit,
                       VerificationSender sender) {
        this.users = users;
        this.refreshTokens = refreshTokens;
        this.codes = codes;
        this.resetTokens = resetTokens;
        this.encoder = encoder;
        this.tokenService = tokenService;
        this.blacklist = blacklist;
        this.rateLimit = rateLimit;
        this.sender = sender;
    }

    // ---------------------------------------------------------------- 注册

    @Transactional
    public TokenPair register(RegisterRequest req) {
        String email = normalizeEmail(req.email());
        validateEmail(email);
        assertPasswordStrong(req.password());

        if (users.existsByEmail(email)) {
            throw new BizException("该邮箱已注册");
        }
        if (users.existsByEmailAndStatus(email, 0)) {
            throw new BizException("该邮箱曾绑定被封禁账号，不能再次注册");
        }

        verifyCode(email, "REGISTER", req.verificationCode());

        UserAccount account = new UserAccount();
        account.setPublicId(generatePublicId());
        account.setEmail(email);
        account.setEmailVerified(true);
        account.setRole(AuthRole.USER.authority());
        account.setStatus(1);
        account.setPasswordHash(encoder.encode(req.password()));
        account.setPasswordChangedAt(LocalDateTime.now());
        account = users.save(account);

        return issueTokens(account);
    }

    // ---------------------------------------------------------------- 登录

    @Transactional
    public TokenPair login(LoginRequest req, String ip, String deviceHint) {
        String accountText = normalize(req.account());
        String email = accountText.toLowerCase(Locale.ROOT);

        // 先过限流，避免密码比对被当成无限次的离线爆破
        rateLimit.assertLoginAllowed(email, ip, deviceHint);

        UserAccount account = users.findByEmail(email)
                .or(() -> users.findByPublicId(accountText))
                .orElse(null);

        // 账号不存在也记录一次失败，避免被用来探测邮箱是否注册
        if (account == null) {
            rateLimit.recordLogin(email, false, ip, deviceHint);
            throw new BadCredentialsException("账号或密码错误");
        }

        if (account.isLocked()) {
            throw new TooManyAttemptsException("账号已临时锁定，请稍后再试");
        }

        if (!encoder.matches(req.password(), account.getPasswordHash())) {
            int fails = (account.getFailedAttempts() == null ? 0 : account.getFailedAttempts()) + 1;
            account.setFailedAttempts(fails);
            if (fails >= RateLimitService.ACCOUNT_MAX_FAILURES) {
                account.setLockedUntil(LocalDateTime.now().plusMinutes(RateLimitService.ACCOUNT_WINDOW_MINUTES));
            }
            users.save(account);
            rateLimit.recordLogin(email, false, ip, deviceHint);
            throw new BadCredentialsException("账号或密码错误");
        }

        if (!account.isActive()) {
            String reason = account.getBanReason() == null ? "存在违规记录" : account.getBanReason();
            throw new AccountBlockedException("账号已被封禁：" + reason);
        }

        // 成功：清零计数、记录登录时间
        account.setFailedAttempts(0);
        account.setLockedUntil(null);
        account.setLastLoginAt(LocalDateTime.now());
        if (account.getPublicId() == null || account.getPublicId().isBlank()) {
            account.setPublicId(generatePublicId());
        }
        users.save(account);
        rateLimit.recordLogin(email, true, ip, deviceHint);

        return issueTokens(account);
    }

    // ---------------------------------------------------------------- 刷新

    /**
     * 刷新令牌：一次性轮换 + 重放检测。
     *
     * 如果收到的 refresh 已经被吊销，说明它被重放过（正常客户端不会用旧令牌），
     * 直接吊销整条轮换链，强制重新登录。
     */
    @Transactional
    public TokenPair refresh(String refreshPlain, String ip, String deviceHint) {
        if (refreshPlain == null || refreshPlain.isBlank()) {
            throw new BadCredentialsException("缺少 refresh token");
        }
        String hash = TokenService.sha256(refreshPlain);
        RefreshToken stored = refreshTokens.findByTokenHash(hash)
                .orElseThrow(() -> new BadCredentialsException("refresh token 无效"));

        if (stored.isRevoked()) {
            refreshTokens.revokeFamily(stored.getFamilyId(), LocalDateTime.now());
            throw new TokenReplayException("refresh token 已被使用，请重新登录");
        }
        if (stored.isExpired()) {
            throw new BadCredentialsException("refresh token 已过期，请重新登录");
        }

        UserAccount account = users.findById(stored.getUserId())
                .orElseThrow(() -> new BadCredentialsException("账号不存在"));
        if (!account.isActive()) {
            refreshTokens.revokeAll(account.getId(), LocalDateTime.now(), "ACCOUNT_BLOCKED");
            throw new AccountBlockedException("账号已被封禁");
        }

        // 轮换：旧记录标记为已替换
        stored.setRevokedAt(LocalDateTime.now());
        stored.setRevokedReason("ROTATED");
        refreshTokens.save(stored);

        String nextPlain = tokenService.newRefreshToken();
        RefreshToken next = new RefreshToken();
        next.setUserId(account.getId());
        next.setTokenHash(TokenService.sha256(nextPlain));
        next.setFamilyId(stored.getFamilyId());
        next.setExpiresAt(LocalDateTime.now().plusDays(tokenService.refreshTtlDays()));
        next.setIp(ip);
        next.setUserAgent(deviceHint);
        next = refreshTokens.save(next);

        stored.setReplacedBy(next.getId());
        refreshTokens.save(stored);

        String access = tokenService.createAccessToken(
                account.getId(), account.getPublicId(), account.getEmail(),
                account.getRole(), Boolean.TRUE.equals(account.getMustChangePassword()));

        return new TokenPair(access, nextPlain, tokenService.accessTtlSeconds(), account);
    }

    // ---------------------------------------------------------------- 登出

    @Transactional
    public void logout(String refreshPlain, String accessToken) {
        if (refreshPlain != null && !refreshPlain.isBlank()) {
            refreshTokens.findByTokenHash(TokenService.sha256(refreshPlain)).ifPresent(token -> {
                token.setRevokedAt(LocalDateTime.now());
                token.setRevokedReason("LOGOUT");
                refreshTokens.save(token);
            });
        }
        if (accessToken != null && !accessToken.isBlank()) {
            try {
                var claims = tokenService.parseAccessToken(accessToken);
                blacklist.revoke(claims.getId(), claims.getExpiration().toInstant());
            } catch (Exception ignored) {
                // token 本身已无效，无需拉黑
            }
        }
    }

    // ---------------------------------------------------------------- 密码找回

    @Transactional
    public void forgotPassword(String emailRaw, String ip) {
        // 统一响应，不暴露邮箱是否注册
        String email = normalizeEmail(emailRaw);
        UserAccount account = users.findByEmail(email).orElse(null);
        if (account == null || !account.isActive()) {
            return;
        }

        // 同一用户 10 分钟内只能申请一次
        long recent = resetTokens.countByUserIdAndCreatedAtAfter(account.getId(), LocalDateTime.now().minusMinutes(10));
        if (recent > 0) {
            return;
        }

        resetTokens.invalidateAll(account.getId(), LocalDateTime.now());

        String plain = tokenService.newSecureToken();
        PasswordResetToken token = new PasswordResetToken();
        token.setUserId(account.getId());
        token.setTokenHash(TokenService.sha256(plain));
        token.setExpiresAt(LocalDateTime.now().plusMinutes(30));
        token.setRequestIp(ip);
        resetTokens.save(token);

        sender.sendPasswordReset(email, plain, 30);
    }

    @Transactional
    public void resetPassword(String plainToken, String newPassword) {
        if (plainToken == null || plainToken.isBlank()) {
            throw new BizException("重置链接无效");
        }
        assertPasswordStrong(newPassword);

        PasswordResetToken token = resetTokens.findByTokenHash(TokenService.sha256(plainToken))
                .orElseThrow(() -> new BizException("重置链接无效或已过期"));
        if (!token.isUsable()) {
            throw new BizException("重置链接无效或已过期");
        }

        UserAccount account = users.findById(token.getUserId())
                .orElseThrow(() -> new BizException("账号不存在"));

        account.setPasswordHash(encoder.encode(newPassword));
        account.setPasswordChangedAt(LocalDateTime.now());
        account.setMustChangePassword(false);
        account.setFailedAttempts(0);
        account.setLockedUntil(null);
        users.save(account);

        token.setUsedAt(LocalDateTime.now());
        resetTokens.save(token);

        // 改密后全端下线
        revokeAllForUser(account.getId(), "PASSWORD_RESET");
    }

    @Transactional
    public void changePassword(Long userId, String oldPassword, String newPassword) {
        UserAccount account = users.findById(userId).orElseThrow(() -> new BizException("账号不存在"));
        if (!encoder.matches(oldPassword, account.getPasswordHash())) {
            throw new BadCredentialsException("原密码不正确");
        }
        assertPasswordStrong(newPassword);
        if (encoder.matches(newPassword, account.getPasswordHash())) {
            throw new BizException("新密码不能与旧密码相同");
        }

        account.setPasswordHash(encoder.encode(newPassword));
        account.setPasswordChangedAt(LocalDateTime.now());
        account.setMustChangePassword(false);
        users.save(account);

        revokeAllForUser(userId, "PASSWORD_CHANGED");
    }

    // ---------------------------------------------------------------- 工具

    /** 封禁 / 解封 / 撤销管理员时调用，让该用户所有 refresh 失效。 */
    @Transactional
    public int revokeAllForUser(Long userId, String reason) {
        return refreshTokens.revokeAll(userId, LocalDateTime.now(), reason);
    }

    private TokenPair issueTokens(UserAccount account) {
        String access = tokenService.createAccessToken(
                account.getId(), account.getPublicId(), account.getEmail(),
                account.getRole(), Boolean.TRUE.equals(account.getMustChangePassword()));

        String plain = tokenService.newRefreshToken();
        RefreshToken token = new RefreshToken();
        token.setUserId(account.getId());
        token.setTokenHash(TokenService.sha256(plain));
        token.setFamilyId(UUID.randomUUID().toString());
        token.setExpiresAt(LocalDateTime.now().plusDays(tokenService.refreshTtlDays()));
        refreshTokens.save(token);

        return new TokenPair(access, plain, tokenService.accessTtlSeconds(), account);
    }

    private void verifyCode(String email, String purpose, String code) {
        VerificationCode stored = codes.findFirstByEmailAndPurposeAndUsedAtIsNullOrderByIdDesc(email, purpose)
                .orElseThrow(() -> new BizException("请先获取邮箱验证码"));

        if (stored.isUsed()) throw new BizException("验证码已使用，请重新获取");
        if (stored.isExpired()) throw new BizException("验证码已过期，请重新获取");
        if (stored.isExhausted()) throw new BizException("验证码错误次数过多，请重新获取");

        if (!stored.getCodeHash().equals(TokenService.sha256(code == null ? "" : code.trim()))) {
            stored.setAttemptCount((stored.getAttemptCount() == null ? 0 : stored.getAttemptCount()) + 1);
            codes.save(stored);
            throw new BizException("验证码错误");
        }

        stored.setUsedAt(LocalDateTime.now());
        codes.save(stored);
    }

    private String generatePublicId() {
        for (int i = 0; i < 200; i++) {
            String candidate = String.valueOf(100000 + (int) (Math.random() * 900000));
            if (!users.findByPublicId(candidate).isPresent()) return candidate;
        }
        throw new BizException("生成用户 ID 失败，请重试");
    }

    private String normalize(String s) {
        return s == null ? "" : s.trim();
    }

    private String normalizeEmail(String s) {
        return s == null ? "" : s.trim().toLowerCase(Locale.ROOT);
    }

    private void validateEmail(String email) {
        if (!EMAIL.matcher(email).matches()) {
            throw new BizException("邮箱格式不正确");
        }
    }

    /** 密码强度：至少 8 位，不能是纯数字或纯字母。 */
    private void assertPasswordStrong(String password) {
        if (password == null || password.length() < MIN_PASSWORD_LENGTH) {
            throw new BizException("密码至少 " + MIN_PASSWORD_LENGTH + " 位");
        }
        boolean digit = password.chars().anyMatch(Character::isDigit);
        boolean letter = password.chars().anyMatch(Character::isLetter);
        if (!digit || !letter) {
            throw new BizException("密码必须同时包含字母和数字");
        }
    }

    // ---------------------------------------------------------------- DTO

    public record RegisterRequest(String email, String password, String nickname, String verificationCode) {}
    public record LoginRequest(String account, String password) {}

    public record TokenPair(String accessToken, String refreshToken, long expiresInSeconds, UserAccount account) {
        public String role() { return account.getRole(); }
        public String publicId() { return account.getPublicId(); }
        public String email() { return account.getEmail(); }
        public boolean mustChangePassword() { return Boolean.TRUE.equals(account.getMustChangePassword()); }
    }

    // ---------------------------------------------------------------- 异常

    public static class BizException extends RuntimeException {
        public BizException(String message) { super(message); }
    }

    public static class BadCredentialsException extends RuntimeException {
        public BadCredentialsException(String message) { super(message); }
    }

    public static class TooManyAttemptsException extends RuntimeException {
        public TooManyAttemptsException(String message) { super(message); }
    }

    public static class AccountBlockedException extends RuntimeException {
        public AccountBlockedException(String message) { super(message); }
    }

    public static class TokenReplayException extends RuntimeException {
        public TokenReplayException(String message) { super(message); }
    }
}