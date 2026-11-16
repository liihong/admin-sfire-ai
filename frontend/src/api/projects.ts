/**
 * 项目相关 API (C端)
 */
import request from './request'
import type { ProjectCreate, Project } from './types'

const API_PREFIX = '/api/v1/client'

export function listProjects() {
  return request.get<Project[]>(`${API_PREFIX}/projects`)
}

export function createProject(data: ProjectCreate) {
  return request.post<Project>(`${API_PREFIX}/projects`, data)
}

export function getActiveProject() {
  return request.get<Project>(`${API_PREFIX}/projects/active`)
}

/** project_id 为 UUID 字符串 */
export function switchProject(projectId: string | number) {
  return request.post(`${API_PREFIX}/projects/switch`, {
    project_id: String(projectId),
  })
}

export function getProjectOptions() {
  return request.get(`${API_PREFIX}/projects/options`)
}

export function getProject(projectId: number | string) {
  return request.get<Project>(`${API_PREFIX}/projects/${projectId}`)
}

export function updateProject(projectId: number | string, data: Partial<ProjectCreate>) {
  return request.put<Project>(`${API_PREFIX}/projects/${projectId}`, data)
}

export function deleteProject(projectId: number | string) {
  return request.delete(`${API_PREFIX}/projects/${projectId}`)
}

/** AI 智能填写 - IP 信息采集对话 */
export function aiCollect(data: { messages: Array<{ role: string; content: string }> }) {
  return request.post(`${API_PREFIX}/projects/ai-collect`, data)
}

/** 新建项目：生成 IP 定位报告 */
export function generateIpReport(data: Record<string, unknown>) {
  return request.post(`${API_PREFIX}/projects/generate-ip-report`, data)
}

/** 编辑已有项目：与新建同一 POST 地址，body 附加 project_id 以重新生成报告 */
export function generateIpReportForEdit(projectId: string | number, data: Record<string, unknown>) {
  const sid = String(projectId).trim()
  if (!sid) {
    return Promise.reject(new Error('project_id 无效'))
  }
  const project_id = /^\d+$/.test(sid) ? Number(sid) : sid
  return request.post(`${API_PREFIX}/projects/generate-ip-report`, {
    ...data,
    project_id,
  })
}
