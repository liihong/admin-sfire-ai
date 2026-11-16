/**
 * 声音克隆相关 API
 */
import request from './request'

const API_PREFIX = '/api/v1/client/tools/voice-clone'

export function uploadVoiceClone(data: FormData) {
  return request.post(`${API_PREFIX}/upload`, data, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
}
