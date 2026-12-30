import { LoginDialog } from '@/components/tool-ui/LoginDialog'
import { WaybillCarouselDialog } from '@/components/tool-ui/WaybillCarouselDialog'
import { useWaybillStore } from '@/stores/waybill'

/** 业务弹窗宿主：登录框和运单卡片轮播，等模型分析完成后再由数据层打开。 */
export function WaybillQueryHost(): React.JSX.Element {
  const error = useWaybillStore((s) => s.error)
  const loginOpen = useWaybillStore((s) => s.loginOpen)
  const resultOpen = useWaybillStore((s) => s.resultOpen)

  return (
    <>
      <LoginDialog />
      <WaybillCarouselDialog />
      {error && !loginOpen && !resultOpen ? (
        <div className="fixed right-4 bottom-4 z-50 rounded-md border bg-background px-3 py-2 text-sm text-destructive shadow-md">
          {error}
        </div>
      ) : null}
    </>
  )
}
