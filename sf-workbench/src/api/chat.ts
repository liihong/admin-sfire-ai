/**
 * 对话/聊天相关 API
 */
import request from './request'
import type { ChatRequest } from './types'

const API_PREFIX = '/api/v1/client'

const BASE_URL = import.meta.env.VITE_API_BASE_URL ?? (import.meta.env.DEV ? '' : '')

const TOKEN_KEY = 'sf_token'

export function generateChat(data: ChatRequest) {
  return request.post(`${API_PREFIX}/chat`, data)
}

/**
 * 流式对话：使用 fetch + SSE，逐块返回内容
 * @param data 请求体
 * @param onChunk 每收到一块内容时回调
 * @param signal 可选，用于中止请求（如离开页面或切换对话时）
 * @param onFirstResponse 可选，AI 开始返回第一条数据时回调（用于在列表中新增对话条）
 * @returns 最终完整内容及 conversation_id 等元数据
 */
export async function generateChatStream(
  data: ChatRequest,
  onChunk: (chunk: string) => void,
  signal?: AbortSignal,
  onFirstResponse?: (meta: Record<string, unknown>) => void
): Promise<Record<string, unknown>> {
  const extractErrorMessage = (payload: Record<string, unknown> | null | undefined, fallback?: string) => {
    const msg = String(payload?.msg ?? payload?.message ?? fallback ?? '').trim()
    return msg || (fallback ?? '请求失败')
  }

  const payload = { ...data }
  const url = `${BASE_URL}${API_PREFIX}/chat`.replace(/([^:]\/)\/+/g, '$1')
  const token = localStorage.getItem(TOKEN_KEY)
  const res = await fetch(url, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Accept: 'text/event-stream',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: JSON.stringify(payload),
    signal,
  })
  if (!res.ok) {
    const errText = await res.text()
    try {
      const errObj = JSON.parse(errText) as Record<string, unknown>
      throw new Error(extractErrorMessage(errObj, `HTTP ${res.status}`))
    } catch {
      throw new Error(errText || `HTTP ${res.status}`)
    }
  }

  const contentType = (res.headers.get('content-type') || '').toLowerCase()
  if (!contentType.includes('text/event-stream')) {
    const rawText = await res.text()
    try {
      const body = JSON.parse(rawText) as Record<string, unknown>
      const code = Number(body.code ?? 200)
      if (code === 400) throw new Error(extractErrorMessage(body, '请求失败'))
      if (code !== 200) throw new Error(extractErrorMessage(body, '请求失败'))
      const dataObj = (body.data as Record<string, unknown>) ?? body
      const content = String(dataObj.content ?? dataObj.text ?? dataObj.delta ?? '')
      if (content) onChunk(content)
      return { ...dataObj, content }
    } catch (e) {
      throw new Error((e as Error)?.message || rawText || '请求失败')
    }
  }

  const reader = res.body?.getReader()
  if (!reader) throw new Error('Stream not supported')
  const decoder = new TextDecoder()
  let buffer = ''
  let fullContent = ''
  const meta: Record<string, unknown> = {}
  let firstResponseFired = false
  while (true) {
    const { done, value } = await reader.read()
    if (done) break
    buffer += decoder.decode(value, { stream: true })
    const lines = buffer.split('\n')
    buffer = lines.pop() ?? ''
    for (const line of lines) {
      if (line.startsWith('data: ')) {
        const raw = line.slice(6)
        if (raw === '[DONE]' || raw === '') continue
        try {
          const obj = JSON.parse(raw) as Record<string, unknown>
          const code = Number(obj.code ?? (obj.data as Record<string, unknown> | undefined)?.code ?? 200)
          if (code === 400) {
            throw new Error(extractErrorMessage(obj, '请求失败'))
          }
          const data = obj.data as Record<string, unknown> | undefined
          const chunk = String(
            obj.content ?? obj.text ?? obj.delta
              ?? data?.content ?? data?.text ?? data?.delta
              ?? (obj.choices as Array<{ delta?: { content?: string } }>)?.[0]?.delta?.content ?? ''
          )
          if (chunk) {
            fullContent += chunk
            onChunk(chunk)
          }
          if (obj.conversation_id != null) meta.conversation_id = obj.conversation_id
          if (obj.conversationId != null) meta.conversationId = obj.conversationId
          if ((data?.conversation_id ?? data?.conversationId) != null) meta.conversation_id = data?.conversation_id ?? data?.conversationId
          if (obj.id != null) meta.id = obj.id
          if (!firstResponseFired && (chunk || meta.conversation_id != null)) {
            firstResponseFired = true
            onFirstResponse?.(meta)
          }
        } catch {
          if (raw.trim()) {
            fullContent += raw
            onChunk(raw)
            if (!firstResponseFired) {
              firstResponseFired = true
              onFirstResponse?.(meta)
            }
          }
        }
      }
    }
  }
  if (buffer.startsWith('data: ')) {
    const raw = buffer.slice(6)
    if (raw !== '[DONE]' && raw) {
      try {
        const obj = JSON.parse(raw) as Record<string, unknown>
        const data = obj.data as Record<string, unknown> | undefined
        const chunk = String(
          obj.content ?? obj.text ?? obj.delta
            ?? data?.content ?? data?.text ?? data?.delta
            ?? (obj.choices as Array<{ delta?: { content?: string } }>)?.[0]?.delta?.content ?? ''
        )
        if (chunk) {
          fullContent += chunk
          onChunk(chunk)
        }
        if (obj.conversation_id != null) meta.conversation_id = obj.conversation_id
        if (obj.conversationId != null) meta.conversationId = obj.conversationId
        if ((data?.conversation_id ?? data?.conversationId) != null) meta.conversation_id = data?.conversation_id ?? data?.conversationId
        if (obj.id != null) meta.id = obj.id
        if (!firstResponseFired && (chunk || meta.conversation_id != null)) {
          firstResponseFired = true
          onFirstResponse?.(meta)
        }
      } catch {
        if (raw.trim()) {
          fullContent += raw
          onChunk(raw)
          if (!firstResponseFired) {
            firstResponseFired = true
            onFirstResponse?.(meta)
          }
        }
      }
    }
  }
  return { ...meta, content: fullContent }
}

export function debugChat(data: ChatRequest) {
  return request.post(`${API_PREFIX}/chat/debug`, data)
}

export function quickGenerate(data: Partial<ChatRequest>) {
  return request.post(`${API_PREFIX}/chat/quick`, data)
}

export function listAgents(params?: { project_id?: string }) {
  return request.get(`${API_PREFIX}/agents`, { params })
}
