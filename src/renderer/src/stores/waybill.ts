import { create } from 'zustand'
import type { WaybillQueryRequest, WaybillQueryResponse } from '@/api/waybills'

interface WaybillUiState {
  loginOpen: boolean
  loginIntent: 'query' | 'account'
  resultOpen: boolean
  querying: boolean
  error: string | null
  result: WaybillQueryResponse | null
  lastQuery: Partial<WaybillQueryRequest>
  openLogin: (intent?: 'query' | 'account') => void
  closeLogin: () => void
  showResult: (result: WaybillQueryResponse) => void
  closeResult: () => void
  setQuerying: (querying: boolean) => void
  setError: (error: string | null) => void
  setLastQuery: (query: Partial<WaybillQueryRequest>) => void
}

export const useWaybillStore = create<WaybillUiState>((set) => ({
  loginOpen: false,
  loginIntent: 'query',
  resultOpen: false,
  querying: false,
  error: null,
  result: null,
  lastQuery: {},
  openLogin: (loginIntent = 'query') => set({ loginOpen: true, loginIntent, error: null }),
  closeLogin: () => set({ loginOpen: false, error: null }),
  showResult: (result) => set({ result, resultOpen: true, loginOpen: false, error: null }),
  closeResult: () => set({ resultOpen: false }),
  setQuerying: (querying) => set({ querying }),
  setError: (error) => set({ error }),
  setLastQuery: (lastQuery) => set({ lastQuery })
}))

function rememberQuery(payload: WaybillQueryResponse): void {
  if (payload.query) {
    useWaybillStore.getState().setLastQuery(payload.query)
  }
}

function parseWaybillToolResult(result: unknown): WaybillQueryResponse | null {
  if (!result) return null
  if (typeof result === 'string') {
    try {
      return parseWaybillToolResult(JSON.parse(result) as unknown)
    } catch {
      return null
    }
  }
  if (typeof result !== 'object') return null
  const payload = result as WaybillQueryResponse
  if (payload.status === 'ok' || payload.status === 'need_login' || payload.status === 'error') {
    return payload
  }
  return null
}

export function handleWaybillToolResult(toolName: string, result: unknown): void {
  if (toolName !== 'query_waybills') return
  const payload = parseWaybillToolResult(result)
  if (!payload) return
  rememberQuery(payload)
  if (payload.status === 'need_login') {
    useWaybillStore.getState().openLogin()
    return
  }
  if (payload.status === 'ok') {
    useWaybillStore.getState().showResult(payload)
    return
  }
  if (payload.status === 'error') {
    useWaybillStore.getState().setError(payload.message || '运单查询失败')
  }
}
