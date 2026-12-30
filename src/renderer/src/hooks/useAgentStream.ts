/**
 * 数据层：负责发消息、解析流式事件、维护消息状态。
 * 聊天 UI 和业务 tool-ui 组件只消费这里输出的数据，不直接发请求。
 *
 * 消息、编辑、重新生成和取消由 assistant-ui 的 LocalRuntime 管理，
 * 会话列表和历史消息保存在本机 localStorage。
 */
import { createLocalStorageAdapter, createSimpleTitleAdapter } from '@assistant-ui/core/react'
import {
  useLocalRuntime,
  useRemoteThreadListRuntime,
  type AssistantRuntime,
  type ChatModelAdapter,
  type ThreadMessage
} from '@assistant-ui/react'
import { fetchSession } from '@/api/auth'
import { streamChat, type ChatMessage } from '@/api/chat'
import { containsWaybillKeyword } from '@/lib/waybill-intent'
import { useAuthStore } from '@/stores/auth'
import { handleWaybillToolResult, useWaybillStore } from '@/stores/waybill'

// 与后端 ChatRequest 的消息条数上限保持一致
const MAX_HISTORY = 200

function toChatMessages(messages: readonly ThreadMessage[]): ChatMessage[] {
  return messages.flatMap((message) => {
    if (message.role !== 'user' && message.role !== 'assistant') return []
    const content = message.content.map((part) => (part.type === 'text' ? part.text : '')).join('')
    return content ? [{ role: message.role, content }] : []
  })
}

function lastUserText(messages: readonly ThreadMessage[]): string {
  for (let index = messages.length - 1; index >= 0; index -= 1) {
    const message = messages[index]
    if (message?.role !== 'user') continue
    return message.content.map((part) => (part.type === 'text' ? part.text : '')).join('')
  }
  return ''
}

async function shouldAskLoginForWaybill(userText: string): Promise<boolean> {
  if (!containsWaybillKeyword(userText)) return false
  try {
    const session = await fetchSession()
    useAuthStore.getState().setSession(session)
    return !session.logged_in
  } catch {
    useAuthStore.getState().setSession({ logged_in: false, phone_masked: '' })
    return true
  }
}

const agentAdapter: ChatModelAdapter = {
  async *run({ messages, abortSignal, unstable_threadId }) {
    let text = ''
    let reasoning = ''
    const toolParts: Array<{
      type: 'tool-call'
      toolCallId: string
      toolName: string
      args: Record<string, never>
      argsText: string
      result: unknown
    }> = []
    const request = {
      thread_id: unstable_threadId ?? null,
      messages: toChatMessages(messages).slice(-MAX_HISTORY)
    }

    let pendingWaybill: { toolName: string; result: unknown } | null = null
    const userText = lastUserText(messages)
    const askLogin = await shouldAskLoginForWaybill(userText)
    if (askLogin) {
      useWaybillStore.getState().setLastQuery({ user_question: userText })
    }
    try {
      for await (const delta of streamChat(request, abortSignal)) {
        if (delta.type === 'reasoning') reasoning += delta.content
        else if (delta.type === 'tool') {
          const toolName = delta.name || 'query_waybills'
          toolParts.push({
            type: 'tool-call',
            toolCallId: delta.tool_call_id || `${toolName}-${toolParts.length + 1}`,
            toolName,
            args: {},
            argsText: '{}',
            result: delta.result
          })
          pendingWaybill = { toolName, result: delta.result }
        } else text += delta.content
        yield {
          content: [
            ...(reasoning ? [{ type: 'reasoning' as const, text: reasoning }] : []),
            ...toolParts,
            ...(text ? [{ type: 'text' as const, text }] : [])
          ]
        }
      }
    } finally {
      if (!abortSignal.aborted && pendingWaybill) {
        handleWaybillToolResult(pendingWaybill.toolName, pendingWaybill.result)
      } else if (!abortSignal.aborted && askLogin) {
        useWaybillStore.getState().openLogin()
      }
    }

    if (!text && !reasoning && toolParts.length === 0 && !abortSignal.aborted) {
      throw new Error('模型没有返回内容，请重试')
    }
  }
}

const threadStorage = createLocalStorageAdapter({
  prefix: 'agent-now',
  storage: {
    getItem: async (key) => localStorage.getItem(key),
    setItem: async (key, value) => localStorage.setItem(key, value),
    removeItem: async (key) => localStorage.removeItem(key)
  },
  titleGenerator: createSimpleTitleAdapter()
})

function useThreadRuntime(): AssistantRuntime {
  return useLocalRuntime(agentAdapter)
}

export function useAgentStream(): AssistantRuntime {
  return useRemoteThreadListRuntime({ adapter: threadStorage, runtimeHook: useThreadRuntime })
}
