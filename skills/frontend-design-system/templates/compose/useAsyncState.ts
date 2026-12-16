/**
 * 异步状态封装：loading / error / retry / empty 四态合一。
 *
 * 为什么要这个：项目里最常见的 bug 是「接口挂了但页面显示 0」——
 * 用户看到 0 会以为真的没有数据，而不是「加载失败」。
 *
 * 用法：
 *   const { data, loading, error, empty, reload } = useAsyncState(() => api.list())
 *   // 模板里：
 *   <Skeleton v-if="loading" />
 *   <EmptyState v-else-if="error" kind="error" @reset="reload" />
 *   <EmptyState v-else-if="empty" />
 *   <List v-else :data="data" />
 */
import { ref, computed, type Ref } from 'vue'

export interface AsyncStateOptions<T> {
  /** 空值判定：默认 null / undefined / 空数组 / 空字符串 */
  isEmpty?: (value: T) => boolean
  /** 是否立即执行，默认 true */
  immediate?: boolean
  /** 失败时的兜底值 */
  fallback?: T
}

export function useAsyncState<T>(
  fetcher: () => Promise<T>,
  options: AsyncStateOptions<T> = {},
) {
  const { isEmpty = defaultIsEmpty, immediate = true, fallback } = options

  const data = ref<T | undefined>(fallback) as Ref<T | undefined>
  const loading = ref(false)
  const error = ref<Error | null>(null)
  /** 请求序号：防止竞态下旧请求覆盖新结果 */
  let seq = 0

  const empty = computed(() => !loading.value && !error.value && isEmpty(data.value as T))

  async function run(): Promise<T | undefined> {
    const current = ++seq
    loading.value = true
    error.value = null
    try {
      const result = await fetcher()
      if (current !== seq) return data.value      // 已被更新的请求取代，丢弃
      data.value = result
      return result
    } catch (err) {
      if (current !== seq) return data.value
      // 保留上一次的 data：刷新失败时不该把已有内容清空
      error.value = err instanceof Error ? err : new Error(String(err))
      return data.value
    } finally {
      if (current === seq) loading.value = false
    }
  }

  if (immediate) void run()

  return {
    data,
    loading,
    error,
    empty,
    /** 重试 */
    reload: run,
    /** 静默刷新：不改 loading，用于下拉刷新/轮询 */
    refresh: async () => {
      const keep = loading.value
      loading.value = false
      try {
        return await run()
      } finally {
        loading.value = keep
      }
    },
  }
}

function defaultIsEmpty(value: unknown): boolean {
  if (value === null || value === undefined) return true
  if (Array.isArray(value)) return value.length === 0
  if (typeof value === 'string') return value.trim() === ''
  return false
}

/**
 * 带超时的 fetch 包装。
 * 默认 15 秒 —— 超过这个时间用户已经认为「坏了」，不如直接给错误态。
 */
export function withTimeout<T>(promise: Promise<T>, ms = 15_000, message = '请求超时，请检查网络'): Promise<T> {
  let timer: ReturnType<typeof setTimeout>
  const timeout = new Promise<never>((_, reject) => {
    timer = setTimeout(() => reject(new Error(message)), ms)
  })
  return Promise.race([promise, timeout]).finally(() => clearTimeout(timer))
}