import { fetchEventSource, type EventSourceMessage } from '@microsoft/fetch-event-source'
import { getBackendUrl } from './http'

export interface StreamOptions<TBody = unknown> {
  /** 接口路径，例如 /api/chat/stream（相对后端地址） */
  path: string
  /** POST 请求体，会被 JSON.stringify */
  body?: TBody
  /** 额外请求头 */
  headers?: Record<string, string>
  /** 用于中途取消：调用 controller.abort() */
  signal?: AbortSignal
  /** 连接建立时触发，可在这里检查响应状态 */
  onOpen?: (response: Response) => void | Promise<void>
  /** 每收到一条 SSE 事件触发 */
  onMessage?: (event: EventSourceMessage) => void
  /** 服务端正常关闭流时触发 */
  onClose?: () => void
  /** 出错时触发（主动取消不会触发） */
  onError?: (error: unknown) => void
}

export class StreamHttpError extends Error {
  readonly status: number

  constructor(status: number, message: string) {
    super(message)
    this.name = 'StreamHttpError'
    this.status = status
  }
}

/** 读取 FastAPI 错误响应里的 detail 文本 */
async function readErrorDetail(response: Response): Promise<string | undefined> {
  try {
    const body: unknown = await response.json()
    if (body && typeof body === 'object' && 'detail' in body && typeof body.detail === 'string') {
      return body.detail
    }
  } catch {
    // 响应体不是合法 JSON 时使用默认错误信息
  }
  return undefined
}

/**
 * SSE POST 请求封装（基于 @microsoft/fetch-event-source）。
 *
 * 为什么不用浏览器原生 EventSource：它只支持 GET，不能带请求体。
 *
 * 返回的 Promise 在流结束（或被取消）时 resolve。
 * 中途取消：传入 signal，然后 controller.abort()。
 *
 * 注意：fetch-event-source 默认在连接断开后会自动重连，
 * 对聊天这种一次性的 POST 流不合适，所以这里在 onerror 中直接抛出错误来禁止重连。
 */
export async function postStream<TBody = unknown>(options: StreamOptions<TBody>): Promise<void> {
  const { path, body, headers, signal, onOpen, onMessage, onClose, onError } = options
  const url = new URL(path, getBackendUrl()).toString()

  try {
    await fetchEventSource(url, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Accept: 'text/event-stream',
        ...headers
      },
      body: body === undefined ? undefined : JSON.stringify(body),
      signal,
      openWhenHidden: true,
      async onopen(response) {
        const contentType = response.headers.get('content-type') ?? ''
        if (!response.ok || !contentType.includes('text/event-stream')) {
          const detail = contentType.includes('application/json')
            ? await readErrorDetail(response)
            : undefined
          throw new StreamHttpError(
            response.status,
            detail ?? `流式请求失败：HTTP ${response.status}，content-type=${contentType || '(空)'}`
          )
        }
        await onOpen?.(response)
      },
      onmessage(event) {
        onMessage?.(event)
      },
      onclose() {
        onClose?.()
      },
      onerror(error) {
        // 抛出错误即可停止自动重连
        throw error
      }
    })
  } catch (error) {
    if (signal?.aborted) return
    onError?.(error)
    throw error
  }
}

export type { EventSourceMessage }
