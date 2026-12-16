/**
 * HTTP 客户端：带 access 注入、401 自动刷新、并发刷新去重、登出清理。
 *
 * 三条容易写错的规则：
 *   1. 刷新必须「单次飞行」—— 多个请求同时 401 时只能发一次 /refresh，
 *      否则会触发 refresh token 轮换的重放检测，把整个账号全家吊销。
 *   2. refresh 也要失败一次就清状态，不要无限重试。
 *   3. 令牌只放内存（或 httpOnly cookie），不要写 localStorage —— XSS 一打就没了。
 */
import axios, {
  AxiosError,
  AxiosInstance,
  AxiosRequestConfig,
  AxiosResponse,
  InternalAxiosRequestConfig,
} from 'axios';
import { useAuthStore } from '@/stores/authStore';

const ACCESS_HEADER = 'Authorization';
const REFRESH_PATH = '/api/auth/refresh';

interface TokenPair {
  accessToken: string;
  refreshToken: string;
  expiresInSeconds: number;
  userId: number;
  publicId: string;
  email: string;
  role: string;
  mustChangePassword: boolean;
}

export class AuthExpiredError extends Error {
  constructor(message = '登录已失效，请重新登录') {
    super(message);
    this.name = 'AuthExpiredError';
  }
}

export function createHttpClient(baseURL: string): AxiosInstance {
  const http = axios.create({
    baseURL,
    timeout: 15000,
    headers: { 'Content-Type': 'application/json' },
    withCredentials: false,
  });

  // 内存态令牌。不要持久化到 localStorage。
  let accessToken: string | null = null;
  let refreshToken: string | null = null;
  // 单次飞行标记：所有并发 401 共用同一个 Promise
  let refreshing: Promise<TokenPair | null> | null = null;

  function setTokens(pair: TokenPair | null) {
    accessToken = pair?.accessToken ?? null;
    refreshToken = pair?.refreshToken ?? null;
  }

  http.interceptors.request.use((config: InternalAxiosRequestConfig) => {
    if (accessToken) {
      config.headers.set(ACCESS_HEADER, `Bearer ${accessToken}`);
    }
    return config;
  });

  http.interceptors.response.use(
    (response: AxiosResponse) => response,
    async (error: AxiosError) => {
      const status = error.response?.status;
      const original = error.config as AxiosRequestConfig & { _retried?: boolean };

      // 只对 401 做刷新；403 是权限不足，刷新也没用
      if (status !== 401 || !original || original._retried) {
        return Promise.reject(normalize(error));
      }
      // 刷新接口自身 401 说明 refresh 也废了，直接掉登录态
      if (original.url?.startsWith(REFRESH_PATH)) {
        setTokens(null);
        useAuthStore().clearSession();
        return Promise.reject(new AuthExpiredError());
      }

      original._retried = true;

      const pair = await refreshOnce();
      if (!pair) {
        setTokens(null);
        useAuthStore().clearSession();
        return Promise.reject(new AuthExpiredError());
      }

      original.headers = original.headers ?? {};
      (original.headers as Record<string, string>).Authorization = `Bearer ${pair.accessToken}`;
      return http(original);
    },
  );

  /**
   * 并发去重的刷新。
   * 第一次调用真正发请求，其余调用挂在同一个 Promise 上。
   */
  function refreshOnce(): Promise<TokenPair | null> {
    if (!refreshToken) return Promise.resolve(null);
    if (refreshing) return refreshing;

    const pending = refreshToken;
    refreshing = http
      .post<TokenPair>(REFRESH_PATH, { refreshToken: pending })
      .then((res) => {
        const pair = res.data;
        setTokens(pair);
        useAuthStore().applyTokens(pair);
        return pair;
      })
      .catch(() => null)
      .finally(() => {
        refreshing = null;
      });

    return refreshing;
  }

  return http;
}

/**
 * 单例。authStore 与业务组件都从这里拿。
 *
 * 注意与 authStore 的循环引用：http.ts → authStore.ts → http.ts。
 * 两边都只在「函数体内」使用对方，ESM 的 live binding 能正确处理；
 * 若你的构建器报 TDZ，把 useAuthStore() 换成动态 import。
 */
export const http = createHttpClient(import.meta.env.VITE_API_BASE ?? '/api');

/** 把 axios 的错误统一成业务可处理的形状，别把 AxiosError 漏到 UI 层。 */
function normalize(error: AxiosError): Error {
  if (error instanceof AuthExpiredError) return error;

  const data = error.response?.data as { message?: string } | undefined;
  const status = error.response?.status;

  if (!error.response) {
    return new Error('网络不可用，请检查连接');
  }
  if (status === 403) {
    return new Error('没有权限执行该操作');
  }
  if (status === 429) {
    return new Error('操作过于频繁，请稍后再试');
  }
  if (status === 400 || status === 422) {
    return new Error(data?.message ?? '提交的内容不合法');
  }
  if (status && status >= 500) {
    return new Error('服务暂时不可用，请稍后再试');
  }
  return new Error(data?.message ?? '请求失败');
}