import { useState } from 'react'
import {
  ChevronRightIcon,
  ChevronsUpDownIcon,
  Loader2Icon,
  LogOutIcon,
  UserRoundIcon
} from 'lucide-react'
import { Button } from '@/components/ui/button'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuGroup,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger
} from '@/components/ui/dropdown-menu'
import { useSidebar } from '@/components/ui/sidebar'
import { useBizSession } from '@/hooks/useBizSession'
import { useAuthStore } from '@/stores/auth'
import { useWaybillStore } from '@/stores/waybill'

const accountTriggerClass =
  'account-trigger h-auto w-full cursor-pointer justify-start gap-2.5 rounded-lg border border-sidebar-border bg-background px-2 py-2 text-left shadow-xs hover:border-ring/30 hover:bg-sidebar-accent hover:shadow-sm active:bg-sidebar-accent data-[state=open]:border-ring/30 data-[state=open]:bg-sidebar-accent data-[state=open]:shadow-sm'

export function UserSessionFooter(): React.JSX.Element {
  const loggedIn = useAuthStore((s) => s.loggedIn)
  const phoneMasked = useAuthStore((s) => s.phoneMasked)
  const { logout } = useBizSession()
  const { setOpenMobile } = useSidebar()
  const openLogin = useWaybillStore((s) => s.openLogin)
  const querying = useWaybillStore((s) => s.querying)
  const [leaving, setLeaving] = useState(false)
  const [error, setError] = useState('')
  const onLogout = async (): Promise<void> => {
    setLeaving(true)
    setError('')
    try {
      await logout()
    } catch {
      setError('退出失败，请重试')
    } finally {
      setLeaving(false)
    }
  }

  if (!loggedIn) {
    return (
      <Button
        variant="ghost"
        className={accountTriggerClass}
        data-account-trigger
        aria-label="登录业务账号"
        disabled={querying}
        onClick={() => {
          setOpenMobile(false)
          openLogin('account')
        }}
      >
        <span className="session-avatar">
          <UserRoundIcon aria-hidden />
        </span>
        <span className="flex min-w-0 flex-1 flex-col gap-0.5">
          <span className="text-sm font-medium">登录账号</span>
          <span className="text-xs font-normal text-muted-foreground">连接业务，保留当前会话</span>
        </span>
        <ChevronRightIcon className="text-muted-foreground" aria-hidden />
      </Button>
    )
  }

  return (
    <div className="flex flex-col gap-2">
      <DropdownMenu>
        <DropdownMenuTrigger asChild>
          <Button
            variant="ghost"
            className={accountTriggerClass}
            data-account-trigger
            disabled={leaving || querying}
            aria-label="账号菜单"
          >
            <span className="session-avatar">
              <UserRoundIcon aria-hidden />
            </span>
            <span className="flex min-w-0 flex-1 flex-col gap-0.5">
              <span className="truncate text-sm font-medium">{phoneMasked || '当前用户'}</span>
              <span className="text-xs font-normal text-muted-foreground">
                {leaving ? '正在退出…' : '业务账号已连接'}
              </span>
            </span>
            {leaving ? (
              <Loader2Icon className="animate-spin motion-reduce:animate-none" />
            ) : (
              <ChevronsUpDownIcon className="text-muted-foreground" />
            )}
          </Button>
        </DropdownMenuTrigger>
        <DropdownMenuContent
          side="top"
          align="start"
          sideOffset={8}
          className="w-[var(--radix-dropdown-menu-trigger-width)] min-w-52"
        >
          <DropdownMenuGroup>
            <DropdownMenuLabel>业务账号 · {phoneMasked || '已登录'}</DropdownMenuLabel>
          </DropdownMenuGroup>
          <DropdownMenuSeparator />
          <DropdownMenuGroup>
            <DropdownMenuItem variant="destructive" onSelect={() => void onLogout()}>
              <LogOutIcon />
              退出登录
            </DropdownMenuItem>
          </DropdownMenuGroup>
        </DropdownMenuContent>
      </DropdownMenu>
      {error && (
        <p role="alert" className="text-xs text-destructive">
          {error}
        </p>
      )}
    </div>
  )
}
