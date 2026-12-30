/**
 * 数据层：负责发消息、解析流式事件、维护消息状态。
 * 聊天 UI 和业务 tool-ui 组件只消费这里输出的数据，不直接发请求。
 *
 * 目前只定义类型和函数签名骨架，具体实现待后续开发。
 */

export type AgentMessageRole = 'user' | 'assistant' | 'tool'

export interface AgentToolCall {
  id: string
  name: string
  args: Record<string, unknown>
  result?: unknown
}

export interface AgentMessage {
  id: string
  role: AgentMessageRole
  content: string
  toolCalls?: AgentToolCall[]
}

export type AgentStreamStatus = 'idle' | 'streaming' | 'error'

export interface UseAgentStreamOptions {
  /** 会话 ID，对应后端 LangGraph 的 thread_id */
  threadId: string
}

export interface UseAgentStreamResult {
  messages: AgentMessage[]
  status: AgentStreamStatus
  error: Error | null
  /** 发送一条用户消息并开始接收流式回复 */
  send: (content: string) => Promise<void>
  /** 中途取消当前流式回复 */
  stop: () => void
}

export function useAgentStream(options: UseAgentStreamOptions): UseAgentStreamResult {
  // TODO: 用 api/stream.ts 的 postStream 调用后端 SSE 接口
  // TODO: 按事件类型（token、工具调用开始/结束、中断审批、错误）更新 messages
  // TODO: 用 AbortController 实现 stop()
  // TODO: 组件卸载或切换 threadId 时取消未完成的请求
  void options

  return {
    messages: [],
    status: 'idle',
    error: null,
    send: async () => {
      // TODO
    },
    stop: () => {
      // TODO
    }
  }
}
