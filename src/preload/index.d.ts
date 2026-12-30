import type { LogiAgentApi } from './index'

declare global {
  interface Window {
    /** 由 preload 通过 contextBridge 暴露 */
    logiAgent?: LogiAgentApi
  }
}

export {}
