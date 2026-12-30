import { useState } from 'react'
import { ChevronLeftIcon, ChevronRightIcon } from 'lucide-react'
import type { WaybillQueryResponse } from '@/api/waybills'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle
} from '@/components/ui/dialog'
import { WaybillCard } from '@/components/tool-ui/WaybillCard'
import { useWaybillStore } from '@/stores/waybill'

function WaybillCarouselBody({
  result
}: {
  result: WaybillQueryResponse | null
}): React.JSX.Element {
  const items = result?.items ?? []
  const [index, setIndex] = useState(0)
  const current = items[index]
  const canPrev = index > 0
  const canNext = index < items.length - 1

  if (!current) {
    return <p className="text-sm text-muted-foreground">没有查询到符合条件的运单。</p>
  }

  return (
    <div className="space-y-4">
      <WaybillCard item={current} index={index} total={items.length} />
      <div className="flex items-center justify-between">
        <Button
          type="button"
          variant="outline"
          onClick={() => setIndex((value) => Math.max(0, value - 1))}
          disabled={!canPrev}
        >
          <ChevronLeftIcon />
          上一张
        </Button>
        <span className="text-sm text-muted-foreground">
          {index + 1} / {items.length}
        </span>
        <Button
          type="button"
          variant="outline"
          onClick={() => setIndex((value) => Math.min(items.length - 1, value + 1))}
          disabled={!canNext}
        >
          下一张
          <ChevronRightIcon />
        </Button>
      </div>
    </div>
  )
}

export function WaybillCarouselDialog(): React.JSX.Element {
  const resultOpen = useWaybillStore((s) => s.resultOpen)
  const result = useWaybillStore((s) => s.result)
  const closeResult = useWaybillStore((s) => s.closeResult)
  const resultKey = (result?.items ?? []).map((item) => item.waybill_id ?? '').join('|') || 'empty'

  return (
    <Dialog open={resultOpen} onOpenChange={(open) => !open && closeResult()}>
      <DialogContent className="sm:max-w-xl">
        <DialogHeader>
          <DialogTitle>运单查询结果</DialogTitle>
          <DialogDescription>
            {result?.message || '左右切换查看运单卡片'}
            {result?.total_count ? `（共 ${result.total_count} 条）` : ''}
          </DialogDescription>
        </DialogHeader>
        <WaybillCarouselBody key={resultKey} result={result} />
      </DialogContent>
    </Dialog>
  )
}
