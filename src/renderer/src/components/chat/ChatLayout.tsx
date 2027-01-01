import { useEffect, useState, type CSSProperties, type ReactNode } from 'react'
import {
  AssistantRuntimeProvider,
  AuiConfig,
  Suggestions,
  useAui,
  useAuiState,
  type AssistantRuntime
} from '@assistant-ui/react'
import { ChevronRightIcon, KeyboardIcon, MoonIcon, SunIcon } from 'lucide-react'
import { ThreadList } from '@/components/chat/assistant-ui/elements/thread-list.aui'
import { Thread, type ThreadComponents } from '@/components/chat/assistant-ui/elements/thread.aui'
import { WaybillQueryHost } from '@/components/tool-ui/WaybillQueryHost'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger
} from '@/components/ui/dialog'
import {
  Sidebar,
  SidebarContent,
  SidebarFooter,
  SidebarHeader,
  SidebarInset,
  SidebarProvider,
  SidebarRail,
  SidebarTrigger,
  useSidebar
} from '@/components/ui/sidebar'
import { useAppStore } from '@/stores/app'

const CHAT_CONFIG = AuiConfig({
  suggestions: Suggestions([
    { title: '查询运单', label: '查看待提货、在途和已完成的运单', prompt: '查询当前待提货的运单' },
    {
      title: '整理信息',
      label: '提炼重点，形成清晰的行动清单',
      prompt: '请帮我整理以下信息，提炼重点和待办事项：\n'
    },
    {
      title: '起草文案',
      label: '写邮件、工作汇报或沟通内容',
      prompt: '请帮我起草一封工作邮件，背景和要求如下：\n'
    }
  ])
})

function Welcome(): React.JSX.Element {
  return (
    <div className="workspace-welcome">
      <p className="workspace-eyebrow">你的工作，从这里继续</p>
      <h1>今天需要处理什么？</h1>
      <p>查询业务信息、整理工作内容，或直接描述你的任务。</p>
    </div>
  )
}

function ComposerHint(): React.JSX.Element {
  return (
    <span className="composer-hint">
      <span className="composer-context">AgentNow</span>
      <span className="hidden sm:inline">Shift + Enter 换行</span>
    </span>
  )
}

const THREAD_COMPONENTS: ThreadComponents = { Welcome, ComposerExtra: ComposerHint }

function Shortcuts(): React.JSX.Element {
  return (
    <Dialog>
      <DialogTrigger asChild>
        <Button variant="ghost" size="icon-sm" aria-label="键盘快捷键" title="键盘快捷键">
          <KeyboardIcon />
        </Button>
      </DialogTrigger>
      <DialogContent className="sm:max-w-sm">
        <DialogHeader>
          <DialogTitle>键盘快捷键</DialogTitle>
          <DialogDescription>在 macOS 上使用 ⌘ 代替 Ctrl。</DialogDescription>
        </DialogHeader>
        <dl className="shortcut-list">
          {[
            ['新建对话', 'Ctrl + Shift + O'],
            ['搜索会话', 'Ctrl + K'],
            ['切换侧边栏', 'Ctrl + B'],
            ['发送消息', 'Enter'],
            ['消息换行', 'Shift + Enter']
          ].map(([label, keys]) => (
            <div key={label}>
              <dt>{label}</dt>
              <dd>
                <kbd>{keys}</kbd>
              </dd>
            </div>
          ))}
        </dl>
      </DialogContent>
    </Dialog>
  )
}

function WorkspaceHeader({ status }: { status: ReactNode }): React.JSX.Element {
  const title = useAuiState(
    (s) => s.threads.threadItems.find((item) => item.id === s.threads.mainThreadId)?.title
  )
  const running = useAuiState((s) => s.thread.isRunning)
  return (
    <header className="workspace-header">
      <SidebarTrigger title="切换侧边栏（Ctrl + B）" />
      <span className="hidden shrink-0 text-muted-foreground sm:inline">工作区</span>
      <ChevronRightIcon
        className="hidden size-3.5 shrink-0 text-muted-foreground sm:block"
        aria-hidden
      />
      <span className="min-w-0 truncate font-medium" title={title || '新对话'}>
        {title || '新对话'}
      </span>
      {running && (
        <span className="hidden shrink-0 text-xs text-muted-foreground sm:inline" role="status">
          正在处理…
        </span>
      )}
      <div className="ms-auto flex shrink-0 items-center gap-1">
        {status}
        <Shortcuts />
        <ThemeToggle />
      </div>
    </header>
  )
}

/** Navigation shortcuts work even while the sidebar is collapsed. */
function WorkspaceShortcuts(): null {
  const aui = useAui()
  const { setOpen, setOpenMobile, isMobile } = useSidebar()
  const threadId = useAuiState((s) => s.threads.mainThreadId)
  useEffect(() => {
    setOpenMobile(false)
  }, [threadId, setOpenMobile])
  useEffect(() => {
    let frame = 0
    const handleKeyDown = (event: KeyboardEvent): void => {
      if (event.isComposing || !(event.ctrlKey || event.metaKey) || event.altKey) return
      // Do not change the conversation underneath a login/confirmation dialog.
      if (document.querySelector('[role="dialog"], [role="alertdialog"]')) return
      if (event.shiftKey && event.key.toLowerCase() === 'o') {
        event.preventDefault()
        void aui.threads().switchToNewThread()
      } else if (!event.shiftKey && event.key.toLowerCase() === 'k') {
        event.preventDefault()
        if (isMobile) setOpenMobile(true)
        else setOpen(true)
        frame = requestAnimationFrame(() => {
          document
            .querySelector<HTMLInputElement>('[data-slot="aui_thread-list-search"] input')
            ?.focus()
        })
      }
    }
    window.addEventListener('keydown', handleKeyDown)
    return () => {
      cancelAnimationFrame(frame)
      window.removeEventListener('keydown', handleKeyDown)
    }
  }, [aui, isMobile, setOpen, setOpenMobile])
  return null
}

function ThemeToggle(): React.JSX.Element {
  const theme = useAppStore((s) => s.theme)
  const toggleTheme = useAppStore((s) => s.toggleTheme)

  useEffect(() => {
    document.documentElement.classList.toggle('dark', theme === 'dark')
  }, [theme])

  const label = theme === 'dark' ? '切换到浅色模式' : '切换到深色模式'
  return (
    <Button variant="ghost" size="icon-sm" onClick={toggleTheme} aria-label={label} title={label}>
      {theme === 'dark' ? <SunIcon /> : <MoonIcon />}
    </Button>
  )
}

interface ChatLayoutProps {
  runtime: AssistantRuntime
  headerStatus: ReactNode
  footer: ReactNode
}

export function ChatLayout({ runtime, headerStatus, footer }: ChatLayoutProps): React.JSX.Element {
  const [sidebarOpen, setSidebarOpen] = useState(() => {
    try {
      return localStorage.getItem('agent-now-sidebar') !== 'closed'
    } catch {
      return true
    }
  })
  const onSidebarChange = (open: boolean): void => {
    setSidebarOpen(open)
    try {
      localStorage.setItem('agent-now-sidebar', open ? 'open' : 'closed')
    } catch {
      /* Optional preference. */
    }
  }
  return (
    <AssistantRuntimeProvider runtime={runtime} config={CHAT_CONFIG}>
      <SidebarProvider
        className="workspace h-svh overflow-hidden"
        style={{ '--sidebar-width': '15.5rem' } as CSSProperties}
        open={sidebarOpen}
        onOpenChange={onSidebarChange}
      >
        <WorkspaceShortcuts />
        <Sidebar>
          <SidebarHeader className="px-4 py-3">
            <div className="workspace-brand">
              <span className="workspace-monogram" aria-hidden>
                A
              </span>
              <div>
                <span className="workspace-wordmark">AgentNow</span>
                <p className="text-xs text-muted-foreground">个人工作区</p>
              </div>
            </div>
          </SidebarHeader>
          <SidebarContent className="overflow-hidden px-3">
            <ThreadList />
          </SidebarContent>
          <SidebarFooter className="border-t border-sidebar-border p-2">{footer}</SidebarFooter>
          <SidebarRail />
        </Sidebar>
        <SidebarInset className="h-svh min-w-0 overflow-hidden">
          <WorkspaceHeader status={headerStatus} />
          <div className="min-h-0 flex-1">
            <Thread components={THREAD_COMPONENTS} />
          </div>
          <WaybillQueryHost />
        </SidebarInset>
      </SidebarProvider>
    </AssistantRuntimeProvider>
  )
}
