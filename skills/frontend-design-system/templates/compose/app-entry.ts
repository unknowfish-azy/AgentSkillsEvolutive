/**
 * 应用入口：样式加载顺序 + 全局错误处理 + 主题注入。
 *
 * 样式加载顺序不能乱，后加载的会覆盖先加载的：
 *   1. tokens.css        令牌（变量定义）
 *   2. base.css          骨架与通用块
 *   3. components.css    组件覆盖
 *   4. motion.css        动效层（含 reduced-motion 降级）
 *   5. mobile-glass.css  移动端主题（只在移动布局挂类时生效）
 *
 * 把 motion.css 放在最后是错的 —— 它的 reduced-motion 规则需要覆盖前面所有过渡。
 */
import { createApp } from 'vue'
import { createPinia } from 'pinia'
import App from './App.vue'
import router from './router'

// 1–4：全站基础层
import './styles/tokens.css'
import './styles/base.css'
import './styles/components.css'
import './styles/motion.css'
// 5：移动端主题（按需；不需要移动端的删掉这行）
import './styles/mobile-glass.css'

const app = createApp(App)
app.use(createPinia())
app.use(router)

/**
 * 全局错误处理。
 *
 * 三个必须区分的层级：
 *   1. 渲染错误（组件抛异常）→ 这里兜住，避免整页白屏
 *   2. 请求错误（http 拦截器）→ 已在拦截器里归一化成业务文案
 *   3. 未捕获的 Promise 拒绝 → 下面两个 window 监听
 *
 * 注意：生产环境不要在这里 console.error 完整堆栈，会泄露组件路径。
 * 上报到监控平台，本地开发再打开详细日志。
 */
app.errorHandler = (err, instance, info) => {
  // 上报
  reportToMonitor('vue-render-error', { err, info })

  if (import.meta.env.DEV) {
    console.error('[vue error]', info, err)
    return
  }

  // 生产：全局提示一次，不暴露细节
  window.dispatchEvent(new CustomEvent('app:error', {
    detail: { message: '页面出现异常，已尝试恢复。如持续出现请刷新重试。' },
  }))
}

window.addEventListener('unhandledrejection', (event) => {
  reportToMonitor('unhandled-rejection', { reason: event.reason })
})

window.addEventListener('error', (event) => {
  // 资源加载失败（img/script）不走的 errorHandler
  reportToMonitor('window-error', {
    message: event.message,
    source: event.filename,
    line: event.lineno,
  })
})

/** 主题注入：按路由给 body 挂 data-page，驱动 --page-* 变量 */
router.afterEach((to) => {
  const theme = (to.meta as { theme?: string })?.theme
  if (theme) {
    document.body.dataset.page = theme
  } else {
    delete document.body.dataset.page
  }
})

app.mount('#app')

/**
 * 上报占位。
 * 接入 Sentry / 自建平台时替换这里，不要在每个调用点各写一遍。
 */
function reportToMonitor(type: string, payload: Record<string, unknown>) {
  const hook = (window as unknown as { __REPORT_ERROR__?: (t: string, p: unknown) => void }).__REPORT_ERROR__
  if (hook) {
    hook(type, payload)
    return
  }
  if (import.meta.env.DEV) {
    console.warn(`[report:${type}]`, payload)
  }
}