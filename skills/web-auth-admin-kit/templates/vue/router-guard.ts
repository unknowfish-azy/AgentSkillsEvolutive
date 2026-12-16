/**
 * 路由守卫。
 *
 * 三条规则：
 *   1. 未登录 → 回登录页，并记住 originally wanted 的路径（redirect 参数）。
 *   2. 角色不足 → 403 页，而不是静默重定向到首页（否则用户不知道发生了什么）。
 *   3. mustChangePassword → 强制跳改密页，并且只允许访问改密页与登出。
 *
 * 注意：这只是「体验层」守卫。真正的授权在后端 @PreAuthorize，
 * 前端守卫被绕过不构成安全问题，但会造成 403 弹窗体验。
 */
import type { Router, RouteLocationNormalized } from 'vue-router';
import { useAuthStore } from '@/stores/authStore';

const WHITE_LIST = ['/login', '/register', '/forgot-password', '/reset-password'];
/** 强制改密期间只放行这些 */
const MUST_CHANGE_ALLOWED = ['/change-password', '/login'];

export function setupRouterGuard(router: Router): void {
  router.beforeEach(async (to: RouteLocationNormalized, _from, next) => {
    const auth = useAuthStore();

    // 首次进入时把内存态恢复成「已登录但未知角色」，去后端确认一次
    if (!auth.bootstrapped && auth.hasSession) {
      try {
        await auth.bootstrap();
      } catch {
        auth.clearSession();
      }
    }

    if (WHITE_LIST.includes(to.path)) {
      // 已登录用户访问登录页 → 回首页，避免「登录后还在登录页」
      if (auth.isAuthenticated && !auth.mustChangePassword) {
        return next({ path: '/' });
      }
      return next();
    }

    if (!auth.isAuthenticated) {
      return next({ path: '/login', query: { redirect: to.fullPath } });
    }

    if (auth.mustChangePassword && !MUST_CHANGE_ALLOWED.includes(to.path)) {
      return next({ path: '/change-password' });
    }

    const required = to.meta.roles as string[] | undefined;
    if (required && required.length > 0 && !auth.hasAnyRole(required)) {
      return next({ path: '/403' });
    }

    return next();
  });
}

/** 动态菜单：按角色过滤，避免普通用户看到管理员入口再点出 403。 */
export function filterMenus<T extends { roles?: string[] }>(menus: T[], roles: string[]): T[] {
  if (roles.includes('ROLE_SUPER_ADMIN')) return menus;
  return menus.filter((m) => !m.roles || m.roles.some((r) => roles.includes(r)));
}