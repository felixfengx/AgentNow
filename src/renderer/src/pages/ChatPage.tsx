import { ChatLayout } from '@/components/chat/ChatLayout'
import { UserSessionFooter } from '@/components/chat/UserSessionFooter'
import { Tooltip, TooltipContent, TooltipTrigger } from '@/components/ui/tooltip'
import { useAgentStream } from '@/hooks/useAgentStream'
import { useBackendHealth } from '@/hooks/useBackendHealth'
import { cn } from '@/lib/utils'
import { useAppStore, type BackendStatus } from '@/stores/app'

const STATUS_TEXT: Record<BackendStatus, string> = {
  checking: '连接中',
  connected: '服务可用',
  disconnected: '服务离线'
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
    <Tooltip>
      <TooltipTrigger asChild>
        <span
          tabIndex={0}
          role="status"
          className="me-2 flex items-center gap-1.5 rounded-sm text-xs text-muted-foreground focus-visible:outline-2 focus-visible:outline-ring"
        >
          <span aria-hidden className={cn('size-1.5 rounded-full', STATUS_DOT[backendStatus])} />
          <span className="sr-only sm:not-sr-only">{STATUS_TEXT[backendStatus]}</span>
        </span>
      </TooltipTrigger>
      <TooltipContent>
        {backendStatus === 'connected'
          ? `本地服务已连接${backendVersion ? ` · v${backendVersion}` : ''}`
          : backendStatus === 'checking'
            ? '正在连接本地服务'
            : '未连接到本地服务，请检查后端是否启动'}
      </TooltipContent>
    </Tooltip>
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
