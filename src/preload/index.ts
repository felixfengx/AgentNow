import { contextBridge } from 'electron'

/** 后端地址。渲染进程拿到后直接用 fetch/axios 请求，不经过主进程 IPC 转发 */
const backendUrl = 'http://127.0.0.1:8765'

const api = {
  backendUrl
} as const

export type LogiAgentApi = typeof api

if (process.contextIsolated) {
  contextBridge.exposeInMainWorld('logiAgent', api)
} else {
  // 兜底：未开启 contextIsolation 时直接挂到 window
  ;(window as unknown as { logiAgent: LogiAgentApi }).logiAgent = api
}
