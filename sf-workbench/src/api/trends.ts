/**
 * 热点/蹭热点 API - 全网实时热点榜
 * 接口：api/v1/client/coze/hotspot-list
 * 返回：{ code: 200, data: [{ id, title, url, hot, mobileUrl, timestamp }] }
 */
import request from './request'

const API_PREFIX = '/api/v1/client'

export interface HotspotItem {
  id: string
  title: string
  url?: string
  mobileUrl?: string
  hot: string
  timestamp?: string
}

/** 获取全网实时热点榜（coze 热点列表） */
export function getTrendsList() {
  return request.get<HotspotItem[]>(`${API_PREFIX}/coze/hotspot-list`)
}
