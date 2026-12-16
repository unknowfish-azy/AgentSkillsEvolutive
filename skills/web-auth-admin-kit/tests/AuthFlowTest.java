package com.example.auth;

import com.example.auth.domain.AuthRole;
import com.example.auth.domain.UserAccount;
import com.example.auth.repo.UserAccountRepository;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.http.MediaType;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.MvcResult;

import java.time.LocalDateTime;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

/**
 * 认证流程集成测试骨架。
 *
 * 覆盖的是「最容易回归的 8 条」，不是全量覆盖：
 *   1. 注册成功返回双令牌
 *   2. 错误密码返回 401，且不区分「账号不存在」
 *   3. 连续 5 次失败被锁定，第 6 次 423
 *   4. refresh 轮换：旧 refresh 再用即 401（重放检测）
 *   5. 登出后 access 立即失效
 *   6. 普通用户访问管理接口 403
 *   7. 超管能访问管理接口（回归 hasRole("ADMIN") 漏配）
 *   8. 封禁后该用户所有 refresh 立即失效
 *
 * 跑法：`mvn test -Dtest=AuthFlowTest`
 * 需要测试库（Testcontainers 或 H2 MySQL 模式），见 application-test.yml。
 */
@SpringBootTest
@AutoConfigureMockMvc
@ActiveProfiles("test")
class AuthFlowTest {

    @Autowired MockMvc mvc;
    @Autowired ObjectMapper json;
    @Autowired UserAccountRepository users;
    @Autowired PasswordEncoder encoder;
    @Autowired AuthService authService;

    @BeforeEach
    void clean() {
        users.deleteAll();
    }

    // ---------------------------------------------------------- 1. 注册

    @Test
    @DisplayName("注册成功返回 access + refresh，且不带密码字段")
    void register_returnsTokenPair() throws Exception {
        String email = uniqueEmail();
        String code = issueCode(email, "REGISTER");

        MvcResult res = mvc.perform(post("/api/auth/register")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {"email":"%s","password":"S3cure!pass","verificationCode":"%s"}
                                """.formatted(email, code)))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.accessToken").isNotEmpty())
                .andExpect(jsonPath("$.refreshToken").isNotEmpty())
                .andExpect(jsonPath("$.role").value("ROLE_USER"))
                .andReturn();

        String body = res.getResponse().getContentAsString();
        assertThat(body).doesNotContain("passwordHash").doesNotContain("password");
    }

    // ---------------------------------------------------------- 2. 登录

    @Test
    @DisplayName("账号不存在与密码错误返回完全相同的响应")
    void login_doesNotLeakAccountExistence() throws Exception {
        String existing = uniqueEmail();
        users.save(account(existing, "S3cure!pass", AuthRole.USER));

        MvcResult wrongPassword = mvc.perform(login(existing, "WrongPass1"))
                .andExpect(status().isUnauthorized()).andReturn();
        MvcResult noAccount = mvc.perform(login(uniqueEmail(), "S3cure!pass"))
                .andExpect(status().isUnauthorized()).andReturn();

        String a = wrongPassword.getResponse().getContentAsString();
        String b = noAccount.getResponse().getContentAsString();
        assertThat(a).isEqualTo(b);
    }

    // ---------------------------------------------------------- 3. 防爆破

    @Test
    @DisplayName("连续 5 次失败被锁定，第 6 次返回 423")
    void login_locksAfterFiveFailures() throws Exception {
        String email = uniqueEmail();
        users.save(account(email, "S3cure!pass", AuthRole.USER));

        for (int i = 0; i < 5; i++) {
            mvc.perform(login(email, "WrongPass1"))
                    .andExpect(status().isUnauthorized());
        }
        // 第 6 次：即使密码正确也拒绝
        mvc.perform(login(email, "S3cure!pass"))
                .andExpect(status().isLocked());
    }

    // ---------------------------------------------------------- 4. refresh 轮换

    @Test
    @DisplayName("refresh 一次性：旧 token 再用触发重放检测并全家吊销")
    void refresh_rotatesAndDetectsReplay() throws Exception {
        String email = uniqueEmail();
        String code = issueCode(email, "REGISTER");
        String refresh = registerAndGetRefresh(email, code);

        // 第一次刷新成功，拿到新的 refresh
        String rotated = mvc.perform(post("/api/auth/refresh")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"refreshToken\":\"" + refresh + "\"}"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.refreshToken").isNotEmpty())
                .andReturn()
                .getResponse().getContentAsString();
        String newRefresh = json.readTree(rotated).get("refreshToken").asText();
        assertThat(newRefresh).isNotEqualTo(refresh);

        // 旧 refresh 再用 → 401
        mvc.perform(post("/api/auth/refresh")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"refreshToken\":\"" + refresh + "\"}"))
                .andExpect(status().isUnauthorized());

        // 全家吊销后，刚拿到的那个也失效
        mvc.perform(post("/api/auth/refresh")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"refreshToken\":\"" + newRefresh + "\"}"))
                .andExpect(status().isUnauthorized());
    }

    // ---------------------------------------------------------- 5. 登出

    @Test
    @DisplayName("登出后 access token 立即失效")
    void logout_revokesAccessToken() throws Exception {
        String email = uniqueEmail();
        String code = issueCode(email, "REGISTER");
        String access = registerAndGetAccess(email, code);
        String refresh = registerAndGetRefresh(email, issueCode(email, "REGISTER"));

        mvc.perform(post("/api/auth/logout")
                        .header("Authorization", "Bearer " + access)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"refreshToken\":\"" + refresh + "\"}"))
                .andExpect(status().isOk());

        mvc.perform(get("/api/auth/me").header("Authorization", "Bearer " + access))
                .andExpect(status().isUnauthorized());
    }

    // ---------------------------------------------------------- 6/7. 越权

    @Test
    @DisplayName("普通用户访问管理接口返回 403")
    void adminEndpoint_forbidsNormalUser() throws Exception {
        String email = uniqueEmail();
        String access = registerAndGetAccess(email, issueCode(email, "REGISTER"));

        mvc.perform(get("/api/admin/users").header("Authorization", "Bearer " + access))
                .andExpect(status().isForbidden());
    }

    @Test
    @DisplayName("超管访问管理接口返回 200 —— 回归 hasRole(ADMIN) 漏配")
    void adminEndpoint_allowsSuperAdmin() throws Exception {
        String email = uniqueEmail();
        users.save(account(email, "S3cure!pass", AuthRole.SUPER_ADMIN));

        mvc.perform(post("/api/auth/login")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"account\":\"" + email + "\",\"password\":\"S3cure!pass\"}"))
                .andExpect(status().isOk())
                .andReturn();

        String access = loginForAccess(email, "S3cure!pass");
        mvc.perform(get("/api/admin/users").header("Authorization", "Bearer " + access))
                .andExpect(status().isOk());
    }

    // ---------------------------------------------------------- 8. 封禁

    @Test
    @DisplayName("封禁后该用户的 refresh 立即失效")
    void ban_revokesAllRefreshTokens() throws Exception {
        String email = uniqueEmail();
        users.save(account(email, "S3cure!pass", AuthRole.USER));
        String refresh = loginForRefresh(email, "S3cure!pass");

        // 封禁：等价于 AdminUserController.ban() 的两步动作
        UserAccount target = users.findByEmail(email).orElseThrow();
        target.setStatus(0);
        target.setBannedAt(LocalDateTime.now());
        users.save(target);
        authService.revokeAllForUser(target.getId(), "ACCOUNT_BLOCKED");

        mvc.perform(post("/api/auth/refresh")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"refreshToken\":\"" + refresh + "\"}"))
                .andExpect(status().isUnauthorized());

        // 已被封禁的账号，用正确密码也登不进来
        mvc.perform(login(email, "S3cure!pass"))
                .andExpect(status().isForbidden());
    }

    // ---------------------------------------------------------- 辅助

    private UserAccount account(String email, String rawPassword, AuthRole role) {
        UserAccount a = new UserAccount();
        a.setEmail(email);
        a.setPasswordHash(encoder.encode(rawPassword));
        a.setRole(role.authority());
        a.setStatus(1);
        a.setEmailVerified(true);
        a.setPublicId(String.valueOf(100000 + Math.abs(email.hashCode() % 900000)));
        a.setCreatedAt(LocalDateTime.now());
        a.setUpdatedAt(LocalDateTime.now());
        return a;
    }

    private String uniqueEmail() {
        return "u" + UUID.randomUUID().toString().substring(0, 8) + "@test.local";
    }

    /** 测试环境直接短路验证码：固定 000000。 */
    private String issueCode(String email, String purpose) {
        return "000000";
    }

    private org.springframework.test.web.servlet.request.MockHttpServletRequestBuilder login(String account, String password) {
        return post("/api/auth/login")
                .contentType(MediaType.APPLICATION_JSON)
                .content("{\"account\":\"" + account + "\",\"password\":\"" + password + "\"}");
    }

    private String registerAndGetAccess(String email, String code) throws Exception {
        MvcResult res = mvc.perform(post("/api/auth/register")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {"email":"%s","password":"S3cure!pass","verificationCode":"%s"}
                                """.formatted(email, code)))
                .andExpect(status().isCreated()).andReturn();
        return json.readTree(res.getResponse().getContentAsString()).get("accessToken").asText();
    }

    private String registerAndGetRefresh(String email, String code) throws Exception {
        MvcResult res = mvc.perform(post("/api/auth/register")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {"email":"%s","password":"S3cure!pass","verificationCode":"%s"}
                                """.formatted(email, code)))
                .andExpect(status().isCreated()).andReturn();
        return json.readTree(res.getResponse().getContentAsString()).get("refreshToken").asText();
    }

    private String loginForAccess(String email, String password) throws Exception {
        MvcResult res = mvc.perform(login(email, password)).andReturn();
        JsonNode node = json.readTree(res.getResponse().getContentAsString());
        return node.get("accessToken").asText();
    }

    private String loginForRefresh(String email, String password) throws Exception {
        MvcResult res = mvc.perform(login(email, password)).andReturn();
        JsonNode node = json.readTree(res.getResponse().getContentAsString());
        return node.get("refreshToken").asText();
    }
}