/**
 * 自动剪辑演示的本地状态。
 * 只保存文本、编号和参数，按模块和当前用户隔离，不碰登录与项目缓存。
 */
import { removePhoto } from './photos'
import { reactive } from 'vue'
import { ANALYZE_MS, clearLocalMedia, defaultAudio, EDIT_MS, freshCover, localMediaSnapshot, replaceLocalMedia } from './library'
import { alignSample } from './demoCut'
import { usesDingmaSample } from './samplePack'
import { applyTemplate, buildSeeds, cutFrom, planFrom, templateFor } from './seed'
import type { CreateDraft, CutSnapshot, EditMode, PlanBackfill, SampleMedia, Segment, Task, VersionSnap } from './types'

interface PersistedShape {
  initialized: boolean
  tasks: Task[]
  localMedia?: SampleMedia[]
}

interface AutoEditState {
  initialized: boolean
  tasks: Task[]
  memoryOnly: boolean
  booted: boolean
}

export const autoEditState = reactive<AutoEditState>({
  initialized: false,
  tasks: [],
  memoryOnly: false,
  booted: false,
})

function userKey(): string {
  try {
    const raw = localStorage.getItem('sf_user_info')
    const info = raw ? (JSON.parse(raw) as Record<string, unknown>) : null
    const id = info?.id ?? info?.userId ?? info?.uid ?? info?.nickname
    return id ? String(id) : 'anonymous'
  } catch {
    return 'anonymous'
  }
}

let lockedStorageKey = ''

function storageKey(): string {
  if (!lockedStorageKey) lockedStorageKey = `sf_auto_edit_demo_v1:${userKey()}`
  return lockedStorageKey
}

function clone<T>(value: T): T {
  return JSON.parse(JSON.stringify(value)) as T
}

function newId(): string {
  return `ae_${Date.now().toString(36)}_${Math.random().toString(36).slice(2, 8)}`
}

export function persist(): void {
  if (!autoEditState.booted) return
  try {
    const payload: PersistedShape = {
      initialized: autoEditState.initialized,
      tasks: clone(autoEditState.tasks),
      localMedia: localMediaSnapshot(),
    }
    localStorage.setItem(storageKey(), JSON.stringify(payload))
    autoEditState.memoryOnly = false
    for (const task of autoEditState.tasks) {
      if (task.saveState === 'local-only') task.saveState = 'saved'
    }
  } catch {
    autoEditState.memoryOnly = true
    for (const task of autoEditState.tasks) task.saveState = 'local-only'
  }
}

let persistTimer = 0

export function persistSoon(): void {
  if (persistTimer) window.clearTimeout(persistTimer)
  persistTimer = window.setTimeout(() => {
    persistTimer = 0
    persist()
  }, 200)
}

function touch(task: Task): void {
  task.updatedAt = Date.now()
  task.saveState = autoEditState.memoryOnly ? 'local-only' : 'saved'
  persistSoon()
}

function load(): void {
  try {
    const raw = localStorage.getItem(storageKey())
    if (!raw) {
      autoEditState.tasks = buildSeeds().map(normalizeTask)
      autoEditState.initialized = true
      replaceLocalMedia([])
      return
    }
    const parsed = JSON.parse(raw) as PersistedShape
    autoEditState.initialized = parsed.initialized === true
    autoEditState.tasks = Array.isArray(parsed.tasks) ? parsed.tasks.map(normalizeTask) : []
    replaceLocalMedia(Array.isArray(parsed.localMedia) ? parsed.localMedia : [])
    if (!autoEditState.initialized && autoEditState.tasks.length === 0) {
      autoEditState.tasks = buildSeeds().map(normalizeTask)
      autoEditState.initialized = true
    }
  } catch {
    autoEditState.memoryOnly = true
    autoEditState.tasks = buildSeeds().map(normalizeTask)
    autoEditState.initialized = true
    replaceLocalMedia([])
  }
}

/** 用开始时间补齐已经走完的阶段。只改状态，不负责跳转页面。 */
export function reconcileTask(task: Task, now = Date.now()): boolean {
  let changed = false
  if (task.status === 'analyzing' && task.phaseStartedAt) {
    if (now - task.phaseStartedAt >= ANALYZE_MS) {
      if (task.mode === 'one_click') {
        task.status = 'editing'
        task.phaseStartedAt = task.phaseStartedAt + ANALYZE_MS
        if (!task.sampleId) task.plan = planFrom(task.segments, task.openingId)
        task.editOrder = [task.openingId, ...task.plan.filter((item) => item.keep).map((item) => item.segmentId)]
        changed = true
      } else {
        task.status = 'awaiting_plan'
        task.step = 'plan'
        task.phaseStartedAt = null
        changed = true
      }
    }
  }
  if (task.status === 'editing' && task.phaseStartedAt) {
    if (now - task.phaseStartedAt >= EDIT_MS) {
      task.status = 'awaiting_review'
      task.step = 'review'
      task.phaseStartedAt = null
      if (task.editOrder.length === 0) {
        task.editOrder = [task.openingId, ...task.plan.filter((item) => item.keep).map((item) => item.segmentId)]
      }
      task.lockedCut = cutFrom(task)
      if (!task.versions.some((version) => version.name === '初剪完成')) {
        task.versions.push(makeVersion(task, '初剪完成'))
      }
      changed = true
    }
  }
  if (changed) task.updatedAt = now
  return changed
}

function reconcileAll(): boolean {
  let changed = false
  for (const task of autoEditState.tasks) {
    if (reconcileTask(task)) changed = true
  }
  return changed
}

function normalizeTask(task: Task): Task {
  task.segments ||= []
  task.plan ||= []
  task.editOrder ||= []
  task.versions ||= []
  task.undo ||= []
  task.redo ||= []
  task.audio ||= defaultAudio()
  task.cover ||= freshCover(task.projectId)
  if (task.projectId === 'breakfast' && task.cover.candidates[0]?.name === '订单反差') {
    task.cover.candidates = freshCover(task.projectId).candidates
  }
  task.cover.scale ||= 100
  task.cover.y34 ||= 69
  task.cover.y916 ||= 70
  task.openings ||= []
  task.playheadMs ||= 0
  if (!task.understood) {
    task.understood = { point: '', question: '', quote: '', before: '', after: '', limit: '', sourceKind: 'summary', gaps: [] }
  }
  task.understood.before ||= ''
  task.understood.after ||= task.understood.point
  task.understood.limit ||= ''
  task.understood.sourceKind ||= 'summary'
  task.understood.gaps ||= []
  if (task.origin === 'seed' && !task.understood.before) {
    task.understood = clone(templateFor(task.projectId).understood)
  }
  task.planBackfill ||= null
  if (task.projectId === 'breakfast') {
    task.sampleId = null
    const step = task.segments.find(item => item.id === 'seg-bridge')
    if (step?.scene === 'orders') step.scene = 'talk'
  }
  task.sampleId ||= usesDingmaSample(task.projectId, task.draft?.mains ?? []) ? 'dingma-cut' : null
  task.chapterOrder = task.chapterOrder?.length ? task.chapterOrder : [0, 1, 2, 3, 4]
  task.chapterExcluded ||= []
  task.openingChapter = task.openingChapter === 2 ? 2 : 0
  task.reviewDecisions ||= {}
  if (task.sampleId && task.segments.some(seg => seg.text !== seg.originalText) && !task.segments.some(seg => seg.id === 'line-0')) {
    task.versions.push(makeVersion(task, '旧版字幕记录'))
  }
  alignSample(task)
  if (task.status === 'awaiting_plan') task.editOrder = []
  if (task.status === 'awaiting_review' && !task.editOrder.length) {
    task.status = 'awaiting_plan'
    task.step = 'plan'
  }
  if (task.lockedCut && !task.lockedCut.chapterOrder) task.lockedCut = cutFrom(task)
  return task
}

function boot(): void {
  if (typeof window === 'undefined') return
  load()
  window.addEventListener('pagehide', () => {
    if (persistTimer) persist()
  })
  reconcileAll()
  autoEditState.booted = true
  persist()
  const holder = globalThis as { __aeClock?: number }
  if (holder.__aeClock) window.clearInterval(holder.__aeClock)
  holder.__aeClock = window.setInterval(() => {
    // 主布局异步加载账号。切换时按原账号落盘，再独立载入新账号，不合并两份数据。
    const key = `sf_auto_edit_demo_v1:${userKey()}`
    if (key !== lockedStorageKey) {
      if (persistTimer) {
        window.clearTimeout(persistTimer)
        persistTimer = 0
        persist()
      }
      lockedStorageKey = key
      load()
      reconcileAll()
      persist()
    } else if (reconcileAll()) persist()
  }, 200)
}

boot()

export function listTasks(): Task[] {
  return [...autoEditState.tasks].sort((a, b) => b.updatedAt - a.updatedAt)
}

export function getTask(id: string | undefined): Task | null {
  if (!id) return null
  return autoEditState.tasks.find((task) => task.id === id) ?? null
}

export function restoreSeeds(): void {
  const seeds = buildSeeds()
  for (const seed of seeds) {
    if (!autoEditState.tasks.some((task) => task.id === seed.id)) {
      autoEditState.tasks.push(normalizeTask(seed))
    }
  }
  autoEditState.initialized = true
  persist()
}

function clearPhotos(task: Task) {
  for (const snap of [task, ...task.versions]) {
    if (snap.cover.photoId) removePhoto(snap.cover.photoId)
  }
}

export function clearDemoData(): void {
  autoEditState.tasks.forEach(clearPhotos)
  autoEditState.tasks = []
  autoEditState.initialized = true
  clearLocalMedia()
  persist()
}

/** 本机素材登记后立刻落盘，刷新后还能看到文件名。 */
export function persistLocalMedia(): void {
  persist()
}

function makeVersion(task: Task, name: string, cut?: CutSnapshot): VersionSnap {
  const source = cut ?? cutFrom(task)
  return {
    ...source,
    id: newId(),
    name,
    createdAt: Date.now(),
  }
}

export function saveNamedVersion(task: Task, name: string): void {
  const title = name.trim() || `版本 ${task.versions.length + 1}`
  task.versions.push(makeVersion(task, title))
  touch(task)
}

export function restoreVersion(task: Task, versionId: string): void {
  const version = task.versions.find((item) => item.id === versionId)
  if (!version) return
  task.versions.push(makeVersion(task, '恢复前快照'))
  task.segments = clone(version.segments)
  if (task.projectId === 'breakfast') {
    const step = task.segments.find(item => item.id === 'seg-bridge')
    if (step?.scene === 'orders') step.scene = 'talk'
  }
  task.plan = clone(version.plan)
  task.editOrder = [...version.editOrder]
  task.openingId = version.openingId
  task.audio = clone(version.audio)
  task.beauty = version.beauty
  task.cover = clone(version.cover)
  if (task.projectId === 'breakfast' && task.cover.candidates[0]?.name === '订单反差') {
    task.cover.candidates = freshCover(task.projectId).candidates
  }
  task.draft.beauty = task.beauty
  task.chapterOrder = [...(version.chapterOrder ?? [0, 1, 2, 3, 4])]
  task.chapterExcluded = [...(version.chapterExcluded ?? [])]
  task.openingChapter = version.openingChapter ?? 0
  task.reviewDecisions = { ...version.reviewDecisions }
  task.clipIds = { ...version.clipIds }
  task.planFeedback = version.planFeedback
  task.splitAudio = version.splitAudio
  task.playheadMs = version.playheadMs ?? 0
  alignSample(task)
  task.undo = []
  task.redo = []
  task.status = task.editOrder.length ? 'awaiting_review' : 'awaiting_plan'
  task.step = task.editOrder.length ? 'review' : 'plan'
  task.lockedCut = task.editOrder.length ? cutFrom(task) : null
  touch(task)
}

function reopenIfCompleted(task: Task): void {
  if (task.status !== 'completed') return
  task.versions.push(makeVersion(task, '完成时的版本'))
  task.status = 'awaiting_review'
  if (task.step === 'plan') task.step = 'review'
}

export function beginContentEdit(task: Task): void {
  reopenIfCompleted(task)
  task.undo.push(clone(task.segments))
  if (task.undo.length > 20) task.undo.shift()
  task.redo = []
}

export function undoEdit(task: Task): void {
  const previous = task.undo.pop()
  if (!previous) return
  reopenIfCompleted(task)
  task.redo.push(clone(task.segments))
  task.segments = clone(previous)
  if (task.lockedCut && (task.status === 'awaiting_review' || task.status === 'completed')) {
    task.lockedCut = cutFrom(task)
  }
  touch(task)
}

export function redoEdit(task: Task): void {
  const next = task.redo.pop()
  if (!next) return
  reopenIfCompleted(task)
  task.undo.push(clone(task.segments))
  task.segments = clone(next)
  if (task.lockedCut && (task.status === 'awaiting_review' || task.status === 'completed')) {
    task.lockedCut = cutFrom(task)
  }
  touch(task)
}

export function rememberReviewStep(task: Task, step: Task['step']): void {
  if (task.step === step) return
  if (step === 'review' || step === 'cover' || step === 'handoff') {
    task.step = step
    persistSoon()
  }
}

export function upsertDraft(draft: CreateDraft, taskId?: string | null): Task {
  const existing = taskId ? getTask(taskId) : null
  if (existing) {
    if (existing.status !== 'draft') return existing
    existing.draft = clone(draft)
    existing.projectId = draft.projectId || existing.projectId
    existing.name = draft.name.trim() || '未命名剪辑'
    existing.mode = draft.mode
    existing.beauty = draft.beauty
    touch(existing)
    return existing
  }
  const projectId = draft.projectId || 'dingma'
  const task = buildShell(projectId, draft, 'draft')
  task.name = draft.name.trim() || '未命名剪辑'
  autoEditState.tasks.push(task)
  persist()
  return task
}

function buildShell(projectId: string, draft: CreateDraft, status: Task['status']): Task {
  const task = buildSeeds()[0]!
  const fresh = clone(task)
  fresh.id = newId()
  fresh.origin = 'user'
  fresh.status = status
  fresh.projectId = projectId
  fresh.draft = clone(draft)
  fresh.mode = draft.mode
  fresh.createdAt = Date.now()
  fresh.updatedAt = Date.now()
  fresh.versions = []
  fresh.undo = []
  fresh.redo = []
  fresh.failReason = ''
  fresh.failStage = null
  fresh.phaseStartedAt = null
  fresh.editOrder = []
  fresh.lockedCut = null
  fresh.playheadMs = 0
  fresh.cover.selected = null
  applyTemplate(fresh, projectId)
  fresh.beauty = draft.beauty
  return fresh
}

let submitLock = false

export function submitNewTask(draft: CreateDraft, taskId?: string | null): Task | null {
  if (submitLock) return null
  if (!draft.projectId || draft.mains.length === 0) return null
  submitLock = true
  try {
    const existing = taskId ? getTask(taskId) : null
    if (existing && existing.status !== 'draft') return null
    const task = existing ?? buildShell(draft.projectId, draft, 'analyzing')
    if (!existing) autoEditState.tasks.push(task)
    task.draft = clone(draft)
    task.projectId = draft.projectId
    task.name = draft.name.trim() || '未命名剪辑'
    task.mode = draft.mode
    task.beauty = draft.beauty
    applyTemplate(task, draft.projectId)
    alignSample(task)
    task.status = 'analyzing'
    task.step = 'processing'
    task.phaseStartedAt = Date.now()
    task.failStage = null
    task.failReason = ''
    task.editOrder = []
    task.lockedCut = null
    touch(task)
    return task
  } finally {
    window.setTimeout(() => {
      submitLock = false
    }, 400)
  }
}

export function saveSettings(task: Task, draft: CreateDraft): void {
  if (draft.projectId !== task.projectId || !draft.mains.length) return
  if (task.draft.mains.join() !== draft.mains.join()) beforePlanChange(task)
  else if (JSON.stringify(task.draft) !== JSON.stringify(draft)) reopenIfCompleted(task)
  task.draft = clone(draft)
  task.draft.mode = task.mode
  task.name = draft.name.trim() || task.name
  task.beauty = draft.beauty
  touch(task)
}

export function renameTask(task: Task, name: string): void {
  const next = name.trim()
  if (!next) return
  task.name = next
  task.draft.name = next
  touch(task)
}

export function duplicateTask(task: Task): Task {
  const copy = buildShell(task.projectId, task.draft, 'draft')
  copy.name = `${task.name} 副本`
  copy.draft.name = copy.name
  autoEditState.tasks.push(copy)
  persist()
  return copy
}

export function cancelPhase(task: Task): void {
  if (task.status === 'analyzing') {
    task.status = 'draft'
    task.phaseStartedAt = null
    touch(task)
    return
  }
  if (task.status === 'editing') {
    task.editOrder = []
    task.status = 'awaiting_plan'
    task.step = 'plan'
    task.phaseStartedAt = null
    touch(task)
  }
}

export function removeTask(task: Task): void {
  clearPhotos(task)
  if (task.status === 'analyzing' || task.status === 'editing') cancelPhase(task)
  autoEditState.tasks = autoEditState.tasks.filter((item) => item.id !== task.id)
  persist()
}

export function retryFailed(task: Task): void {
  const stage = task.failStage ?? 'editing'
  task.status = stage
  task.phaseStartedAt = Date.now()
  task.failReason = ''
  task.step = 'processing'
  touch(task)
}

export function backToFix(task: Task): 'draft' | 'plan' {
  if (task.failStage === 'analyzing') {
    task.status = 'draft'
    task.phaseStartedAt = null
    touch(task)
    return 'draft'
  }
  task.status = 'awaiting_plan'
  task.editOrder = []
  task.step = 'plan'
  task.phaseStartedAt = null
  touch(task)
  return 'plan'
}

export function setOpening(task: Task, segmentId: string): void {
  if (task.openingId === segmentId) return
  beforePlanChange(task)
  const previous = task.openingId
  task.openingId = segmentId
  task.plan = task.plan.filter((item) => item.segmentId !== segmentId)
  if (previous && !task.plan.some((item) => item.segmentId === previous)) {
    task.plan.push({ segmentId: previous, keep: true })
  }
  task.plan.sort((a, b) => {
    const left = task.segments.find((segment) => segment.id === a.segmentId)?.sourceOrder ?? 0
    const right = task.segments.find((segment) => segment.id === b.segmentId)?.sourceOrder ?? 0
    return left - right
  })
  touch(task)
}

export function movePlan(task: Task, segmentId: string, direction: -1 | 1): void {
  const index = task.plan.findIndex((item) => item.segmentId === segmentId)
  const target = index + direction
  if (index < 0 || target < 0 || target >= task.plan.length) return
  beforePlanChange(task)
  const [item] = task.plan.splice(index, 1)
  if (item) task.plan.splice(target, 0, item)
  touch(task)
}

export function toggleKeep(task: Task, segmentId: string): void {
  const item = task.plan.find((entry) => entry.segmentId === segmentId)
  if (!item) return
  if (item.keep) {
    const kept = task.plan.filter((entry) => entry.keep).length
    if (kept <= 0) return
  }
  beforePlanChange(task)
  item.keep = !item.keep
  touch(task)
}

export function keptCount(task: Task): number {
  const body = task.plan.filter((item) => item.keep).length
  return body + (task.openingId ? 1 : 0)
}

/** 把回填方案写进任务。persistNow 为 false 时只改内存，供启动补齐使用。 */
export function applyPlanBackfill(task: Task, payload: PlanBackfill, persistNow = true): void {
  reopenIfCompleted(task)
  task.planBackfill = clone(payload)
  task.understood = {
    ...task.understood,
    point: payload.after,
    question: payload.before,
    quote: payload.quote,
    before: payload.before,
    after: payload.after,
    limit: payload.limit,
    sourceKind: payload.sourceKind,
    gaps: [...payload.gaps],
  }
  task.draft.title = payload.title
  task.draft.topics = payload.topic
  if (persistNow) touch(task)
}

function beforePlanChange(task: Task) {
  if (task.status === 'completed' || task.status === 'awaiting_review') {
    task.versions.push(makeVersion(task, '改方案前的版本'))
  }
  task.status = 'awaiting_plan'
  task.step = 'plan'
  task.editOrder = []
  task.lockedCut = null
  task.cover.selected = null
  task.playheadMs = 0
}

export function savePlanFeedback(task: Task, note: string) {
  reopenIfCompleted(task)
  task.planFeedback = note
  touch(task)
}

export function chooseSampleOpening(task: Task, chapterIndex: number): void {
  const next = chapterIndex === 2 ? 2 : 0
  if (task.openingChapter === next) return
  beforePlanChange(task)
  task.openingChapter = next
  task.chapterExcluded = task.chapterExcluded.filter((item) => item !== next)
  task.chapterOrder = [next, ...task.chapterOrder.filter((item) => item !== next)]
  alignSample(task)
  touch(task)
}

export function moveSampleChapter(task: Task, orderIndex: number, direction: -1 | 1): void {
  const target = orderIndex + direction
  if (orderIndex <= 0 || target <= 0 || target >= task.chapterOrder.length) return
  const next = [...task.chapterOrder]
  const [item] = next.splice(orderIndex, 1)
  if (item == null) return
  next.splice(target, 0, item)
  beforePlanChange(task)
  task.chapterOrder = next
  alignSample(task)
  touch(task)
}

export function toggleSampleChapter(task: Task, chapterIndex: number): void {
  if (chapterIndex === task.chapterOrder[0]) return
  beforePlanChange(task)
  if (task.chapterExcluded.includes(chapterIndex)) {
    task.chapterExcluded = task.chapterExcluded.filter((item) => item !== chapterIndex)
  } else {
    task.chapterExcluded = [...task.chapterExcluded, chapterIndex]
  }
  alignSample(task)
  touch(task)
}

export function resetSamplePlan(task: Task): void {
  if (task.openingChapter === 0 && !task.chapterExcluded.length && task.chapterOrder.join() === '0,1,2,3,4') return
  beforePlanChange(task)
  task.chapterOrder = [0, 1, 2, 3, 4]
  task.chapterExcluded = []
  task.openingChapter = 0
  alignSample(task)
  touch(task)
}

export function setReviewDecision(task: Task, issueId: string, decision: string): void {
  reopenIfCompleted(task)
  task.reviewDecisions = { ...task.reviewDecisions, [issueId]: decision }
  if (!decision.startsWith('使用实拍')) delete task.clipIds?.[issueId]
  touch(task)
}

export function commitPlan(task: Task): void {
  if (task.lockedCut) {
    task.versions.push(makeVersion(task, '改方案前的版本'))
  }
  const body = task.plan.filter((item) => item.keep).map((item) => item.segmentId)
  task.editOrder = [task.openingId, ...body.filter((id) => id !== task.openingId)]
  task.lockedCut = null
  task.playheadMs = 0
  task.status = 'editing'
  task.step = 'processing'
  task.phaseStartedAt = Date.now()
  task.failStage = null
  task.failReason = ''
  touch(task)
}

export function updateSegment(task: Task, segmentId: string, recipe: (segment: Segment) => void, recordHistory: boolean): void {
  const segment = task.segments.find((item) => item.id === segmentId)
  if (!segment) return
  if (recordHistory) beginContentEdit(task)
  else reopenIfCompleted(task)
  recipe(segment)
  if (task.lockedCut && (task.status === 'awaiting_review' || task.status === 'completed')) {
    task.lockedCut = cutFrom(task)
  }
  touch(task)
}

export function setPlayhead(task: Task, ms: number, durationMs: number): void {
  const next = Math.min(Math.max(0, ms), Math.max(0, durationMs))
  if (task.playheadMs === next) return
  task.playheadMs = next
  persistSoon()
}

export function setBeauty(task: Task, level: Task['beauty']): void {
  if (task.beauty === level) return
  reopenIfCompleted(task)
  task.beauty = level
  task.draft.beauty = level
  if (task.lockedCut) task.lockedCut = cutFrom(task)
  touch(task)
}

export function updateAudio(task: Task, recipe: (audio: Task['audio']) => void): void {
  reopenIfCompleted(task)
  recipe(task.audio)
  if (task.lockedCut) task.lockedCut = cutFrom(task)
  touch(task)
}

export function updateCover(task: Task, recipe: (cover: Task['cover']) => void, substantive: boolean): void {
  if (substantive) reopenIfCompleted(task)
  const oldPhoto = task.cover.photoId
  recipe(task.cover)
  if (oldPhoto && task.cover.photoId !== oldPhoto && !task.versions.some(v => v.cover.photoId === oldPhoto)) {
    removePhoto(oldPhoto)
  }
  touch(task)
}

export function setSplitAudio(task: Task, split: boolean) {
  if (Boolean(task.splitAudio) === split) return
  reopenIfCompleted(task)
  task.splitAudio = split
  touch(task)
}

export function finishDemo(task: Task): void {
  task.status = 'completed'
  task.step = 'handoff'
  task.lockedCut = cutFrom(task)
  touch(task)
}

export function modeLabel(mode: EditMode): string {
  return mode === 'director' ? '导演模式' : '一键剪辑'
}

export function memoryWarning(): string {
  return autoEditState.memoryOnly ? '本次仅在当前页面保留' : ''
}
