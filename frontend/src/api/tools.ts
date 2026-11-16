import request from './request'

/** POST /api/v1/client/tools/douyin-caption/extract，body: { url } */
export function extractDouyinCaption(url: string) {
  return request.post<unknown>('/api/v1/client/tools/douyin-caption/extract', { url })
}
