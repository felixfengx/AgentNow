import { useEffect } from 'react'
import { fetchSession, logoutSession } from '@/api/auth'
import { useAppStore } from '@/stores/app'
import { useAuthStore } from '@/stores/auth'
import { useWaybillStore } from '@/stores/waybill'

export function useBizSession(): {
  logout: () => Promise<void>
} {
  const setSession = useAuthStore((s) => s.setSession)
  const backendStatus = useAppStore((s) => s.backendStatus)

  useEffect(() => {
    if (backendStatus !== 'connected') return
    const controller = new AbortController()
    void fetchSession(controller.signal)
      .then((session) => setSession(session))
      .catch(() => setSession({ logged_in: false, phone_masked: '' }))
    return () => controller.abort()
  }, [backendStatus, setSession])

  const logout = async (): Promise<void> => {
    const session = await logoutSession()
    setSession(session.logged_in ? session : { logged_in: false, phone_masked: '' })
    useWaybillStore.getState().closeLogin()
    useWaybillStore.getState().closeResult()
    useWaybillStore.getState().setLastQuery({})
    useWaybillStore.getState().setError(null)
  }

  return { logout }
}
