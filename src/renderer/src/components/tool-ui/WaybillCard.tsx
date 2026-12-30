import { Badge } from '@/components/ui/badge'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import type { WaybillCard as WaybillCardData } from '@/api/waybills'

interface WaybillCardProps {
  item: WaybillCardData
  index: number
  total: number
}

function Field({ label, value }: { label: string; value: string }): React.JSX.Element {
  return (
    <div className="grid grid-cols-[4.5rem_1fr] gap-2 text-sm">
      <span className="text-muted-foreground">{label}</span>
      <span className="break-all">{value || '—'}</span>
    </div>
  )
}

export function WaybillCard({ item, index, total }: WaybillCardProps): React.JSX.Element {
  const note = item.delivery_notes?.[0]
  return (
    <Card className="gap-4 py-5 shadow-none">
      <CardHeader className="gap-3 px-5">
        <div className="flex items-start justify-between gap-3">
          <div>
            <CardTitle className="text-base">{item.loading_order_no || '未命名运单'}</CardTitle>
            <p className="mt-1 text-xs text-muted-foreground">
              {index + 1} / {total}
            </p>
          </div>
          <Badge variant="secondary">{note?.transport_status_name || item.audit_status_name}</Badge>
        </div>
      </CardHeader>
      <CardContent className="space-y-3 px-5">
        <Field label="物流公司" value={item.logistics_name ?? ''} />
        <Field label="运单号" value={note?.delivery_note_no ?? ''} />
        <Field label="车牌号" value={note?.vehicle_plate ?? ''} />
        <Field label="货物" value={note?.cargo ?? ''} />
        <Field label="发货地" value={note?.send_address ?? ''} />
        <Field label="收货地" value={note?.receive_address ?? ''} />
        <Field label="装货时间" value={note?.load_time ?? ''} />
        <Field label="卸货时间" value={note?.unload_time ?? ''} />
        <Field
          label="发货人"
          value={[note?.send_contact_name, note?.send_contact_mobile].filter(Boolean).join(' ')}
        />
        <Field
          label="收货人"
          value={[note?.receive_contact_name, note?.receive_contact_mobile]
            .filter(Boolean)
            .join(' ')}
        />
        <Field label="结算" value={item.pay_status_name ?? ''} />
      </CardContent>
    </Card>
  )
}
