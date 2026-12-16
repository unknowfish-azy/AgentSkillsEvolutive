package com.example.auth;

/**
 * 验证码 / 重置邮件的发送口。
 *
 * 实现可以是 SMTP、阿里云邮件推送、企业微信机器人；
 * 本地开发给一个「只打日志」的实现，不要为了省事把验证码返回给前端。
 */
public interface VerificationSender {

    void sendVerificationCode(String email, String purpose, String code, int expireMinutes);

    void sendPasswordReset(String email, String plainToken, int expireMinutes);
}