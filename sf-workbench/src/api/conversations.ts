/**
 * 会话相关 API
 */
import request from './request'
import type { ConversationCreate, Conversation } from './types'
import type { PageParams, PageResult } from './types'

const API_PREFIX = '/api/v1/client'

export function createConversation(data: ConversationCreate) {
  return request.post<Conversation>(`${API_PREFIX}/conversations`, data)
}

export function listConversations(params?: PageParams & {
  status?: string
  agent_id?: number | string
  project_id?: number | string
  keyword?: string
}) {
  return request.get<PageResult<Conversation>>(`${API_PREFIX}/conversations`, { params })
}

export function getConversation(conversationId: number | string) {
  return request.get<Conversation>(`${API_PREFIX}/conversations/${conversationId}`)
}

export function deleteConversation(conversationId: number | string) {
  return request.delete(`${API_PREFIX}/conversations/${conversationId}`)
}

export function updateConversationTitle(conversationId: number | string, title: string) {
  return request.put(`${API_PREFIX}/conversations/${conversationId}/title`, { title })
}

export function archiveConversation(conversationId: number) {
  return request.post(`${API_PREFIX}/conversations/${conversationId}/archive`)
}
