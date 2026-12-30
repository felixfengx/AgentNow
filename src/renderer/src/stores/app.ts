import { create } from 'zustand'

/** 后端连接状态 */
export type BackendStatus = 'checking' | 'connected' | 'disconnected'

export interface BackendHealth {
  status: string
  version: string
}

export type Theme = 'light' | 'dark'

const THEME_KEY = 'agent-now-theme'

function readTheme(): Theme {
  return localStorage.getItem(THEME_KEY) === 'dark' ? 'dark' : 'light'
}

interface AppState {
  backendStatus: BackendStatus
  backendVersion: string | null
  setBackendHealth: (health: BackendHealth | null) => void
  theme: Theme
  toggleTheme: () => void
}

/** 应用级全局状态：后端连接状态和界面主题 */
export const useAppStore = create<AppState>((set, get) => ({
  backendStatus: 'checking',
  backendVersion: null,
  setBackendHealth: (health) =>
    set(
      health && health.status === 'ok'
        ? { backendStatus: 'connected', backendVersion: health.version }
        : { backendStatus: 'disconnected', backendVersion: null }
    ),
  theme: readTheme(),
  toggleTheme: () => {
    const theme: Theme = get().theme === 'dark' ? 'light' : 'dark'
    localStorage.setItem(THEME_KEY, theme)
    set({ theme })
  }
}))
