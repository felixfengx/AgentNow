import { create } from 'zustand'

/** 后端连接状态 */
export type BackendStatus = 'checking' | 'connected' | 'disconnected'

export interface BackendHealth {
  status: string
  version: string
}

interface AppState {
  backendStatus: BackendStatus
  backendVersion: string | null
  setBackendHealth: (health: BackendHealth | null) => void
}

/** 应用级全局状态（示例：保存后端连接状态） */
export const useAppStore = create<AppState>((set) => ({
  backendStatus: 'checking',
  backendVersion: null,
  setBackendHealth: (health) =>
    set(
      health && health.status === 'ok'
        ? { backendStatus: 'connected', backendVersion: health.version }
        : { backendStatus: 'disconnected', backendVersion: null }
    )
}))
