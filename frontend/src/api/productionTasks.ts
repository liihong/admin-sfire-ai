/**
 * 排产任务 API
 */
import request from './request'

const API_PREFIX = '/api/v1/client'

export type PipelineStatusCode = 'shooting' | 'editing' | 'ready_publish' | 'published'

export interface ProductionTaskAssigneeBrief {
  user_id: number
  nickname?: string | null
  avatar?: string | null
}

export interface ProductionTaskItem {
  id: number
  project_id: number
  publish_title: string
  topics: string[]
  script_content: string
  publish_at: string | null
  pipeline_status: PipelineStatusCode
  pipeline_status_label?: string
  assignees?: ProductionTaskAssigneeBrief[]
  created_at: string
  updated_at: string
}

export interface ProductionTaskListResult {
  list: ProductionTaskItem[]
  total: number
  pageNum: number
  pageSize: number
}

export function listProductionTasks(
  projectId: number | string,
  params?: { scope?: 'mine' | 'all'; pageNum?: number; pageSize?: number },
) {
  return request.get<ProductionTaskListResult>(
    `${API_PREFIX}/projects/${projectId}/production-tasks`,
    { params },
  )
}

export function createProductionTask(
  projectId: number | string,
  data: {
    publish_title: string
    topics?: string[]
    script_content: string
    publish_at?: string | null
    pipeline_status?: PipelineStatusCode
    assignee_user_ids: number[]
  },
) {
  return request.post<ProductionTaskItem>(
    `${API_PREFIX}/projects/${projectId}/production-tasks`,
    data,
  )
}

export function updateProductionTask(
  projectId: number | string,
  taskId: number,
  data: Partial<{
    publish_title: string
    topics: string[]
    script_content: string
    publish_at: string | null
    pipeline_status: PipelineStatusCode
    assignee_user_ids: number[]
  }>,
) {
  return request.put<ProductionTaskItem>(
    `${API_PREFIX}/projects/${projectId}/production-tasks/${taskId}`,
    data,
  )
}

export function patchProductionTaskCollaborator(
  projectId: number | string,
  taskId: number,
  data: { pipeline_status?: PipelineStatusCode; publish_at?: string | null },
) {
  return request.patch<ProductionTaskItem>(
    `${API_PREFIX}/projects/${projectId}/production-tasks/${taskId}`,
    data,
  )
}

export function deleteProductionTask(projectId: number | string, taskId: number) {
  return request.delete(`${API_PREFIX}/projects/${projectId}/production-tasks/${taskId}`)
}

/** 中文状态 ↔ 后端 code */
export const PIPELINE_STATUS_TO_CODE: Record<string, PipelineStatusCode> = {
  待拍摄: 'shooting',
  待剪辑: 'editing',
  待发布: 'ready_publish',
  已发布: 'published',
}

export const PIPELINE_CODE_TO_LABEL: Record<PipelineStatusCode, string> = {
  shooting: '待拍摄',
  editing: '待剪辑',
  ready_publish: '待发布',
  published: '已发布',
}