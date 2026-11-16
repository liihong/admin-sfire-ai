/**
 * 认证相关 API
 * 决策：使用 Client 账号登录 (DECISIONS.md)
 */
import request from './request'
import type { AccountLoginRequest } from './types'

const API_PREFIX = '/api/v1/client'

/** 登录成功返回结构 */
export interface LoginResponseData {
  success: boolean
  token: string
  refreshToken: string
  expiresIn: number
  userInfo: {
    openid: string
    nickname: string
    avatar: string
    phone: string
    level: string
    level_code: string
    level_name: string
    power: string
    total_balance: string
    /** 注册时间，用于计算「已陪伴您 x 天」 */
    createTime?: string | number
    createdAt?: string | number
    registerTime?: string | number
    [key: string]: unknown
  }
  [key: string]: unknown
}

export function clientAccountLogin(data: AccountLoginRequest) {
  return request.post<LoginResponseData>(`${API_PREFIX}/auth/account/login`, data)
}

export function getCurrentUser() {
  return request.get(`${API_PREFIX}/auth/user`)
}

export function updateUserInfo(data: Record<string, unknown>) {
  return request.put(`${API_PREFIX}/auth/user`, data)
}

/** 刷新 token，参考 /api/v1/client/auth/refresh */
export function refreshToken() {
  return request.post<LoginResponseData>(`${API_PREFIX}/auth/refresh`)
}

/** 二维码登录：生成二维码 */
export interface QrcodeGenerateResponse {
  /** 场景值，用于轮询状态 */
  scene_str: string
  /** 二维码 base64 图片，直接放入 img src */
  qrcode_url?: string
  /** 二维码有效期（秒），默认 600 */
  expires_in?: number
  [key: string]: unknown
}

export function generateQrcode() {
  return request.post<QrcodeGenerateResponse>(`${API_PREFIX}/auth/qrcode/generate`)
}

/** 二维码登录：轮询扫码状态 */
export interface QrcodeStatusResponse {
  status: 'pending' | 'waiting' | 'scanned' | 'confirmed' | 'authorized' | 'expired' | 'cancelled'
  token?: string
  userInfo?: LoginResponseData['userInfo']
  refreshToken?: string
  [key: string]: unknown
}

export function checkQrcodeStatus(sceneStr: string) {
  return request.get<QrcodeStatusResponse>(`${API_PREFIX}/auth/qrcode/status`, {
    params: { scene_str: sceneStr },
  })
}
