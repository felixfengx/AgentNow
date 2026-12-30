import { useEffect, type ReactNode } from 'react'
import {
  AssistantRuntimeProvider,
  AuiConfig,
  Suggestions,
  type AssistantRuntime
} from '@assistant-ui/react'
import { MoonIcon, SparklesIcon, SunIcon } from 'lucide-react'
import { ThreadList } from '@/components/chat/assistant-ui/elements/thread-list.aui'
import { Thread, type ThreadComponents } from '@/components/chat/assistant-ui/elements/thread.aui'
import { WaybillQueryHost } from '@/components/tool-ui/WaybillQueryHost'
import { Button } from '@/components/ui/button'
import { Separator } from '@/components/ui/separator'
import {
  Sidebar,
  SidebarContent,
  SidebarFooter,
  SidebarHeader,
  SidebarInset,
  SidebarProvider,
  SidebarRail,
  SidebarTrigger
} from '@/components/ui/sidebar'
import { useAppStore } from '@/stores/app'

const CHAT_CONFIG = AuiConfig({
  suggestions: Suggestions([
    { title: '整理思路', label: '把零散想法写成提纲', prompt: '帮我把一个想法整理成清晰的提纲' },
    { title: '撰写邮件', label: '起草一封工作邮件', prompt: '帮我起草一封简洁得体的工作邮件' },
    {
      title: '解释概念',
      label: '用通俗语言讲清楚',
      prompt: '用通俗易懂的方式解释一下什么是 AI Agent'
    },
    { title: '制定计划', label: '安排今天的工作', prompt: '帮我制定一份高效的今日工作计划' },
    { title: '查询运单', label: '查看当前待提货运单', prompt: '查询运单' }
  ])
})

function BrandMark({ className = 'size-8' }: { className?: string }): React.JSX.Element {
  return (
    <span
      className={`flex shrink-0 items-center justify-center rounded-lg bg-linear-to-br from-primary to-brand-teal text-white shadow-sm ${className}`}
    >
      <SparklesIcon className="size-1/2" />
    </span>
  )
}

function Welcome(): React.JSX.Element {
  return (
    <div className="mb-8 flex animate-in flex-col items-center gap-3 px-2 text-center duration-300 fade-in slide-in-from-bottom-2 motion-reduce:animate-none">
      <BrandMark className="size-12" />
      <h1 className="text-2xl font-semibold tracking-tight">你好，今天想聊点什么？</h1>
      <p className="text-sm text-muted-foreground">在下方输入问题，或从推荐话题开始</p>
    </div>
  )
}

function ComposerHint(): React.JSX.Element {
  return <span className="ps-2 text-xs text-muted-foreground">Shift + Enter 换行</span>
}

const THREAD_COMPONENTS: ThreadComponents = { Welcome, ComposerExtra: ComposerHint }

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
  return (
    <AssistantRuntimeProvider runtime={runtime} config={CHAT_CONFIG}>
      <SidebarProvider className="h-svh overflow-hidden">
        <Sidebar>
          <SidebarHeader className="px-3 pt-3">
            <div className="flex items-center gap-2.5">
              <BrandMark />
              <div className="flex flex-col leading-tight">
                <span className="font-semibold">AgentNow</span>
                <span className="text-xs text-muted-foreground">智能助手</span>
              </div>
            </div>
          </SidebarHeader>
          <SidebarContent className="px-3 py-2">
            <ThreadList />
          </SidebarContent>
          <SidebarFooter className="border-t border-sidebar-border px-3 py-2.5">
            {footer}
          </SidebarFooter>
          <SidebarRail />
        </Sidebar>
        <SidebarInset className="h-svh min-w-0 overflow-hidden">
          <header className="flex h-12 shrink-0 items-center gap-2 border-b px-3">
            <SidebarTrigger />
            <Separator orientation="vertical" className="data-[orientation=vertical]:h-4" />
            <span className="text-sm font-medium">对话</span>
            <div className="ms-auto flex items-center gap-2">
              {headerStatus}
              <ThemeToggle />
            </div>
          </header>
          <div className="min-h-0 flex-1">
            <Thread components={THREAD_COMPONENTS} />
          </div>
          <WaybillQueryHost />
        </SidebarInset>
      </SidebarProvider>
    </AssistantRuntimeProvider>
  )
}
