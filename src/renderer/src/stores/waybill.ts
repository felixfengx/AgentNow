import { create } from 'zustand'
import type { WaybillQueryResponse } from '@/api/waybills'

interface WaybillUiState {
  loginOpen: boolean
  resultOpen: boolean
  querying: boolean
  error: string | null
  result: WaybillQueryResponse | null
  openLogin: () => void
  closeLogin: () => void
  showResult: (result: WaybillQueryResponse) => void
  closeResult: () => void
  setQuerying: (querying: boolean) => void
  setError: (error: string | null) => void
}

export const useWaybillStore = create<WaybillUiState>((set) => ({
  loginOpen: false,
  resultOpen: false,
  querying: false,
  error: null,
  result: null,
  openLogin: () => set({ loginOpen: true, error: null }),
  closeLogin: () => set({ loginOpen: false }),
  showResult: (result) => set({ result, resultOpen: true, loginOpen: false, error: null }),
  closeResult: () => set({ resultOpen: false }),
  setQuerying: (querying) => set({ querying }),
  setError: (error) => set({ error })
}))

export function handleWaybillToolResult(toolName: string, result: unknown): void {
  if (toolName !== 'query_waybills' || !result || typeof result !== 'object') return
  const payload = result as WaybillQueryResponse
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
