/**
 * 上传相关 API
 */
import request from './request'

const API_PREFIX = '/api/v1/client'

/** 决策：后端字段名是 file 还是 image？当前为 file */
export function uploadImage(file: File) {
  const form = new FormData()
  form.append('file', file)
  return request.post(`${API_PREFIX}/upload/image`, form)
}

export function uploadAvatar(file: File) {
  const form = new FormData()
  form.append('file', file)
  return request.post(`${API_PREFIX}/upload/avatar`, form)
}
