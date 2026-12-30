import { useEffect } from 'react'
import { fetchHealth } from '@/api/http'
import { useAppStore } from '@/stores/app'

const POLL_INTERVAL_MS = 2000

/** 轮询 /api/health，把后端连接状态写入全局 store */
export function useBackendHealth(): void {
  const setBackendHealth = useAppStore((s) => s.setBackendHealth)

  useEffect(() => {
    let disposed = false
    const controller = new AbortController()

    const check = async (): Promise<void> => {
      try {
        const health = await fetchHealth(controller.signal)
        if (!disposed) setBackendHealth(health)
      } catch {
        if (!disposed) setBackendHealth(null)
      }
    }

    void check()
    const timer = window.setInterval(() => void check(), POLL_INTERVAL_MS)
    return () => {
      disposed = true
      controller.abort()
      window.clearInterval(timer)
    }
  }, [setBackendHealth])
}
