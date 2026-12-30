import { Button } from '@/components/ui/button'
import { useBizSession } from '@/hooks/useBizSession'
import { useAuthStore } from '@/stores/auth'

export function UserSessionFooter(): React.JSX.Element {
  const loggedIn = useAuthStore((s) => s.loggedIn)
  const phoneMasked = useAuthStore((s) => s.phoneMasked)
  const { logout } = useBizSession()

  if (!loggedIn) {
    return <p className="text-xs text-muted-foreground">未登录</p>
  }

  return (
    <div className="flex items-center justify-between gap-2">
      <div className="min-w-0">
        <p className="text-xs text-muted-foreground">已登录</p>
        <p className="truncate text-sm font-medium">{phoneMasked || '当前用户'}</p>
      </div>
      <Button type="button" variant="outline" size="sm" onClick={() => void logout()}>
        退出登录
      </Button>
    </div>
  )
}
