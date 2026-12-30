import axios, { AxiosError, type AxiosInstance } from 'axios'

/** 默认后端地址；正常情况下使用 preload 暴露的地址 */
export const DEFAULT_BACKEND_URL = 'http://127.0.0.1:8765'

/** 后端地址：优先取 preload 通过 contextBridge 暴露的 backendUrl */
export function getBackendUrl(): string {
  return window.logiAgent?.backendUrl ?? DEFAULT_BACKEND_URL
}

/** 统一的错误结构，业务代码只需要处理这一种错误 */
export class ApiError extends Error {
  readonly status?: number
  readonly detail?: unknown

  constructor(message: string, status?: number, detail?: unknown) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.detail = detail
  }
}

/** axios 实例：用于普通接口（会话列表、删除会话、上传文件、健康检查等） */
export const http: AxiosInstance = axios.create({
  baseURL: getBackendUrl(),
  timeout: 30_000,
  headers: { 'Content-Type': 'application/json' }
})

// 请求拦截器骨架
http.interceptors.request.use(
  (config) => {
    // TODO: 接入登录后，在这里统一附加 Authorization 等请求头
    return config
  },
  (error: unknown) => Promise.reject(error)
)

// 响应拦截器骨架：把 axios 错误转换成 ApiError
http.interceptors.response.use(
  (response) => response,
  (error: unknown) => {
    if (error instanceof AxiosError) {
      const status = error.response?.status
      const detail = error.response?.data
      return Promise.reject(new ApiError(error.message, status, detail))
    }
    return Promise.reject(error)
  }
)

export interface HealthResponse {
  status: string
  version: string
}

/** GET /api/health */
export async function fetchHealth(signal?: AbortSignal): Promise<HealthResponse> {
  const { data } = await http.get<HealthResponse>('/api/health', { signal })
  return data
}
