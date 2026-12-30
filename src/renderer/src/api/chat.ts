import { postStream, StreamHttpError } from './stream'
import type { components } from './types.gen'

export type ChatMessage = components['schemas']['ChatMessage']
export type ChatRequest = components['schemas']['ChatRequest']

export interface ChatDelta {
  type: 'token' | 'reasoning'
  content: string
}

/** POST /api/chat/stream：把 SSE 回调转换成可逐条消费的异步迭代器 */
export async function* streamChat(
  request: ChatRequest,
  signal: AbortSignal
): AsyncGenerator<ChatDelta> {
  const queue: ChatDelta[] = []
  let finished = false
  let completed = false
  let failure: unknown
  let wake: (() => void) | undefined
  const notify = (): void => {
    wake?.()
    wake = undefined
  }

  const controller = new AbortController()
  const abort = (): void => controller.abort()
  if (signal.aborted) abort()
  signal.addEventListener('abort', abort, { once: true })

  void postStream({
    path: '/api/chat/stream',
    body: request,
    signal: controller.signal,
    onMessage: (event) => {
      const data = JSON.parse(event.data) as { content?: string; message?: string }
      if (event.event === 'token' || event.event === 'reasoning') {
        queue.push({ type: event.event, content: data.content ?? '' })
        notify()
      } else if (event.event === 'error') {
        throw new Error(data.message ?? '模型调用失败')
      } else if (event.event === 'done') {
        completed = true
      }
    }
  })
    .catch((error: unknown) => {
      failure =
        error instanceof TypeError && !(error instanceof StreamHttpError)
          ? new Error('无法连接后端服务，请确认后端已启动')
          : error
    })
    .finally(() => {
      finished = true
      notify()
    })

  try {
    while (true) {
      const next = queue.shift()
      if (next) {
        yield next
      } else if (finished) {
        break
      } else {
        await new Promise<void>((resolve) => (wake = resolve))
      }
    }
    if (signal.aborted) return
    if (failure) throw failure
    if (!completed) throw new Error('连接意外中断，请重试')
  } finally {
    signal.removeEventListener('abort', abort)
    controller.abort()
  }
}
