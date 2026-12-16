package com.example.audit;

import com.example.security.CurrentUser;
import com.fasterxml.jackson.databind.ObjectMapper;
import jakarta.servlet.http.HttpServletRequest;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.context.request.RequestContextHolder;
import org.springframework.web.context.request.ServletRequestAttributes;

import java.util.Map;

/**
 * 审计补位入口。
 *
 * AOP 的 @Audited 覆盖不到三种情况：
 *   1. 非 public 方法（Spring AOP 是代理，只能拦 public）；
 *   2. 同类内部调用（不走代理）；
 *   3. 定时任务 / 启动脚本 / 消息消费者（没有 HTTP 上下文）。
 * 这些地方直接调 audit() 手写一条。
 *
 * 事务用 REQUIRES_NEW：主流程回滚了，审计也要留下「谁试过」。
 */
@Service
public class AuditService {

    private static final Logger log = LoggerFactory.getLogger(AuditService.class);

    private final AuditLogRepository repository;
    private final ObjectMapper objectMapper;

    public AuditService(AuditLogRepository repository, ObjectMapper objectMapper) {
        this.repository = repository;
        this.objectMapper = objectMapper;
    }

    /**
     * 写一条审计。
     *
     * @param action     动作码，如 USER_BAN
     * @param targetType 目标类型，如 USER / ROLE / ROOM
     * @param targetId   目标标识，用 publicId 而不是内部主键
     * @param before     变更前快照，可为 null；会自动剔除 passwordHash 等敏感字段
     * @param after      变更后快照，可为 null
     * @param result     SUCCESS / FAILED
     * @param detail     补充说明，如失败原因
     */
    @Transactional(propagation = Propagation.REQUIRES_NEW)
    public void audit(String action, String targetType, String targetId,
                      Object before, Object after, String result, String detail) {
        AuditLog entry = new AuditLog();
        entry.setAction(action);
        entry.setTargetType(targetType);
        entry.setTargetId(targetId);
        entry.setResult(result);
        entry.setDetail(truncate(detail, 1000));
        entry.setBefore(sanitize(before));
        entry.setAfter(sanitize(after));

        CurrentUser actor = CurrentUser.get();
        if (actor != null) {
            entry.setActorId(actor.userId());
            entry.setActorRole(actor.role());
        }
        fillRequest(entry);

        try {
            repository.save(entry);
        } catch (Exception ex) {
            // 审计失败不能炸主流程，但必须留痕到日志，方便事后补
            log.error("审计写入失败 action={} target={} result={}", action, targetId, result, ex);
        }
    }

    /** 便捷重载：默认 SUCCESS 且无 detail。 */
    public void audit(String action, String targetType, String targetId) {
        audit(action, targetType, targetId, null, null, "SUCCESS", null);
    }

    /**
     * 剔除密码哈希、令牌等绝不能进审计表的字段。
     * 这是审计表最常见的泄密来源 —— 直接把实体丢进去，密码哈希就跟着落库了。
     */
    private String sanitize(Object value) {
        if (value == null) return null;
        if (value instanceof Map<?, ?> raw) {
            Map<String, Object> safe = new java.util.LinkedHashMap<>();
            raw.forEach((k, v) -> {
                String key = String.valueOf(k).toLowerCase();
                if (key.contains("password") || key.contains("hash")
                        || key.contains("token") || key.contains("secret")) {
                    safe.put(String.valueOf(k), "***");
                } else {
                    safe.put(String.valueOf(k), v);
                }
            });
            try {
                return objectMapper.writeValueAsString(safe);
            } catch (Exception ex) {
                return null;
            }
        }
        try {
            return objectMapper.writeValueAsString(value);
        } catch (Exception ex) {
            return String.valueOf(value);
        }
    }

    private void fillRequest(AuditLog entry) {
        if (!(RequestContextHolder.getRequestAttributes() instanceof ServletRequestAttributes attrs)) {
            entry.setIp("SYSTEM");
            entry.setUserAgent("SYSTEM");
            return;
        }
        HttpServletRequest req = attrs.getRequest();
        entry.setIp(clientIp(req));
        entry.setUserAgent(truncate(req.getHeader("User-Agent"), 250));
    }

    private String clientIp(HttpServletRequest req) {
        String xff = req.getHeader("X-Forwarded-For");
        if (xff != null && !xff.isBlank()) return xff.split(",")[0].trim();
        return req.getRemoteAddr();
    }

    private String truncate(String s, int max) {
        if (s == null) return null;
        return s.length() <= max ? s : s.substring(0, max);
    }
}