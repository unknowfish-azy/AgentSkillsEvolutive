package com.example.audit;

import java.lang.annotation.*;

/**
 * 标记需要审计的管理操作。
 *
 * 必须加在「外部可调用的 public 方法」上；同类内部调用不走代理，切面不会触发。
 */
@Target(ElementType.METHOD)
@Retention(RetentionPolicy.RUNTIME)
@Documented
public @interface Audited {

    /** 动作码，如 USER_BAN。全大写、下划线分隔。 */
    String action();

    /** 目标类型，如 USER / ROLE / ROOM。 */
    String targetType() default "";

    /** SpEL 表达式，从方法参数里取目标 ID，如 "#publicId"。 */
    String targetId() default "";
}