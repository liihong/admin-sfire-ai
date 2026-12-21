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

export type MediaGroup = 'main' | 'broll' | 'script' | 'cover' | 'ref' | 'music' | 'brand'

export interface SampleMedia {
  id: string
  group: MediaGroup
  name: string
  durationLabel: string
  ratio: string
  scene: SegmentScene | 'pick' | 'box' | 'note' | 'poster'
  projects: string[]
  /** 本机选择的素材。画面只在当前会话预览，不上传。 */
  source?: 'sample' | 'local'
  mime?: string
  sizeLabel?: string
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
  clipType: string
  title: string
  topics: string
  platforms: string[]
  durationMin: string
  durationMax: string
  durationPreset: string
  ratio: string
  durationChoice: string
  style: string
  styleSource: string
  beauty: BeautyLevel
  notes: string
  noteTags: string[]
  keepQuote?: string
  privateInfo?: string
  referenceFocus?: string[]
  feelings: string[]
  editMethod: string
  mode: EditMode
  mains: string[]
  brolls: string[]
  scripts: string[]
  covers: string[]
  refs: string[]
  music: string[]
  brands: string[]
  pace: string
  enhance: string
  cameraMove: string
  kineticText: string
  bgm: string
  sfx: string
  brollPolicy: string
  subtitleStyle: string
  coverGen: string
  outputRes: string
  delivery: string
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
  photoId?: string
  active: 'A' | 'B' | 'C'
  ratio: '3:4' | '9:16'
  selected: 'A' | 'B' | 'C' | null
  candidates: CoverCandidate[]
  scale: number
  y34: number
  y916: number
}

export interface CutSnapshot {
  chapterOrder: number[]
  chapterExcluded: number[]
  openingChapter: number
  reviewDecisions: Record<string, string>
  playheadMs: number
  splitAudio?: boolean
  planFeedback?: string
  clipIds?: Record<string, string>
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

export type SourceKind = 'experience' | 'fact' | 'summary'

export interface PlanLine {
  text: string
  purpose: string
}

export interface PlanDrop {
  text: string
  reason: string
}

/** 外部剪辑结果回填后的方案。页面只展示，不再让用户挑选。 */
export interface PlanBackfill {
  raw?: string
  title: string
  topic: string
  copy: string
  before: string
  after: string
  quote: string
  limit: string
  sourceKind: SourceKind
  openingText: string
  openingReason: string
  unusedOpening: string
  kept: PlanLine[]
  dropped: PlanDrop[]
  gaps: string[]
  tradeoff: string
}

export interface Understood {
  point: string
  question: string
  quote: string
  /** 看之前观众以为怎样 */
  before: string
  /** 看到哪句原话或哪个动作后会改观 */
  after: string
  /** 最有分量的限定或反例 */
  limit: string
  /** 这句话来自经验、事实还是剪辑概括 */
  sourceKind: SourceKind
  /** 会影响判断的缺口。空数组表示可以按方案剪。 */
  gaps: string[]
}

export interface Task {
  splitAudio?: boolean
  planFeedback?: string
  clipIds?: Record<string, string>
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
  /** 已回填的剪辑方案。空表示还在等回填。 */
  planBackfill: PlanBackfill | null
  /** 明确选用的本地演示样片。空表示不读取样片时间表。 */
  sampleId: 'dingma-cut' | null
  /** 样片成片顺序，值为章节下标 */
  chapterOrder: number[]
  chapterExcluded: number[]
  /** 0 为订单反差开头，2 为加价对比开头 */
  openingChapter: number
  /** 重点复核决定，键为复核项 id */
  reviewDecisions: Record<string, string>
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
