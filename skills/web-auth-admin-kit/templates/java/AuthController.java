package com.example.auth;

import com.example.security.CurrentUser;
import jakarta.servlet.http.HttpServletRequest;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.Map;

/**
 * 认证入口。全部公开，但每个写操作都有对应的限流与校验。
 *
 * 响应不返回任何密码字段；令牌成对返回，前端存内存 + httpOnly cookie 二选一。
 */
@RestController
@RequestMapping("/api/auth")
public class AuthController {

    private final AuthService authService;
    private final VerificationCodeService codeService;

    public AuthController(AuthService authService, VerificationCodeService codeService) {
        this.authService = authService;
        this.codeService = codeService;
    }

    @PostMapping("/verification-code")
    public ResponseEntity<Map<String, Object>> requestCode(@RequestBody Map<String, String> body,
                                                           HttpServletRequest request) {
        codeService.request(body.get("email"), body.get("purpose"), clientIp(request), deviceHint(request));
        return ResponseEntity.ok(Map.of("message", "如果该邮箱可用，验证码已发送"));
    }

    @PostMapping("/register")
    public ResponseEntity<?> register(@RequestBody AuthService.RegisterRequest req,
                                      HttpServletRequest request) {
        AuthService.TokenPair pair = authService.register(req);
        return ResponseEntity.status(HttpStatus.CREATED).body(view(pair));
    }

    @PostMapping("/login")
    public ResponseEntity<?> login(@RequestBody AuthService.LoginRequest req,
                                   HttpServletRequest request) {
        AuthService.TokenPair pair = authService.login(req.account(), req.password(),
                clientIp(request), deviceHint(request));
        return ResponseEntity.ok(view(pair));
    }

    @PostMapping("/refresh")
    public ResponseEntity<?> refresh(@RequestBody Map<String, String> body,
                                     HttpServletRequest request) {
        AuthService.TokenPair pair = authService.refresh(body.get("refreshToken"),
                clientIp(request), deviceHint(request));
        return ResponseEntity.ok(view(pair));
    }

    @PostMapping("/logout")
    public ResponseEntity<Map<String, String>> logout(@RequestBody Map<String, String> body,
                                                      @RequestHeader(value = "Authorization", required = false) String header) {
        String access = header != null && header.startsWith("Bearer ") ? header.substring(7) : null;
        authService.logout(body.get("refreshToken"), access);
        return ResponseEntity.ok(Map.of("message", "已登出"));
    }

    @PostMapping("/password/forgot")
    public ResponseEntity<Map<String, String>> forgot(@RequestBody Map<String, String> body,
                                                      HttpServletRequest request) {
        authService.forgotPassword(body.get("email"), clientIp(request));
        // 统一响应，不暴露邮箱是否存在
        return ResponseEntity.ok(Map.of("message", "如果该邮箱已注册，重置邮件已发送"));
    }

    @PostMapping("/password/reset")
    public ResponseEntity<Map<String, String>> reset(@RequestBody Map<String, String> body) {
        authService.resetPassword(body.get("token"), body.get("newPassword"));
        return ResponseEntity.ok(Map.of("message", "密码已重置，请使用新密码登录"));
    }

    @PostMapping("/password/change")
    public ResponseEntity<Map<String, String>> change(@RequestBody Map<String, String> body) {
        CurrentUser user = CurrentUser.require();
        authService.changePassword(user.userId(), body.get("oldPassword"), body.get("newPassword"));
        return ResponseEntity.ok(Map.of("message", "密码已修改，请重新登录"));
    }

    @GetMapping("/me")
    public ResponseEntity<Map<String, Object>> me() {
        CurrentUser user = CurrentUser.require();
        return ResponseEntity.ok(Map.of(
                "userId", user.userId(),
                "publicId", user.publicId() == null ? "" : user.publicId(),
                "email", user.email() == null ? "" : user.email(),
                "role", user.role(),
                "mustChangePassword", user.mustChangePassword()
        ));
    }

    private Map<String, Object> view(AuthService.TokenPair pair) {
        return Map.of(
                "accessToken", pair.accessToken(),
                "refreshToken", pair.refreshToken(),
                "expiresInSeconds", pair.expiresInSeconds(),
                "userId", pair.account().getId(),
                "publicId", pair.publicId() == null ? "" : pair.publicId(),
                "email", pair.email() == null ? "" : pair.email(),
                "role", pair.role(),
                "mustChangePassword", pair.mustChangePassword()
        );
    }

    private String clientIp(HttpServletRequest request) {
        String xff = request.getHeader("X-Forwarded-For");
        if (xff != null && !xff.isBlank()) return xff.split(",")[0].trim();
        return request.getRemoteAddr();
    }

    private String deviceHint(HttpServletRequest request) {
        String ua = request.getHeader("User-Agent");
        return ua == null ? "" : ua.substring(0, Math.min(ua.length(), 250));
    }
}