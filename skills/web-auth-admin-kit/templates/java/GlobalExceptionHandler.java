package com.example.common;

import com.example.auth.AuthService;
import com.example.auth.RateLimitService;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.web.bind.MethodArgumentNotValidException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;

import java.time.LocalDateTime;
import java.util.Map;

/**
 * 统一异常响应。
 *
 * 原则：
 * - 4xx 给明确原因，5xx 只给「服务异常」+ traceId。
 * - 认证相关异常映射到 401/403/429，前端才能正确跳转。
 * - 不把堆栈、SQL、内部类名返回给客户端。
 */
@RestControllerAdvice
public class GlobalExceptionHandler {

    private static final Logger log = LoggerFactory.getLogger(GlobalExceptionHandler.class);

    @ExceptionHandler(AuthService.BadCredentialsException.class)
    public ResponseEntity<Map<String, Object>> badCredentials(AuthService.BadCredentialsException ex) {
        return body(HttpStatus.UNAUTHORIZED, "BAD_CREDENTIALS", ex.getMessage());
    }

    @ExceptionHandler(AuthService.TooManyAttemptsException.class)
    public ResponseEntity<Map<String, Object>> tooMany(AuthService.TooManyAttemptsException ex) {
        return body(HttpStatus.TOO_MANY_REQUESTS, "TOO_MANY_ATTEMPTS", ex.getMessage());
    }

    @ExceptionHandler(AuthService.AccountBlockedException.class)
    public ResponseEntity<Map<String, Object>> blocked(AuthService.AccountBlockedException ex) {
        return body(HttpStatus.FORBIDDEN, "ACCOUNT_BLOCKED", ex.getMessage());
    }

    @ExceptionHandler(AuthService.TokenReplayException.class)
    public ResponseEntity<Map<String, Object>> replay(AuthService.TokenReplayException ex) {
        return body(HttpStatus.UNAUTHORIZED, "TOKEN_REPLAY", ex.getMessage());
    }

    @ExceptionHandler(AuthService.BizException.class)
    public ResponseEntity<Map<String, Object>> biz(AuthService.BizException ex) {
        return body(HttpStatus.BAD_REQUEST, "BAD_REQUEST", ex.getMessage());
    }

    @ExceptionHandler(RateLimitService.TooManyAttemptsException.class)
    public ResponseEntity<Map<String, Object>> rate(RateLimitService.TooManyAttemptsException ex) {
        return body(HttpStatus.TOO_MANY_REQUESTS, "TOO_MANY_ATTEMPTS", ex.getMessage());
    }

    @ExceptionHandler(AccessDeniedException.class)
    public ResponseEntity<Map<String, Object>> denied(AccessDeniedException ex) {
        return body(HttpStatus.FORBIDDEN, "FORBIDDEN", "无权访问该资源");
    }

    @ExceptionHandler(MethodArgumentNotValidException.class)
    public ResponseEntity<Map<String, Object>> invalid(MethodArgumentNotValidException ex) {
        String message = ex.getBindingResult().getFieldErrors().stream()
                .findFirst()
                .map(e -> e.getField() + " " + e.getDefaultMessage())
                .orElse("参数不合法");
        return body(HttpStatus.BAD_REQUEST, "VALIDATION_FAILED", message);
    }

    @ExceptionHandler(Exception.class)
    public ResponseEntity<Map<String, Object>> unknown(Exception ex) {
        String traceId = java.util.UUID.randomUUID().toString().substring(0, 8);
        log.error("未处理异常 traceId={}", traceId, ex);
        return body(HttpStatus.INTERNAL_SERVER_ERROR, "INTERNAL_ERROR", "服务异常，请携带 traceId 联系管理员：" + traceId);
    }

    private ResponseEntity<Map<String, Object>> body(HttpStatus status, String code, String message) {
        return ResponseEntity.status(status).body(Map.of(
                "timestamp", LocalDateTime.now().toString(),
                "code", code,
                "message", message == null ? status.getReasonPhrase() : message
        ));
    }
}