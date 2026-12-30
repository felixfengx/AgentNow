import { useEffect } from 'react'
import { Badge } from '@/components/ui/badge'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { fetchHealth } from '@/api/http'
import { useAppStore, type BackendStatus } from '@/stores/app'

const POLL_INTERVAL_MS = 2000

const STATUS_TEXT: Record<BackendStatus, string> = {
  checking: '检测中',
  connected: '已连接',
  disconnected: '未连接'
}

function App(): React.JSX.Element {
  const backendStatus = useAppStore((s) => s.backendStatus)
  const backendVersion = useAppStore((s) => s.backendVersion)
  const setBackendHealth = useAppStore((s) => s.setBackendHealth)

  // 启动时轮询 /api/health，显示后端连接状态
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

  return (
    <main className="flex min-h-screen items-center justify-center bg-muted/40 p-6">
      <Card className="w-full max-w-md">
        <CardHeader>
          <CardTitle className="text-2xl">logi-agent</CardTitle>
          <CardDescription>桌面 Agent 客户端 · 项目初始化完成</CardDescription>
        </CardHeader>
        <CardContent className="flex items-center justify-between">
          <span className="text-sm text-muted-foreground">后端连接状态</span>
          <Badge variant={backendStatus === 'connected' ? 'default' : 'secondary'}>
            {STATUS_TEXT[backendStatus]}
            {backendStatus === 'connected' && backendVersion ? ` · v${backendVersion}` : ''}
          </Badge>
        </CardContent>
      </Card>
    </main>
  )
}

export default App
