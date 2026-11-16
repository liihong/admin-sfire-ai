/**
 * 网络请求基础模块
 * 基于 axios，统一处理 baseURL、token、响应格式
 */
import axios, { type AxiosInstance, type InternalAxiosRequestConfig } from 'axios'
import { ElMessage } from 'element-plus'
import { useAuth } from '@/composables/useAuth'

const TOKEN_KEY = 'sf_token'

/** API 基础地址。生产环境默认用相对路径，配合 nginx 代理 /api 到后端，避免 CORS */
const BASE_URL =
  import.meta.env.VITE_API_BASE_URL ??
  (import.meta.env.DEV ? '' : '')

export const request: AxiosInstance = axios.create({
  baseURL: BASE_URL,
  timeout: 300000,
  headers: {
    'Content-Type': 'application/json',
  },
})

// 请求拦截：自动附加 token
request.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  const token = localStorage.getItem(TOKEN_KEY)
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

/** 后端统一响应格式 */
interface ApiResponse<T = unknown> {
  code: number
  data: T
  msg?: string
}

const MEMBER_REQUIRED_MSG = '账号存在异常，请联系管理员'

/** 业务层判定登录态失效（与后端 msg / code 对齐） */
function isAuthExpiredPayload(
  body: ApiResponse | Record<string, unknown>,
  requestUrl = ''
): boolean {
  // 扫码状态接口的「二维码过期」不是登录 token 过期，不能清 token / 刷新登录页
  if (String(requestUrl).includes('/auth/qrcode/')) return false
  if (!body || typeof body !== 'object') return false
  const code = Number((body as ApiResponse).code)
  if (code === 401 || code === 403) return true
  const msg = String((body as ApiResponse).msg ?? '').trim()
  if (!msg) return false
  const lower = msg.toLowerCase()
  return (
    msg.includes('令牌无效')
    || msg.includes('已过期')
    || msg.includes('登录已过期')
    || msg.includes('登录已失效')
    || msg.includes('请先登录')
    || msg.includes('未登录')
    || (lower.includes('token') && (lower.includes('invalid') || lower.includes('expired')))
  )
}

/** 清空与退出登录相同的存储，并跳转登录（不再额外 Toast，避免与其它请求重复提示） */
function forceRelogin() {
  try {
    useAuth().removeToken()
  } catch {
    localStorage.removeItem(TOKEN_KEY)
  }
  const path = window.location.pathname
  if (!path.includes('/login')) {
    window.location.href = `/login?redirect=${encodeURIComponent(path + window.location.search)}`
  }
}

// 响应拦截：统一解包 data，401 清除 token 并跳转登录
request.interceptors.response.use(
  (res) => {
    const body = res.data as ApiResponse
    if (body.code === 200) {
      const data = body.data
      // 成功时若顶层有 msg，挂到 data 上供调用方展示（不可枚举，避免污染序列化）
      if (
        body.msg &&
        data != null &&
        typeof data === 'object' &&
        !Array.isArray(data)
      ) {
        try {
          Object.defineProperty(data as object, '__apiSuccessMsg', {
            value: body.msg,
            enumerable: false,
            configurable: true,
          })
        } catch (_) {
          /* ignore */
        }
      }
      return data
    }
    // 对话接口：若响应含 content，视为成功（AI 可能返回提示语而非最终内容）
    const data = body.data as Record<string, unknown> | undefined
    const bodyAny = body as Record<string, unknown>
    const hasContent =
      data?.content != null || data?.message != null || data?.output != null
      || bodyAny?.content != null || bodyAny?.message != null || bodyAny?.output != null
    if (res.config?.url?.includes('/chat') && hasContent) {
      return (data && (data.content != null || data.message != null || data.output != null))
        ? body.data
        : body
    }
    const url = String(res.config?.url || '')
    // 账号登录失败对外统一友好文案，避免暴露后端内部异常
    const isLoginApi = url.includes('/auth/account/login')
    const msg = isLoginApi
      ? '账号或密码错误'
      : (body.code === 400 ? (body.msg || MEMBER_REQUIRED_MSG) : (body.msg || '请求失败'))
    if (isAuthExpiredPayload(body, url)) {
      forceRelogin()
      return Promise.reject(new Error(msg))
    }
    if (body.code === 400 || body.code === 500) ElMessage.error(msg)
    return Promise.reject(new Error(msg))
  },
  (err) => {
    const resData = err.response?.data as ApiResponse | Record<string, unknown> | undefined
    const url = String(err.config?.url || '')
    if (err.response?.status === 401) {
      forceRelogin()
      return Promise.reject(err)
    }
    if (resData && isAuthExpiredPayload(resData, url)) {
      forceRelogin()
      return Promise.reject(err)
    }
    // 对话接口：HTTP 4xx 但响应含 content 时，视为成功
    const isLoginApi = url.includes('/auth/account/login')
    if (url.includes('/chat') && err.response?.data) {
      const body = err.response.data as Record<string, unknown>
      const data = body?.data as Record<string, unknown> | undefined
      const hasContent =
        data?.content != null || data?.message != null || data?.output != null
        || body?.content != null || body?.message != null || body?.output != null
      if (hasContent) {
        return Promise.resolve((data && (data.content != null || data.message != null || data.output != null)) ? body.data : body)
      }
    }
    if (err.response?.status === 500) {
      const body = err.response?.data as ApiResponse | undefined
      const msg = isLoginApi ? '账号或密码错误' : (body?.msg || '服务器内部错误')
      ElMessage.error(msg)
      return Promise.reject(new Error(msg))
    }
    if (err.response?.status === 400) {
      const body = err.response?.data as ApiResponse | undefined
      const msg = isLoginApi ? '账号或密码错误' : (body?.msg || '请求失败')
      if (body && isAuthExpiredPayload(body, url)) {
        forceRelogin()
        return Promise.reject(new Error(msg))
      }
      ElMessage.error(msg)
      return Promise.reject(new Error(msg))
    }
    // 其他 HTTP 错误：若有 msg 则提取
    const body = err.response?.data as ApiResponse | undefined
    if (body?.msg) {
      return Promise.reject(new Error(body.msg))
    }
    return Promise.reject(err)
  }
)

export default request
