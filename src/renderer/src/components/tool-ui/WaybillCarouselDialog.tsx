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
    <div
      className="flex min-h-0 flex-col gap-4"
      onKeyDown={(event) => {
        if (
          event.altKey ||
          event.ctrlKey ||
          event.metaKey ||
          event.target instanceof HTMLInputElement
        )
          return
        if (event.key === 'ArrowLeft' && canPrev) {
          event.preventDefault()
          setIndex((value) => value - 1)
        } else if (event.key === 'ArrowRight' && canNext) {
          event.preventDefault()
          setIndex((value) => value + 1)
        }
      }}
    >
      <div className="min-h-0 overflow-y-auto">
        <WaybillCard item={current} index={index} total={items.length} />
      </div>
      <div className="flex shrink-0 items-center justify-between">
        <Button
          type="button"
          variant="outline"
          onClick={() => setIndex((value) => Math.max(0, value - 1))}
          disabled={!canPrev}
        >
          <ChevronLeftIcon />
          上一条
        </Button>
        <span className="text-xs tabular-nums text-muted-foreground" aria-live="polite">
          {index + 1} / {items.length}
        </span>
        <Button
          type="button"
          variant="outline"
          onClick={() => setIndex((value) => Math.min(items.length - 1, value + 1))}
          disabled={!canNext}
        >
          下一条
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
      <DialogContent className="flex max-h-[85dvh] flex-col overflow-hidden sm:max-w-2xl">
        <DialogHeader>
          <DialogTitle>运单查询结果</DialogTitle>
          <DialogDescription>
            {result?.message || '使用上一条 / 下一条，或方向键切换运单'}
            {result?.total_count ? `（共 ${result.total_count} 条）` : ''}
          </DialogDescription>
        </DialogHeader>
        <WaybillCarouselBody key={resultKey} result={result} />
      </DialogContent>
    </Dialog>
  )
}
