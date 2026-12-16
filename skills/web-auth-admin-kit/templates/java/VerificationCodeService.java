package com.example.auth;

import com.example.auth.domain.VerificationCode;
import com.example.auth.repo.UserAccountRepository;
import com.example.auth.repo.VerificationCodeRepository;
import com.example.security.TokenService;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.security.SecureRandom;
import java.time.LocalDateTime;
import java.util.Locale;

/**
 * 验证码签发与校验。
 *
 * 三维限流：邮箱 60 秒 1 次、IP 10 分钟 20 次、设备 10 分钟 10 次。
 * 验证码只存哈希，明文只走邮件。
 */
@Service
public class VerificationCodeService {

    private static final SecureRandom RANDOM = new SecureRandom();

    private final VerificationCodeRepository codes;
    private final UserAccountRepository users;
    private final RateLimitService rateLimit;
    private final VerificationSender sender;

    @Value("${app.mail.code-expire-minutes:10}")
    private int expireMinutes;

    public VerificationCodeService(VerificationCodeRepository codes,
                                   UserAccountRepository users,
                                   RateLimitService rateLimit,
                                   VerificationSender sender) {
        this.codes = codes;
        this.users = users;
        this.rateLimit = rateLimit;
        this.sender = sender;
    }

    @Transactional
    public void request(String emailRaw, String purpose, String ip, String deviceHint) {
        String email = emailRaw == null ? "" : emailRaw.trim().toLowerCase(Locale.ROOT);
        String purposeNormalized = purpose == null || purpose.isBlank() ? "REGISTER" : purpose.trim().toUpperCase(Locale.ROOT);

        if (email.isBlank() || !email.contains("@")) {
            throw new AuthService.BizException("请填写有效邮箱");
        }

        // 注册用途：邮箱必须可用；重置用途：不暴露是否存在
        if ("REGISTER".equals(purposeNormalized)) {
            if (users.existsByEmail(email)) throw new AuthService.BizException("该邮箱已注册");
            if (users.existsByEmailAndStatus(email, 0)) {
                throw new AuthService.BizException("该邮箱曾绑定被封禁账号，不能再次注册");
            }
        }

        rateLimit.assertCodeAllowed(codes, email, ip, deviceHint);

        String code = String.valueOf(100000 + RANDOM.nextInt(900000));

        VerificationCode entity = new VerificationCode();
        entity.setEmail(email);
        entity.setPurpose(purposeNormalized);
        entity.setCodeHash(TokenService.sha256(code));
        entity.setExpiresAt(LocalDateTime.now().plusMinutes(expireMinutes));
        entity.setRequestIp(ip);
        entity.setDeviceHint(deviceHint);
        codes.save(entity);

        sender.sendVerificationCode(email, purposeNormalized, code, expireMinutes);
    }
}