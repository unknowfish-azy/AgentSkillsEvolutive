package com.example.security;

/**
 * 当前登录人。由 JwtAuthFilter 写入 SecurityContext，业务层只读。
 *
 * 不要从请求参数里取 userId —— 那是越权漏洞的常见来源。
 */
public record CurrentUser(Long userId, String publicId, String email, String role, boolean mustChangePassword) {

    public static CurrentUser get() {
        var auth = org.springframework.security.core.context.SecurityContextHolder
                .getContext().getAuthentication();
        if (auth == null || !(auth.getPrincipal() instanceof CurrentUser user)) return null;
        return user;
    }

    public static CurrentUser require() {
        CurrentUser user = get();
        if (user == null) {
            throw new IllegalStateException("当前请求未认证");
        }
        return user;
    }

    public boolean isAdmin() {
        return "ROLE_ADMIN".equals(role) || "ROLE_SUPER_ADMIN".equals(role);
    }

    public boolean isSuperAdmin() {
        return "ROLE_SUPER_ADMIN".equals(role);
    }
}