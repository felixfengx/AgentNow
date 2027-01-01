import { useId, useState, type FormEvent } from 'react'
import { Loader2Icon } from 'lucide-react'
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
import { Field, FieldError, FieldGroup, FieldLabel } from '@/components/ui/field'
import { useWaybillQuery } from '@/hooks/useWaybillQuery'
import { useWaybillStore } from '@/stores/waybill'

function LoginForm(): React.JSX.Element {
  const phoneId = useId()
  const codeId = useId()
  const loginIntent = useWaybillStore((s) => s.loginIntent)
  const closeLogin = useWaybillStore((s) => s.closeLogin)
  const querying = useWaybillStore((s) => s.querying)
  const error = useWaybillStore((s) => s.error)
  const setError = useWaybillStore((s) => s.setError)
  const { loginAndQuery } = useWaybillQuery()
  const [phone, setPhone] = useState('')
  const [messageCode, setMessageCode] = useState('')
  const [touched, setTouched] = useState({ phone: false, code: false })
  const validPhone = /^1\d{10}$/.test(phone.trim())
  const validCode = /^\d{4,8}$/.test(messageCode.trim())
  const phoneError = touched.phone && !validPhone
  const codeError = touched.code && !validCode

  const onSubmit = (event: FormEvent<HTMLFormElement>): void => {
    event.preventDefault()
    if (querying) return
    setTouched({ phone: true, code: true })
    if (!validPhone || !validCode) {
      event.currentTarget
        .querySelector<HTMLInputElement>(!validPhone ? '[name="phone"]' : '[name="message-code"]')
        ?.focus()
      return
    }
    void loginAndQuery(phone.trim(), messageCode.trim(), loginIntent === 'query')
  }

  return (
    <form className="flex flex-col gap-4" noValidate onSubmit={onSubmit} aria-busy={querying}>
      <FieldGroup className="gap-3.5">
        <Field className="gap-1.5" data-invalid={phoneError} data-disabled={querying}>
          <FieldLabel htmlFor={phoneId}>手机号</FieldLabel>
          <Input
            id={phoneId}
            name="phone"
            type="tel"
            value={phone}
            disabled={querying}
            onChange={(event) => {
              setPhone(event.target.value)
              setError(null)
            }}
            onBlur={() => setTouched((value) => ({ ...value, phone: true }))}
            inputMode="numeric"
            autoComplete="tel"
            placeholder="请输入 11 位手机号"
            maxLength={11}
            className="h-10"
            required
            aria-invalid={phoneError}
            aria-describedby={phoneError ? `${phoneId}-error` : undefined}
          />
          {phoneError && <FieldError id={`${phoneId}-error`}>请输入正确的 11 位手机号</FieldError>}
        </Field>
        <Field className="gap-1.5" data-invalid={codeError} data-disabled={querying}>
          <FieldLabel htmlFor={codeId}>短信验证码</FieldLabel>
          <Input
            id={codeId}
            name="message-code"
            value={messageCode}
            disabled={querying}
            onChange={(event) => {
              setMessageCode(event.target.value)
              setError(null)
            }}
            onBlur={() => setTouched((value) => ({ ...value, code: true }))}
            inputMode="numeric"
            autoComplete="one-time-code"
            placeholder="请输入已收到的验证码"
            maxLength={8}
            className="h-10"
            required
            aria-invalid={codeError}
            aria-describedby={codeError ? `${codeId}-error` : undefined}
          />
          {codeError && <FieldError id={`${codeId}-error`}>验证码应为 4–8 位数字</FieldError>}
        </Field>
      </FieldGroup>
      {error && (
        <FieldError className="rounded-md border border-destructive/20 bg-destructive/5 p-3 break-words">
          {error}
        </FieldError>
      )}
      <DialogFooter className="gap-2 border-t pt-3">
        <Button type="button" variant="outline" onClick={closeLogin} disabled={querying}>
          取消
        </Button>
        <Button type="submit" disabled={querying} className="min-w-28">
          {querying && (
            <Loader2Icon
              className="animate-spin motion-reduce:animate-none"
              data-icon="inline-start"
            />
          )}
          {querying ? '正在登录…' : loginIntent === 'query' ? '登录并查询' : '登录'}
        </Button>
      </DialogFooter>
    </form>
  )
}

export function LoginDialog(): React.JSX.Element {
  const loginOpen = useWaybillStore((s) => s.loginOpen)
  const loginIntent = useWaybillStore((s) => s.loginIntent)
  const closeLogin = useWaybillStore((s) => s.closeLogin)
  const querying = useWaybillStore((s) => s.querying)

  return (
    <Dialog
      open={loginOpen}
      onOpenChange={(open) => {
        if (!open && !querying) closeLogin()
      }}
    >
      <DialogContent className="gap-4 sm:max-w-[420px]" showCloseButton={!querying}>
        <DialogHeader className="gap-1.5 pr-10 text-left">
          <DialogTitle>{loginIntent === 'query' ? '登录后继续查询' : '登录业务账号'}</DialogTitle>
          <DialogDescription className="leading-6">
            {loginIntent === 'query'
              ? '使用手机号和短信验证码登录，成功后继续本次运单查询。'
              : '登录后可查询业务信息，本机聊天记录会保留。'}
          </DialogDescription>
        </DialogHeader>
        <LoginForm />
      </DialogContent>
    </Dialog>
  )
}
