import { ApiError } from '@/api/http'
import { loginWithCode } from '@/api/auth'
import { queryWaybills } from '@/api/waybills'
import { useAuthStore } from '@/stores/auth'
import { useWaybillStore } from '@/stores/waybill'

function readErrorMessage(error: unknown, fallback: string): string {
  if (error instanceof ApiError) {
    const detail = error.detail
    if (detail && typeof detail === 'object' && 'detail' in detail) {
      const value = (detail as { detail?: unknown }).detail
      if (typeof value === 'string' && value.trim()) return value
    }
    return error.message || fallback
  }
  return error instanceof Error ? error.message : fallback
}

export function useWaybillQuery(): {
  loginAndQuery: (phone: string, messageCode: string, continueQuery?: boolean) => Promise<void>
  queryNow: () => Promise<void>
} {
  const setQuerying = useWaybillStore((s) => s.setQuerying)
  const setError = useWaybillStore((s) => s.setError)
  const showResult = useWaybillStore((s) => s.showResult)
  const openLogin = useWaybillStore((s) => s.openLogin)
  const closeLogin = useWaybillStore((s) => s.closeLogin)

  const queryNow = async (): Promise<void> => {
    setQuerying(true)
    setError(null)
    try {
      const result = await queryWaybills(useWaybillStore.getState().lastQuery)
      if (result.query) {
        useWaybillStore.getState().setLastQuery(result.query)
      }
      if (result.status === 'need_login') {
        openLogin()
        return
      }
      if (result.status === 'error') {
        setError(result.message || '运单查询失败')
        return
      }
      showResult(result)
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) {
        useAuthStore.getState().setSession({ logged_in: false, phone_masked: '' })
        openLogin()
        return
      }
      setError(readErrorMessage(error, '运单查询失败'))
    } finally {
      setQuerying(false)
    }
  }

  const loginAndQuery = async (
    phone: string,
    messageCode: string,
    continueQuery = true
  ): Promise<void> => {
    if (useWaybillStore.getState().querying) return
    setQuerying(true)
    setError(null)
    try {
      const session = await loginWithCode({ phone, message_code: messageCode })
      useAuthStore.getState().setSession(session)
      closeLogin()
      if (continueQuery) await queryNow()
    } catch (error) {
      setError(readErrorMessage(error, '登录失败'))
    } finally {
      setQuerying(false)
    }
  }

  return { loginAndQuery, queryNow }
}
