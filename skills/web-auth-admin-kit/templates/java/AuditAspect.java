package com.example.audit;

import com.example.security.CurrentUser;
import com.fasterxml.jackson.databind.ObjectMapper;
import jakarta.servlet.http.HttpServletRequest;
import org.aspectj.lang.ProceedingJoinPoint;
import org.aspectj.lang.annotation.Around;
import org.aspectj.lang.annotation.Aspect;
import org.aspectj.lang.reflect.MethodSignature;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.core.DefaultParameterNameDiscoverer;
import org.springframework.expression.spel.standard.SpelExpressionParser;
import org.springframework.expression.spel.support.StandardEvaluationContext;
import org.springframework.stereotype.Component;
import org.springframework.web.context.request.RequestContextHolder;
import org.springframework.web.context.request.ServletRequestAttributes;

import java.util.LinkedHashMap;
import java.util.Map;

/**
 * 审计切面：拦截 @Audited，落库成功与失败两种结果。
 *
 * 注意：审计写入失败不能吞掉业务异常，但也不能反过来让审计失败影响主流程，
 * 所以这里捕获审计自身的异常并打日志。
 */
@Aspect
@Component
public class AuditAspect {

    private static final Logger log = LoggerFactory.getLogger(AuditAspect.class);
    private static final SpelExpressionParser SPEL = new SpelExpressionParser();
    private static final DefaultParameterNameDiscoverer NAMES = new DefaultParameterNameDiscoverer();

    private final AuditLogRepository repository;
    private final ObjectMapper objectMapper;

    public AuditAspect(AuditLogRepository repository, ObjectMapper objectMapper) {
        this.repository = repository;
        this.objectMapper = objectMapper;
    }

    @Around("@annotation(audited)")
    public Object around(ProceedingJoinPoint pjp, Audited audited) throws Throwable {
        AuditLog entry = new AuditLog();
        entry.setAction(audited.action());
        entry.setTargetType(audited.targetType());
        entry.setTargetId(resolveTargetId(pjp, audited.targetId()));

        CurrentUser actor = CurrentUser.get();
        if (actor != null) {
            entry.setActorId(actor.userId());
            entry.setActorRole(actor.role());
        }
        fillRequest(entry);

        try {
            Object result = pjp.proceed();
            entry.setResult("SUCCESS");
            return result;
        } catch (Throwable ex) {
            entry.setResult("FAILED");
            entry.setDetail(truncate(ex.getMessage(), 480));
            throw ex;
        } finally {
            try {
                repository.save(entry);
            } catch (Exception auditFailure) {
                log.error("审计写入失败 action={} target={}", audited.action(), entry.getTargetId(), auditFailure);
            }
        }
    }

    private String resolveTargetId(ProceedingJoinPoint pjp, String expression) {
        if (expression == null || expression.isBlank()) return null;
        try {
            MethodSignature signature = (MethodSignature) pjp.getSignature();
            String[] names = NAMES.getParameterNames(signature.getMethod());
            Object[] args = pjp.getArgs();
            StandardEvaluationContext ctx = new StandardEvaluationContext();
            if (names != null) {
                for (int i = 0; i < names.length && i < args.length; i++) {
                    ctx.setVariable(names[i], args[i]);
                }
            }
            Object value = SPEL.parseExpression(expression).getValue(ctx);
            return value == null ? null : String.valueOf(value);
        } catch (Exception ex) {
            log.warn("审计 targetId 解析失败 expression={}", expression, ex);
            return null;
        }
    }

    private void fillRequest(AuditLog entry) {
        if (!(RequestContextHolder.getRequestAttributes() instanceof ServletRequestAttributes attrs)) return;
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

    /** 把变更前后快照序列化成 JSON，字段不存在时返回 null。 */
    static String toJson(ObjectMapper mapper, Object value) {
        if (value == null) return null;
        try {
            Map<String, Object> safe = new LinkedHashMap<>();
            if (value instanceof Map<?, ?> map) {
                map.forEach((k, v) -> safe.put(String.valueOf(k), v));
            } else {
                return mapper.writeValueAsString(value);
            }
            return mapper.writeValueAsString(safe);
        } catch (Exception ex) {
            return null;
        }
    }
}