import { ANALYZE_MS, EDIT_MS } from './library'
import type { StepId, Task, TaskStatus } from './types'

export const STATUS_LABEL: Record<TaskStatus, string> = {
  draft: '草稿',
  analyzing: '分析中',
  awaiting_plan: '待确认',
  editing: '剪辑中',
  awaiting_review: '待审片',
  completed: '已完成',
  failed: '失败',
}

export const STEP_LABEL: Record<StepId, string> = {
  plan: '导演方案',
  processing: '处理进度',
  review: '审片',
  cover: '封面',
  handoff: '剪映交接',
}

const PREVIEW_READY: TaskStatus[] = ['awaiting_review', 'completed']

export function hasPreview(task: Task): boolean {
  return PREVIEW_READY.includes(task.status) && task.editOrder.length > 0
}

export function preferredStep(task: Task): StepId {
  if (task.status === 'analyzing' || task.status === 'editing' || task.status === 'failed') return 'processing'
  if (task.status === 'awaiting_plan') return 'plan'
  if (task.status === 'completed') return 'handoff'
  if (task.step === 'cover' || task.step === 'handoff' || task.step === 'review') return task.step
  return 'review'
}

export function stepAllowed(task: Task, step: StepId): { ok: boolean; reason: string } {
  if (task.status === 'draft') {
    return { ok: false, reason: '这份草稿还停在新建里，先把项目和素材补完。' }
  }
  if (step === 'processing') return { ok: true, reason: '' }
  if (step === 'plan') {
    if (task.status === 'editing') return { ok: false, reason: '取消初剪后可以调整方案。' }
    if (task.status === 'analyzing') return { ok: false, reason: '还在分析，方案出来后才能打开。' }
    if (task.status === 'failed') return { ok: false, reason: '请在进度页重试或返回修改。' }
    return { ok: true, reason: '' }
  }
  if (!hasPreview(task)) {
    if (task.status === 'awaiting_plan') return { ok: false, reason: '还没确认方案，审片、封面和交接要等模拟初剪结束。' }
    if (task.status === 'editing' || task.status === 'analyzing') {
      return { ok: false, reason: '初剪还没生成预览，要等这一步模拟结束。' }
    }
    if (task.status === 'failed') return { ok: false, reason: '这一版还没有可审的预览，先重试失败的阶段。' }
    return { ok: false, reason: '还没有可播放的演示预览。' }
  }
  return { ok: true, reason: '' }
}

export function primaryAction(task: Task): { label: string; step: StepId | 'draft' } {
  if (task.status === 'draft') return { label: '继续填写', step: 'draft' }
  if (task.status === 'analyzing' || task.status === 'editing') return { label: '查看进度', step: 'processing' }
  if (task.status === 'awaiting_plan') return { label: '确认方案', step: 'plan' }
  if (task.status === 'failed') return { label: '查看原因', step: 'processing' }
  if (task.status === 'completed') return { label: '查看结果', step: 'handoff' }
  const step = preferredStep(task)
  return { label: step === 'cover' ? '继续封面' : step === 'handoff' ? '继续交接' : '继续审片', step }
}

export interface PhaseProgress {
  percent: number
  phase: string
  done: string[]
}

export function phaseProgress(task: Task, now = Date.now()): PhaseProgress {
  const done: string[] = []
  if (task.status !== 'draft') done.push('已接收示例素材')
  if (task.status === 'analyzing' && task.phaseStartedAt) {
    const ratio = Math.min(1, Math.max(0, (now - task.phaseStartedAt) / ANALYZE_MS))
    return { percent: Math.round(ratio * 40), phase: '正在分析样片', done }
  }
  if (task.status === 'failed' && task.failStage === 'analyzing') return { percent: 18, phase: '素材分析中断', done }
  done.push('已整理口播和候选开头')
  if (task.status !== 'awaiting_plan') done.push(task.mode === 'director' ? '已确认导演方案' : '已采用推荐方案')
  if (task.status === 'awaiting_plan') {
    return { percent: 40, phase: '分析已完成，等你确认方案', done }
  }
  if (task.status === 'editing' && task.phaseStartedAt) {
    const ratio = Math.min(1, Math.max(0, (now - task.phaseStartedAt) / EDIT_MS))
    return { percent: Math.round(40 + ratio * 60), phase: '正在生成初剪预览', done }
  }
  if (task.status === 'failed') {
    return {
      percent: task.failStage === 'analyzing' ? 18 : 68,
      phase: '初剪中断',
      done,
    }
  }
  if (hasPreview(task) || task.status === 'completed') {
    done.push('模拟初剪已完成')
    return { percent: 100, phase: '可以审片', done }
  }
  return { percent: 0, phase: '还没开始', done }
}
