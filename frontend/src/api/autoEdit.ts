/**
 * 自动剪辑方案回填接口
 */
import request from './request'
import type { PlanBackfill } from '@/views/AutoEdit/model/types'

const API_PREFIX = '/api/v1/client'

export interface PlanBackfillRecord {
  taskId: string
  rawText: string
  plan: PlanBackfill
}

/** 提交回填文本，后端解析后保存并返回方案 */
export function backfillPlan(taskId: string, rawText: string) {
  return request.post<PlanBackfillRecord>(`${API_PREFIX}/auto-edit/plans/backfill`, {
    taskId,
    rawText,
  })
}

/** 读取某个任务已保存的回填方案 */
export function getBackfillPlan(taskId: string) {
  return request.get<PlanBackfillRecord>(`${API_PREFIX}/auto-edit/plans/${encodeURIComponent(taskId)}`)
}
