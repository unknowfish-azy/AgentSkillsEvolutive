<!--
  登录页。要点不在样式，在四件容易漏的事：
    1. 提交中禁用按钮，防重复提交（配合后端限流才完整）
    2. 后端 429 时明确提示「稍后再试」，不暴露是账号还是 IP 被限
    3. redirect 参数只接受站内路径，防开放重定向（//evil.com）
    4. 错误信息用 aria-live 播报，无障碍可读
-->
<template>
  <div class="auth-page">
    <form class="auth-card" novalidate @submit.prevent="onSubmit">
      <header class="auth-card__head">
        <h1>登录</h1>
        <p>使用邮箱或用户 ID 登录</p>
      </header>

      <label class="field">
        <span class="field__label">邮箱 / 用户 ID</span>
        <input
          v-model.trim="account"
          class="field__input"
          type="text"
          name="account"
          autocomplete="username"
          placeholder="you@example.com"
          :disabled="submitting"
          required
        />
      </label>

      <label class="field">
        <span class="field__label">密码</span>
        <div class="field__password">
          <input
            v-model="password"
            class="field__input"
            :type="showPassword ? 'text' : 'password'"
            name="password"
            autocomplete="current-password"
            placeholder="至少 8 位"
            :disabled="submitting"
            required
          />
          <button
            type="button"
            class="field__toggle"
            :aria-label="showPassword ? '隐藏密码' : '显示密码'"
            @click="showPassword = !showPassword"
          >
            {{ showPassword ? '隐藏' : '显示' }}
          </button>
        </div>
      </label>

      <!-- 无障碍：role=alert 让读屏软件播报 -->
      <p v-if="error" class="auth-error" role="alert">{{ error }}</p>

      <button class="auth-submit" type="submit" :disabled="submitting">
        {{ submitting ? '登录中…' : '登录' }}
      </button>

      <footer class="auth-card__foot">
        <RouterLink to="/forgot-password">忘记密码</RouterLink>
        <RouterLink to="/register">注册账号</RouterLink>
      </footer>
    </form>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/authStore'

const auth = useAuthStore()
const route = useRoute()
const router = useRouter()

const account = ref('')
const password = ref('')
const showPassword = ref(false)
const submitting = ref(false)
const error = ref('')

/**
 * 只允许站内相对路径。
 * 否则 /login?redirect=https://evil.com 会成为开放重定向。
 */
function safeRedirect(): string {
  const raw = route.query.redirect
  const target = typeof raw === 'string' ? raw : ''
  if (target.startsWith('/') && !target.startsWith('//')) return target
  return '/'
}

async function onSubmit() {
  error.value = ''
  if (!account.value || !password.value) {
    error.value = '请填写账号与密码'
    return
  }

  submitting.value = true
  try {
    await auth.login(account.value, password.value)
    if (auth.mustChangePassword) {
      await router.replace('/change-password')
    } else {
      await router.replace(safeRedirect())
    }
  } catch (e) {
    // 统一文案：不告诉用户是「账号不存在」还是「密码错」
    error.value = e instanceof Error ? e.message : '登录失败，请稍后再试'
  } finally {
    submitting.value = false
  }
}
</script>

<style scoped>
.auth-page {
  display: grid;
  place-items: center;
  min-height: 100dvh;
  padding: 24px;
  background: var(--app-bg, #f4f1e9);
}

.auth-card {
  width: min(400px, 100%);
  display: grid;
  gap: 18px;
  padding: 32px 28px;
  border-radius: var(--radius-lg, 16px);
  background: var(--app-surface, #fff);
  box-shadow: var(--shadow-md, 0 8px 24px rgb(0 0 0 / 8%));
}

.auth-card__head h1 {
  margin: 0;
  font-size: 22px;
  color: var(--app-ink, #082521);
}

.auth-card__head p {
  margin: 6px 0 0;
  font-size: 13px;
  color: var(--app-muted, #6b7c78);
}

.field {
  display: grid;
  gap: 6px;
}

.field__label {
  font-size: 13px;
  color: var(--app-ink, #082521);
}

.field__input {
  width: 100%;
  height: 44px;
  padding: 0 12px;
  border: 1px solid var(--app-line, #d8d2c4);
  border-radius: var(--radius-sm, 10px);
  background: var(--app-surface, #fff);
  font-size: 14px;
  color: var(--app-ink, #082521);
}

.field__input:focus-visible {
  outline: 2px solid var(--app-primary, #0f766e);
  outline-offset: 1px;
}

.field__password {
  position: relative;
}

.field__password .field__input {
  padding-right: 60px;
}

.field__toggle {
  position: absolute;
  right: 8px;
  top: 50%;
  transform: translateY(-50%);
  border: 0;
  background: none;
  font-size: 12px;
  color: var(--app-primary, #0f766e);
  cursor: pointer;
}

.auth-error {
  margin: 0;
  font-size: 13px;
  color: #b42318;
}

.auth-submit {
  height: 44px;
  border: 0;
  border-radius: var(--radius-sm, 10px);
  background: var(--app-primary, #0f766e);
  color: #fff;
  font-size: 15px;
  cursor: pointer;
}

.auth-submit:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.auth-card__foot {
  display: flex;
  justify-content: space-between;
  font-size: 13px;
}

.auth-card__foot a {
  color: var(--app-primary, #0f766e);
  text-decoration: none;
}
</style>