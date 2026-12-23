/**
 * 项目成员 API（协作）
 */
import request from './request'

const API_PREFIX = '/api/v1/client'

export type ProjectMemberRole = 'editor' | 'operator'

export interface ProjectMemberItem {
  user_id: number
  phone?: string
  nickname?: string
  avatar?: string
  role: ProjectMemberRole
}

export function listProjectMembers(projectId: number | string) {
  return request.get<{ members: ProjectMemberItem[] }>(
    `${API_PREFIX}/projects/${projectId}/members`,
  )
}

export function inviteProjectMember(
  projectId: number | string,
  data: { phone: string; role: ProjectMemberRole },
) {
  return request.post(`${API_PREFIX}/projects/${projectId}/members`, data)
}

export function updateProjectMemberRole(
  projectId: number | string,
  userId: number,
  data: { role: ProjectMemberRole },
) {
  return request.patch(`${API_PREFIX}/projects/${projectId}/members/${userId}`, data)
}

export function removeProjectMember(projectId: number | string, userId: number) {
  return request.delete(`${API_PREFIX}/projects/${projectId}/members/${userId}`)
}