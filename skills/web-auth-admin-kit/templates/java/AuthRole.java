package com.example.auth.domain;

/**
 * 三级角色。存库用 ROLE_ 前缀，配合 hasRole('ADMIN') 使用。
 *
 * 不要在同一张表里混用 "ADMIN" 与 "ROLE_ADMIN"，否则 hasRole 永远匹配不上。
 */
public enum AuthRole {
    USER,
    ADMIN,
    SUPER_ADMIN;

    public String authority() {
        return "ROLE_" + name();
    }

    public static AuthRole fromAuthority(String authority) {
        if (authority == null) return USER;
        String raw = authority.startsWith("ROLE_") ? authority.substring(5) : authority;
        for (AuthRole r : values()) {
            if (r.name().equalsIgnoreCase(raw)) return r;
        }
        return USER;
    }

    /** 角色等级，用于「不能封禁同级或更高级」这类业务保护。 */
    public int rank() {
        return switch (this) {
            case USER -> 0;
            case ADMIN -> 1;
            case SUPER_ADMIN -> 2;
        };
    }
}