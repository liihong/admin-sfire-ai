/**
 * 排产任务：API 与本地 PipelineTask 结构互转
 */
import { ref, type Ref } from 'vue'
import { useAuth } from '@/composables/useAuth'
import {
  listProductionTasks,
  createProductionTask,
  updateProductionTask,
  deleteProductionTask,
  patchProductionTaskCollaborator,
  PIPELINE_CODE_TO_LABEL,
  PIPELINE_STATUS_TO_CODE,
  type PipelineStatusCode,
} from '@/api/productionTasks'
import { listProjectMembers } from '@/api/projectMembers'

export type LocalPipelineTask = {
  id: number
  createDate: string
  createTime: string
  publishTitle: string
  topics: string[]
  scriptContent: string
  /** YYYY-MM-DDTHH:mm */
  publishAt: string
  executorIds: number[]
  status: string
}

export type PipelineTeamMember = { id: number; name: string; color: string }

const MEMBER_COLORS = ['#2563eb', '#f97316', '#10b981', '#7c3aed', '#e11d48']

function memberColor(userId: number): string {
  return MEMBER_COLORS[Math.abs(userId) % MEMBER_COLORS.length]
}

function pad2(n: number): string {
  return String(n).padStart(2, '0')
}

function splitCreatedAt(iso: string | null | undefined): { createDate: string; createTime: string } {
  if (!iso) return { createDate: '--', createTime: '--' }
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return { createDate: '--', createTime: '--' }
  return {
    createDate: `${pad2(d.getMonth() + 1)}-${pad2(d.getDate())}`,
    createTime: `${pad2(d.getHours())}:${pad2(d.getMinutes())}`,
  }
}

function publishAtToInput(v: string | Date | null | undefined): string {
  if (!v) return ''
  const d = typeof v === 'string' ? new Date(v) : v
  if (Number.isNaN(d.getTime())) return ''
  return `${d.getFullYear()}-${pad2(d.getMonth() + 1)}-${pad2(d.getDate())}T${pad2(d.getHours())}:${pad2(d.getMinutes())}`
}

function publishInputToApi(isoLocal: string): string | null {
  const t = isoLocal?.trim()
  if (!t) return null
  const m = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})/.exec(t)
  if (!m) return null
  return `${m[1]}-${m[2]}-${m[3]}T${m[4]}:${m[5]}:00`
}

export function apiTaskToLocal(raw: Record<string, unknown>): LocalPipelineTask {
  const { createDate, createTime } = splitCreatedAt(raw.created_at as string)
  const code = raw.pipeline_status as PipelineStatusCode
  const status =
    (raw.pipeline_status_label as string) ||
    PIPELINE_CODE_TO_LABEL[code] ||
    '待拍摄'
  const assignees = (raw.assignees as { user_id: number }[]) || []
  return {
    id: Number(raw.id),
    createDate,
    createTime,
    publishTitle: String(raw.publish_title ?? ''),
    topics: Array.isArray(raw.topics) ? raw.topics.map(String) : [],
    scriptContent: String(raw.script_content ?? ''),
    publishAt: publishAtToInput(raw.publish_at as string),
    executorIds: assignees.map((a) => Number(a.user_id)),
    status,
  }
}

function localToCreateBody(task: LocalPipelineTask) {
  const statusCode = PIPELINE_STATUS_TO_CODE[task.status] || 'shooting'
  return {
    publish_title: task.publishTitle,
    topics: task.topics,
    script_content: task.scriptContent,
    publish_at: publishInputToApi(task.publishAt),
    pipeline_status: statusCode,
    assignee_user_ids: task.executorIds,
  }
}

export function currentUserIdFromAuth(): number | null {
  const info = useAuth().getUserInfo() as Record<string, unknown> | null
  if (!info) return null
  const raw = info.id ?? info.userId ?? info.user_id
  if (raw == null) return null
  const n = Number(raw)
  return Number.isFinite(n) ? n : null
}

export function useProductionPipeline(
  projectId: Ref<string | number>,
  options?: { defaultScope?: 'all' | 'mine'; collaborator?: boolean },
) {
  const tasks = ref<LocalPipelineTask[]>([])
  const members = ref<PipelineTeamMember[]>([])
  const scope = ref<'all' | 'mine'>(
    options?.collaborator ? 'mine' : (options?.defaultScope ?? 'all'),
  )
  const loading = ref(false)

  async function loadMembers(includeSelfAsOwner = true) {
    const pid = projectId.value
    if (!pid) return
    try {
      const res = (await listProjectMembers(pid)) as { members?: Record<string, unknown>[] }
      const list = res?.members ?? []
      const mapped: PipelineTeamMember[] = list.map((m) => {
        const user = (m.user as Record<string, unknown>) || {}
        const uid = Number(m.user_id ?? user.id)
        const name =
          String(user.nickname || user.phone || uid || '成员').trim() || '成员'
        return { id: uid, name, color: memberColor(uid) }
      })
      if (includeSelfAsOwner) {
        const selfId = currentUserIdFromAuth()
        if (selfId != null && !mapped.some((x) => x.id === selfId)) {
          const info = useAuth().getUserInfo() as Record<string, unknown> | null
          const name = String(info?.nickname || info?.phone || '我')
          mapped.unshift({ id: selfId, name, color: memberColor(selfId) })
        }
      }
      members.value = mapped
    } catch {
      members.value = []
      const selfId = currentUserIdFromAuth()
      if (selfId != null) {
        members.value = [{ id: selfId, name: '我', color: memberColor(selfId) }]
      }
    }
  }

  async function loadTasks() {
    const pid = projectId.value
    if (!pid) return
    loading.value = true
    try {
      const res = (await listProductionTasks(pid, {
        scope: scope.value,
        pageNum: 1,
        pageSize: 100,
      })) as { list?: Record<string, unknown>[] }
      const list = res?.list ?? []
      tasks.value = list.map((row) => apiTaskToLocal(row))
    } finally {
      loading.value = false
    }
  }

  async function refreshAll(includeOwnerInMembers = true) {
    await Promise.all([loadMembers(includeOwnerInMembers), loadTasks()])
  }

  async function createTask(task: LocalPipelineTask) {
    const body = localToCreateBody(task)
    await createProductionTask(projectId.value, body)
    await loadTasks()
  }

  async function updateTaskFull(task: LocalPipelineTask) {
    await updateProductionTask(projectId.value, task.id, localToCreateBody(task))
    await loadTasks()
  }

  async function patchTaskCollaborator(
    taskId: number,
    data: { pipeline_status?: PipelineStatusCode; publish_at?: string | null },
  ) {
    await patchProductionTaskCollaborator(projectId.value, taskId, data)
    await loadTasks()
  }

  async function removeTask(taskId: number) {
    await deleteProductionTask(projectId.value, taskId)
    await loadTasks()
  }

  function membersByIds(ids: number[]): PipelineTeamMember[] {
    const map = new Map(members.value.map((m) => [m.id, m]))
    return ids.map((id) => map.get(id)).filter(Boolean) as PipelineTeamMember[]
  }

  return {
    tasks,
    members,
    scope,
    loading,
    loadMembers,
    loadTasks,
    refreshAll,
    createTask,
    updateTaskFull,
    patchTaskCollaborator,
    removeTask,
    membersByIds,
    publishInputToApi,
  }
}