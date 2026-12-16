package com.example.security;

import io.jsonwebtoken.Claims;
import io.jsonwebtoken.JwtException;
import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.core.authority.SimpleGrantedAuthority;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.stereotype.Component;
import org.springframework.web.filter.OncePerRequestFilter;

import java.io.IOException;
import java.util.List;

/**
 * 解析 Authorization: Bearer &lt;token&gt;。
 *
 * 三道检查：签名/过期 → jti 黑名单 → 写入 SecurityContext。
 * 黑名单命中直接 401，不落到 controller。
 */
@Component
public class JwtAuthFilter extends OncePerRequestFilter {

    private final TokenService tokenService;
    private final TokenBlacklistService blacklist;

    public JwtAuthFilter(TokenService tokenService, TokenBlacklistService blacklist) {
        this.tokenService = tokenService;
        this.blacklist = blacklist;
    }

    @Override
    protected void doFilterInternal(HttpServletRequest request, HttpServletResponse response, FilterChain chain)
            throws ServletException, IOException {

        String header = request.getHeader("Authorization");
        if (header == null || !header.startsWith("Bearer ")) {
            chain.doFilter(request, response);
            return;
        }

        String token = header.substring(7).trim();
        try {
            Claims claims = tokenService.parseAccessToken(token);

            if (blacklist.contains(claims.getId())) {
                response.sendError(HttpServletResponse.SC_UNAUTHORIZED, "token 已失效");
                return;
            }

            String role = claims.get("role", String.class);
            boolean mustChange = Boolean.TRUE.equals(claims.get("mustChange", Boolean.class));

            CurrentUser principal = new CurrentUser(
                    Long.valueOf(claims.getSubject()),
                    claims.get("publicId", String.class),
                    claims.get("email", String.class),
                    role,
                    mustChange
            );

            var auth = new UsernamePasswordAuthenticationToken(
                    principal, null,
                    List.of(new SimpleGrantedAuthority(role == null ? "ROLE_USER" : role))
            );
            SecurityContextHolder.getContext().setAuthentication(auth);
            chain.doFilter(request, response);

        } catch (JwtException | IllegalArgumentException ex) {
            SecurityContextHolder.clearContext();
            response.sendError(HttpServletResponse.SC_UNAUTHORIZED, "token 无效或已过期");
        }
    }
}