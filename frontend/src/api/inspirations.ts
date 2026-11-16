/**
 * 灵感相关 API
 */
import request from './request'
import type { InspirationCreate, Inspiration } from './types'
import type { PageParams, PageResult } from './types'

const API_PREFIX = '/api/v1/client'

export function createInspiration(data: InspirationCreate) {
  return request.post<Inspiration>(`${API_PREFIX}/inspirations`, data)
}

export function listInspirations(params?: PageParams & {
  status?: string
  project_id?: number | string
  tag?: string
  keyword?: string
  is_pinned?: boolean
  sort_by?: string
  sort_order?: string
}) {
  return request.get<PageResult<Inspiration>>(`${API_PREFIX}/inspirations`, { params })
}

export function getInspiration(inspirationId: number) {
  return request.get<Inspiration>(`${API_PREFIX}/inspirations/${inspirationId}`)
}

export function updateInspiration(inspirationId: number, data: Partial<InspirationCreate>) {
  return request.put<Inspiration>(`${API_PREFIX}/inspirations/${inspirationId}`, data)
}

export function deleteInspiration(inspirationId: number | string) {
  return request.delete(`${API_PREFIX}/inspirations/${inspirationId}`)
}

export function pinInspiration(inspirationId: number) {
  return request.post(`${API_PREFIX}/inspirations/${inspirationId}/pin`)
}

export function archiveInspiration(inspirationId: number) {
  return request.post(`${API_PREFIX}/inspirations/${inspirationId}/archive`)
}

export function generateScript(inspirationId: number, data?: Record<string, unknown>) {
  return request.post(`${API_PREFIX}/inspirations/${inspirationId}/generate`, data ?? {})
}

export function getGeneratedContent(inspirationId: number) {
  return request.get(`${API_PREFIX}/inspirations/${inspirationId}/generated`)
}
