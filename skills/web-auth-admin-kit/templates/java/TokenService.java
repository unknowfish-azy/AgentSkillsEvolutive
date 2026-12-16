package com.example.security;

import io.jsonwebtoken.Claims;
import io.jsonwebtoken.JwtException;
import io.jsonwebtoken.Jwts;
import io.jsonwebtoken.security.Keys;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;

import javax.crypto.SecretKey;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.SecureRandom;
import java.time.Instant;
import java.time.temporal.ChronoUnit;
import java.util.Base64;
import java.util.Date;
import java.util.HexFormat;
import java.util.UUID;

/**
 * 令牌服务：短 access（无状态）+ 长 refresh（落库、一次性轮换）。
 *
 * access 带 jti 与 type，登出时可拉黑；refresh 是随机串，只存哈希。
 */
@Service
public class TokenService {

    private static final SecureRandom RANDOM = new SecureRandom();

    @Value("${app.jwt.secret}")
    private String secret;

    @Value("${app.jwt.access-minutes:15}")
    private long accessMinutes;

    @Value("${app.jwt.refresh-days:30}")
    private long refreshDays;

    private SecretKey key() {
        byte[] bytes = secret.getBytes(StandardCharsets.UTF_8);
        if (bytes.length < 32) {
            throw new IllegalStateException("app.jwt.secret 至少 32 字节，当前 " + bytes.length + " 字节");
        }
        return Keys.hmacShaKeyFor(bytes);
    }

    public long accessTtlSeconds() {
        return accessMinutes * 60;
    }

    public long refreshTtlDays() {
        return refreshDays;
    }

    /** 签发 access token。 */
    public String createAccessToken(Long userId, String publicId, String email, String role, boolean mustChangePassword) {
        Instant now = Instant.now();
        return Jwts.builder()
                .id(UUID.randomUUID().toString())          // jti，用于登出拉黑
                .subject(String.valueOf(userId))
                .claim("publicId", publicId)
                .claim("email", email)
                .claim("role", role)
                .claim("mustChange", mustChangePassword)
                .claim("type", "access")
                .issuedAt(Date.from(now))
                .expiration(Date.from(now.plus(accessMinutes, ChronoUnit.MINUTES)))
                .signWith(key())
                .compact();
    }

    /** 解析并校验 access token。失败抛 JwtException。 */
    public Claims parseAccessToken(String token) {
        Claims claims = Jwts.parser()
                .verifyWith(key())
                .build()
                .parseSignedClaims(token)
                .getPayload();
        if (!"access".equals(claims.get("type", String.class))) {
            throw new JwtException("token 类型不正确");
        }
        return claims;
    }

    /** 取 jti，用于登出拉黑。 */
    public String jtiOf(String token) {
        return parseAccessToken(token).getId();
    }

    /** 生成 refresh 明文（只返回一次）。 */
    public String newRefreshToken() {
        byte[] buf = new byte[32];
        RANDOM.nextBytes(buf);
        return Base64.getUrlEncoder().withoutPadding().encodeToString(buf);
    }

    /** SHA-256 十六进制，用于落库与比对。 */
    public static String sha256(String raw) {
        try {
            MessageDigest digest = MessageDigest.getInstance("SHA-256");
            return HexFormat.of().formatHex(digest.digest(raw.getBytes(StandardCharsets.UTF_8)));
        } catch (Exception ex) {
            throw new IllegalStateException("SHA-256 不可用", ex);
        }
    }

    /** 生成 32 字节随机 token，用于密码重置链接。 */
    public String newSecureToken() {
        byte[] buf = new byte[32];
        RANDOM.nextBytes(buf);
        return Base64.getUrlEncoder().withoutPadding().encodeToString(buf);
    }
}