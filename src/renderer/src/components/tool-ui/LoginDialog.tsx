import { useState, type FormEvent } from 'react'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle
} from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'
import { useWaybillQuery } from '@/hooks/useWaybillQuery'
import { useWaybillStore } from '@/stores/waybill'

export function LoginDialog(): React.JSX.Element {
  const loginOpen = useWaybillStore((s) => s.loginOpen)
  const closeLogin = useWaybillStore((s) => s.closeLogin)
  const querying = useWaybillStore((s) => s.querying)
  const error = useWaybillStore((s) => s.error)
  const { loginAndQuery } = useWaybillQuery()
  const [phone, setPhone] = useState('')
  const [messageCode, setMessageCode] = useState('')

  const onSubmit = (event: FormEvent<HTMLFormElement>): void => {
    event.preventDefault()
    void loginAndQuery(phone.trim(), messageCode.trim())
  }

  return (
    <Dialog open={loginOpen} onOpenChange={(open) => !open && closeLogin()}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>登录后查询运单</DialogTitle>
          <DialogDescription>请输入手机号和短信验证码，登录成功后会自动查询运单。</DialogDescription>
        </DialogHeader>
        <form className="space-y-3" onSubmit={onSubmit}>
          <label className="block space-y-1.5 text-sm">
            <span>手机号</span>
            <Input
              value={phone}
              onChange={(event) => setPhone(event.target.value)}
              inputMode="numeric"
              autoComplete="tel"
              placeholder="请输入手机号"
              maxLength={11}
            />
          </label>
          <label className="block space-y-1.5 text-sm">
            <span>验证码</span>
            <Input
              value={messageCode}
              onChange={(event) => setMessageCode(event.target.value)}
              inputMode="numeric"
              autoComplete="one-time-code"
              placeholder="请输入验证码"
              maxLength={8}
            />
          </label>
          {error ? <p className="text-sm text-destructive">{error}</p> : null}
          <DialogFooter>
            <Button type="button" variant="outline" onClick={closeLogin} disabled={querying}>
              取消
            </Button>
            <Button type="submit" disabled={querying || !phone.trim() || !messageCode.trim()}>
              {querying ? '登录中…' : '登录并查询'}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}
