/**
 * 文章/运营集中营相关 API
 */
import request from './request'

const API_PREFIX = '/api/v1/client'

export function getArticles(params?: {
  tab?: 'hot' | 'new' | 'featured'
  keyword?: string
  pageNum?: number
  pageSize?: number
  /** 字典 value（如 01）；不传则 query 中不出现 category */
  category?: string
}) {
  const q: Record<string, string | number> = {}
  if (params?.pageNum != null) q.pageNum = params.pageNum
  if (params?.pageSize != null) q.pageSize = params.pageSize
  if (params?.tab) q.tab = params.tab
  const kw = params?.keyword?.trim()
  if (kw) q.keyword = kw
  if (params?.category !== undefined) {
    q.category = params.category.trim()
  }
  return request.get(`${API_PREFIX}/articles`, { params: q })
}

export function getArticleDetail(id: string | number) {
  return request.get(`${API_PREFIX}/articles/${id}`)
}
