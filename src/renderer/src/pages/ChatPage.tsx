import { ChatLayout } from '@/components/chat/ChatLayout'
import { UserSessionFooter } from '@/components/chat/UserSessionFooter'
import { Badge } from '@/components/ui/badge'
import { useAgentStream } from '@/hooks/useAgentStream'
import { useBackendHealth } from '@/hooks/useBackendHealth'
import { cn } from '@/lib/utils'
import { useAppStore, type BackendStatus } from '@/stores/app'

const STATUS_TEXT: Record<BackendStatus, string> = {
  checking: '检测中',
  connected: '已连接',
  disconnected: '未连接'
}

const STATUS_DOT: Record<BackendStatus, string> = {
  checking: 'bg-brand-amber',
  connected: 'bg-brand-teal',
  disconnected: 'bg-destructive'
}

function BackendStatusBadge(): React.JSX.Element {
  const backendStatus = useAppStore((s) => s.backendStatus)
  const backendVersion = useAppStore((s) => s.backendVersion)

  return (
    <Badge variant="outline" className="gap-1.5 text-xs font-normal text-muted-foreground">
      <span className={cn('size-1.5 rounded-full', STATUS_DOT[backendStatus])} />
      后端服务 · {STATUS_TEXT[backendStatus]}
      {backendStatus === 'connected' && backendVersion ? ` · v${backendVersion}` : ''}
    </Badge>
  )
}

export function ChatPage(): React.JSX.Element {
  useBackendHealth()
  const runtime = useAgentStream()
  return (
    <ChatLayout
      runtime={runtime}
      headerStatus={<BackendStatusBadge />}
      footer={<UserSessionFooter />}
    />
  )
}
