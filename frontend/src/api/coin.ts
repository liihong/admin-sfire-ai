/**
 * 算力/积分相关 API
 */
import request from './request'

const API_PREFIX = '/api/v1/client'

export function getCoinBalance() {
  return request.get(`${API_PREFIX}/coin/balance`)
}

export function getCoinTransactions(params?: {
  pageNum?: number
  pageSize?: number
  type?: 'all' | 'consume' | 'recharge'
  log_type?: 'all' | 'consume' | 'recharge'
}) {
  const { type, log_type, ...rest } = params ?? {}
  const query = { ...rest } as Record<string, unknown>
  const finalType = log_type ?? type
  if (finalType && finalType !== 'all') query.log_type = finalType
  return request.get(`${API_PREFIX}/coin/transactions`, { params: query })
}

export function calculateCoin(data: Record<string, unknown>) {
  return request.post(`${API_PREFIX}/coin/calculate`, data)
}

export function estimateCoin(data: Record<string, unknown>) {
  return request.post(`${API_PREFIX}/coin/estimate`, data)
}

export function getCoinStatistics() {
  return request.get(`${API_PREFIX}/coin/statistics`)
}

export function getCoinConsumptionTrend(params?: { days?: 7 | 30 }) {
  return request.get(`${API_PREFIX}/coin/consumption-trend`, { params })
}

export function getCoinConsumptionByAgent(params?: { days?: 7 | 30 }) {
  return request.get(`${API_PREFIX}/coin/consumption-by-agent`, { params })
}

export function getCoinPackages() {
  return request.get(`${API_PREFIX}/coin/packages`)
}

export function createRechargeOrder(data: Record<string, unknown>) {
  return request.post(`${API_PREFIX}/coin/recharge/order`, data)
}

export function getRechargeOrderStatus(orderId: string) {
  return request.get(`${API_PREFIX}/coin/recharge/order/${orderId}`)
}
