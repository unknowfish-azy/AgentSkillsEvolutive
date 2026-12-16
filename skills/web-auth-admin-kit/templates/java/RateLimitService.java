package com.example.auth;

import com.example.auth.domain.LoginAttempt;
import com.example.auth.repo.LoginAttemptRepository;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;

/**
 * 登录与验证码的三维限流。
 *
 * 计数全部落库，多实例共享；不依赖本地内存，避免水平扩展后失效。
 * 阈值走配置，不同环境可调。
 */
@Service
public class RateLimitService {

    /** 账号维度：5 次失败 / 15 分钟。 */
    public static final int ACCOUNT_MAX_FAILURES = 5;
    public static final int ACCOUNT_WINDOW_MINUTES = 15;

    /** IP 维度：30 次失败 / 10 分钟。 */
    public static final int IP_MAX_FAILURES = 30;
    public static final int IP_WINDOW_MINUTES = 10;

    /** 设备维度：10 次失败 / 10 分钟。 */
    public static final int DEVICE_MAX_FAILURES = 10;
    public static final int DEVICE_WINDOW_MINUTES = 10;

    /** 验证码维度。 */
    public static final int CODE_PER_EMAIL_PER_MINUTE = 1;
    public static final int CODE_PER_IP_PER_10_MIN = 20;
    public static final int CODE_PER_DEVICE_PER_10_MIN = 10;

    private final LoginAttemptRepository attempts;

    public RateLimitService(LoginAttemptRepository attempts) {
        this.attempts = attempts;
    }

    /** 账号是否被锁定（失败次数达阈值且窗口内）。 */
    public boolean isAccountBlocked(String email) {
        long failures = attempts.countByIdentifierTypeAndIdentifierAndCreatedAtAfterAndSuccessFalse(
                "EMAIL", email, LocalDateTime.now().minusMinutes(ACCOUNT_WINDOW_MINUTES));
        return failures >= ACCOUNT_MAX_FAILURES;
    }

    /** IP 是否被限制。 */
    public boolean isIpBlocked(String ip) {
        if (ip == null || ip.isBlank()) return false;
        long failures = attempts.countByIdentifierTypeAndIdentifierAndCreatedAtAfterAndSuccessFalse(
                "IP", ip, LocalDateTime.now().minusMinutes(IP_WINDOW_MINUTES));
        return failures >= IP_MAX_FAILURES;
    }

    /** 设备是否被限制。 */
    public boolean isDeviceBlocked(String deviceHint) {
        if (deviceHint == null || deviceHint.isBlank()) return false;
        long failures = attempts.countByIdentifierTypeAndIdentifierAndCreatedAtAfterAndSuccessFalse(
                "DEVICE", deviceHint, LocalDateTime.now().minusMinutes(DEVICE_WINDOW_MINUTES));
        return failures >= DEVICE_MAX_FAILURES;
    }

    /** 登录前统一检查，任一维度命中就拒绝。 */
    public void assertLoginAllowed(String email, String ip, String deviceHint) {
        if (isAccountBlocked(email)) {
            throw new TooManyAttemptsException("账号已临时锁定，请 " + ACCOUNT_WINDOW_MINUTES + " 分钟后再试");
        }
        if (isIpBlocked(ip)) {
            throw new TooManyAttemptsException("当前网络尝试过于频繁，请稍后再试");
        }
        if (isDeviceBlocked(deviceHint)) {
            throw new TooManyAttemptsException("当前设备尝试过于频繁，请稍后再试");
        }
    }

    /** 记录一次登录尝试。 */
    @Transactional
    public void recordLogin(String email, boolean success, String ip, String deviceHint) {
        if (email != null && !email.isBlank()) {
            save("EMAIL", email, success, ip, deviceHint);
        }
        if (ip != null && !ip.isBlank()) {
            save("IP", ip, success, ip, deviceHint);
        }
        if (deviceHint != null && !deviceHint.isBlank()) {
            save("DEVICE", deviceHint, success, ip, deviceHint);
        }
    }

    private void save(String type, String identifier, boolean success, String ip, String deviceHint) {
        LoginAttempt attempt = new LoginAttempt();
        attempt.setIdentifierType(type);
        attempt.setIdentifier(identifier);
        attempt.setSuccess(success);
        attempt.setIp(ip);
        attempt.setUserAgent(deviceHint);
        attempts.save(attempt);
    }

    /** 验证码三维限流：邮箱 / IP / 设备。 */
    public void assertCodeAllowed(com.example.auth.repo.VerificationCodeRepository codes,
                                  String email, String ip, String deviceHint) {
        LocalDateTime minuteAgo = LocalDateTime.now().minusMinutes(1);
        if (codes.countByEmailAndCreatedAtAfter(email, minuteAgo) >= CODE_PER_EMAIL_PER_MINUTE) {
            throw new TooManyAttemptsException("验证码发送过于频繁，请 1 分钟后再试");
        }
        if (ip != null && !ip.isBlank()) {
            long ipCount = codes.countByRequestIpAndCreatedAtAfter(ip, LocalDateTime.now().minusMinutes(10));
            if (ipCount >= CODE_PER_IP_PER_10_MIN) {
                throw new TooManyAttemptsException("当前网络请求过多，请稍后再试");
            }
        }
        if (deviceHint != null && !deviceHint.isBlank()) {
            long deviceCount = codes.countByDeviceHintAndCreatedAtAfter(deviceHint, LocalDateTime.now().minusMinutes(10));
            if (deviceCount >= CODE_PER_DEVICE_PER_10_MIN) {
                throw new TooManyAttemptsException("当前设备请求过多，请稍后再试");
            }
        }
    }

    /** 业务异常：请求过于频繁 / 已锁定，HTTP 429。 */
    public static class TooManyAttemptsException extends RuntimeException {
        public TooManyAttemptsException(String message) {
            super(message);
        }
    }
}