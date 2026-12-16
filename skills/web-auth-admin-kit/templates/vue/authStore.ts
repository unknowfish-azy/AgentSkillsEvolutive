/**
 * 前端认证 store（TypeScript 版，替代原项目的纯 JS + 全局变量）。
 *
 * 令牌存储策略（按安全性从高到低）：
 *   A. access 内存 + refresh httpOnly cookie   —— 推荐，XSS 拿不到
 *   B. access sessionStorage + refresh httpOnly —— 本模板默认，刷新页丢登录态但可接受
 *   C. 两个都放 localStorage                    —— 不要这么干
 *
 * 这里用 B：access 放 sessionStorage（关标签页即失效），refresh 由后端
 * 通过 httpOnly cookie 下发；若后端走 body 返回，则 refresh 只留在内存。
 */
import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { http } from '../api/http'

export type AuthRole = 'ROLE_USER' | 'ROLE_ADMIN' | 'ROLE_SUPER_ADMIN'

export interface AuthUser {
  userId: number
  publicId: string
  email: string
  role: AuthRole
  mustChangePassword: boolean
}

/** 与后端 AuthController.view() 的扁平结构一致 */
export interface TokenPair {
  accessToken: string
  refreshToken: string
  expiresInSeconds: number
  userId: number
  publicId: string
  email: string
  role: AuthRole
  mustChangePassword: boolean
}

const ACCESS_KEY = 'auth.access'
const USER_KEY = 'auth.user'

function readUser(): AuthUser | null {
  try {
    const raw = sessionStorage.getItem(USER_KEY)
    return raw ? (JSON.parse(raw) as AuthUser) : null
  } catch {
    return null
  }
}

export const useAuthStore = defineStore('auth', () => {
  const accessToken = ref<string | null>(sessionStorage.getItem(ACCESS_KEY))
  const user = ref<AuthUser | null>(readUser())
  /** 是否已经向后端确认过身份（刷新页面后为 false） */
  const bootstrapped = ref(false)
  /** 正在刷新令牌，避免 UI 重复触发 */
  const refreshing = ref(false)

  const hasSession = computed(() => Boolean(accessToken.value) || Boolean(user.value))
  const isAuthenticated = computed(() => Boolean(user.value) && Boolean(accessToken.value))
  const isAdmin = computed(
    () => user.value?.role === 'ROLE_ADMIN' || user.value?.role === 'ROLE_SUPER_ADMIN',
  )
  const isSuperAdmin = computed(() => user.value?.role === 'ROLE_SUPER_ADMIN')
  const mustChangePassword = computed(() => Boolean(user.value?.mustChangePassword))

  function hasAnyRole(roles: string[]): boolean {
    if (!user.value) return false
    if (user.value.role === 'ROLE_SUPER_ADMIN') return true
    return roles.includes(user.value.role)
  }

  /** http.ts 刷新成功后回调，把新令牌写进来 */
  function applyTokens(pair: TokenPair) {
    accessToken.value = pair.accessToken
    user.value = {
      userId: pair.userId,
      publicId: pair.publicId,
      email: pair.email,
      role: pair.role,
      mustChangePassword: pair.mustChangePassword,
    }
    sessionStorage.setItem(ACCESS_KEY, pair.accessToken)
    sessionStorage.setItem(USER_KEY, JSON.stringify(user.value))
    bootstrapped.value = true
  }

  function clearSession() {
    accessToken.value = null
    user.value = null
    bootstrapped.value = true
    sessionStorage.removeItem(ACCESS_KEY)
    sessionStorage.removeItem(USER_KEY)
  }

  async function requestCode(email: string, purpose: 'REGISTER' | 'RESET' = 'REGISTER') {
    await http.post('/api/auth/verification-code', { email, purpose })
  }

  async function register(payload: {
    email: string
    password: string
    verificationCode: string
  }) {
    const { data } = await http.post<TokenPair>('/api/auth/register', payload)
    applyTokens(data)
    return data
  }

  async function login(account: string, password: string) {
    const { data } = await http.post<TokenPair>('/api/auth/login', { account, password })
    applyTokens(data)
    return data
  }

  /** 旧密码改新密码。成功后后端吊销全部 refresh，前端必须清态重登。 */
  async function changePassword(oldPassword: string, newPassword: string) {
    await http.post('/api/auth/password/change', { oldPassword, newPassword })
    clearSession()
  }

  async function forgotPassword(email: string) {
    await http.post('/api/auth/password/forgot', { email })
  }

  async function resetPassword(token: string, newPassword: string) {
    await http.post('/api/auth/password/reset', { token, newPassword })
  }

  async function logout() {
    try {
      await http.post('/api/auth/logout', {})
    } finally {
      clearSession()
    }
  }

  /**
   * 刷新页面后调用：拿 /me 确认角色，避免「本地有 token 但后端已封禁」还显示管理员菜单。
   * 401 时 http 拦截器会走 refresh，仍然失败则清态。
   */
  async function bootstrap() {
    if (bootstrapped.value) return
    refreshing.value = true
    try {
      const { data } = await http.get<AuthUser>('/api/auth/me')
      user.value = data
      sessionStorage.setItem(USER_KEY, JSON.stringify(data))
    } finally {
      bootstrapped.value = true
      refreshing.value = false
    }
  }

  return {
    accessToken,
    user,
    bootstrapped,
    refreshing,
    hasSession,
    isAuthenticated,
    isAdmin,
    isSuperAdmin,
    mustChangePassword,
    hasAnyRole,
    applyTokens,
    clearSession,
    requestCode,
    register,
    login,
    logout,
    bootstrap,
    changePassword,
    forgotPassword,
    resetPassword,
  }
})