/** 自动剪辑演示的数据类型。时间一律用毫秒，避免秒的小数误差。 */

export type TaskStatus =
  | 'draft'
  | 'analyzing'
  | 'awaiting_plan'
  | 'editing'
  | 'awaiting_review'
  | 'completed'
  | 'failed'

export type StepId = 'plan' | 'processing' | 'review' | 'cover' | 'handoff'

export type EditMode = 'director' | 'one_click'

export type BeautyLevel = 'off' | 'natural' | 'medium'

export type SaveState = 'saved' | 'local-only'

export type KeywordPosition = 'top' | 'center' | 'bottom'

export type SegmentScene = 'talk' | 'orders' | 'check' | 'price' | 'question' | 'pack' | 'end'

export interface DemoProject {
  id: string
  name: string
  audience: string
  tone: string
  platform: string
  goal: string
  taboo: string
}

export interface SampleMedia {
  id: string
  group: 'main' | 'broll' | 'script' | 'cover'
  name: string
  durationLabel: string
  ratio: string
  scene: SegmentScene | 'pick' | 'box' | 'note' | 'poster'
  projects: string[]
  /** 本机选择的素材。画面只在当前会话预览，不上传。 */
  source?: 'sample' | 'local'
  mime?: string
}

export interface CreateDraft {
  projectId: string
  name: string
  audience: string
  tone: string
  platform: string
  goal: string
  taboo: string
  videoType: string
  ratio: string
  durationChoice: string
  style: string
  beauty: BeautyLevel
  notes: string
  mode: EditMode
  mains: string[]
  brolls: string[]
  scripts: string[]
  covers: string[]
}

export interface KeywordFx {
  id: string
  text: string
  /** 相对所在段落成片起点的偏移 */
  offsetMs: number
  durationMs: number
  color: string
  position: KeywordPosition
  enter: string
  exit: string
  enterSfx: string
  exitSfx: string
}

export interface Segment {
  id: string
  sourceOrder: number
  sourceStartMs: number
  durationMs: number
  text: string
  originalText: string
  roleLabel: string
  emotion: string
  shot: string
  musicNote: string
  scene: SegmentScene
  brollId: string | null
  brollHint: string
  note: string
  keywords: KeywordFx[]
}

export interface PlanItem {
  segmentId: string
  keep: boolean
}

export interface OpeningOption {
  id: string
  segmentId: string
  title: string
  reason: string
  preview: string
}

export interface AudioLane {
  volume: number
  muted: boolean
  name: string
}

export interface AudioState {
  voice: AudioLane
  music: AudioLane
  sfx: AudioLane
}

export interface CoverLine {
  text: string
  color: string
  size: number
  x: number
  y: number
}

export interface CoverCandidate {
  id: 'A' | 'B' | 'C'
  name: string
  bg: 'phone' | 'price' | 'face'
  layered: boolean
  blur: number
  line1: CoverLine
  line2: CoverLine
}

export interface CoverState {
  active: 'A' | 'B' | 'C'
  ratio: '3:4' | '9:16'
  selected: 'A' | 'B' | 'C' | null
  candidates: CoverCandidate[]
}

export interface CutSnapshot {
  segments: Segment[]
  plan: PlanItem[]
  editOrder: string[]
  openingId: string
  audio: AudioState
  beauty: BeautyLevel
  cover: CoverState
}

export interface VersionSnap extends CutSnapshot {
  id: string
  name: string
  createdAt: number
}

export interface Understood {
  point: string
  question: string
  quote: string
}

export interface Task {
  id: string
  projectId: string
  name: string
  status: TaskStatus
  mode: EditMode
  /** 上次停留的审片相关步骤，供「继续审片」恢复 */
  step: StepId
  createdAt: number
  updatedAt: number
  draft: CreateDraft
  openingId: string
  segments: Segment[]
  plan: PlanItem[]
  /** 确认方案后的成片顺序；空表示还没有预览 */
  editOrder: string[]
  audio: AudioState
  beauty: BeautyLevel
  cover: CoverState
  versions: VersionSnap[]
  /** 进入审片后冻结的成片。改方案时用它保留旧版，计划页的调整不会改写它 */
  lockedCut: CutSnapshot | null
  playheadMs: number
  phaseStartedAt: number | null
  failStage: 'analyzing' | 'editing' | null
  failReason: string
  understood: Understood
  openings: OpeningOption[]
  saveState: SaveState
  undo: Segment[][]
  redo: Segment[][]
  origin: 'seed' | 'user'
}

export interface TimelineKeyword extends KeywordFx {
  startMs: number
  endMs: number
  segmentId: string
}

export interface TimelineClip {
  segment: Segment
  startMs: number
  endMs: number
  keywords: TimelineKeyword[]
}

export interface SfxMark {
  id: string
  keywordId: string
  segmentId: string
  timeMs: number
  kind: 'enter' | 'exit'
  name: string
  missing: boolean
}
