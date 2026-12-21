import { defaultAudio, emptyDraft, freshCover, projectById } from './library'
import type { CreateDraft, CutSnapshot, KeywordFx, OpeningOption, Segment, SegmentScene, Task, Understood } from './types'

interface SegmentInput {
  id: string
  durationMs: number
  text: string
  roleLabel: string
  emotion: string
  shot: string
  musicNote: string
  scene: SegmentScene
  brollHint: string
  keywords?: KeywordFx[]
}

function keyword(partial: KeywordFx): KeywordFx {
  return partial
}

/** 顶妈样片。默认成片锚点：0、3.07、4.41、21.00、23.32、43.59、57.73 秒。 */
function dingmaSegments(): Segment[] {
  const priceWords: KeywordFx[] = [
    keyword({ id: 'k20', text: '+20', offsetMs: 0, durationMs: 600, color: '#ffffff', position: 'top', enter: '上浮', exit: '淡出', enterSfx: '轻点', exitSfx: '轻点' }),
    keyword({ id: 'k30', text: '+30', offsetMs: 680, durationMs: 600, color: '#f6c453', position: 'center', enter: '放大', exit: '下沉', enterSfx: '弹出', exitSfx: '弹出' }),
    keyword({ id: 'k100', text: '+100', offsetMs: 1360, durationMs: 600, color: '#b9d4ff', position: 'bottom', enter: '淡入', exit: '缩小', enterSfx: '硬币', exitSfx: '硬币' }),
  ]
  const inputs: SegmentInput[] = [
    { id: 'seg-open-a', durationMs: 3070, text: '越问的人，其实越不买。买的人直接转账。', roleLabel: '开场', emotion: '点破', shot: '中景', musicNote: '轻鼓点进来', scene: 'talk', brollHint: '开头留本人，把顾虑说完再切画面。' },
    { id: 'seg-bridge', durationMs: 1340, text: '你看我的订单都是……', roleLabel: '承接', emotion: '递话', shot: '中景', musicNote: '垫底', scene: 'orders', brollHint: '这里用示意订单墙即可，不要写真实单号。' },
    { id: 'seg-check', durationMs: 2770, text: '尺码、转账、地址。', roleLabel: '核单', emotion: '列举', shot: '手部', musicNote: '压低', scene: 'check', brollHint: '适合核对订单的动作。没有素材时留本人，不要提前放封箱。' },
    { id: 'seg-body-1', durationMs: 6820, text: '我以前也觉得，加十块钱客人都要跑。', roleLabel: '经历', emotion: '回想', shot: '中景', musicNote: '垫底', scene: 'talk', brollHint: '留本人讲经历。' },
    { id: 'seg-body-2', durationMs: 7000, text: '后来我才看懂，她们问的不是价格。', roleLabel: '经历', emotion: '转念', shot: '中景', musicNote: '垫底', scene: 'talk', brollHint: '留本人。' },
    { id: 'seg-price', durationMs: 2320, text: '加个 20，加个 30，她们直接加 100。', roleLabel: '重点', emotion: '上扬', shot: '中景', musicNote: '让开三个字', scene: 'price', brollHint: '三个数字各自做花字，不要合成一句。', keywords: priceWords },
    { id: 'seg-open-b', durationMs: 1460, text: '你为什么不敢加价？', roleLabel: '反问', emotion: '追问', shot: '近景', musicNote: '留白', scene: 'question', brollHint: '这是另一种开头，留本人表情。' },
    { id: 'seg-reply', durationMs: 9220, text: '你不敢加，是怕她不买。', roleLabel: '回应', emotion: '接住', shot: '中景', musicNote: '垫底', scene: 'talk', brollHint: '留本人。' },
    { id: 'seg-mid', durationMs: 9590, text: '可她要是真想买，购买信息自己就来了。', roleLabel: '回应', emotion: '收束', shot: '中景', musicNote: '垫底', scene: 'talk', brollHint: '留本人。' },
    { id: 'seg-pack', durationMs: 2460, text: '你帮我发，亲爱的。', roleLabel: '发货', emotion: '轻松', shot: '手部', musicNote: '轻一点', scene: 'pack', brollHint: '这句才适合封箱。问尺码的时候不要用这个画面。' },
    { id: 'seg-tail', durationMs: 11680, text: '所以你要先把货和价说清楚。', roleLabel: '收尾', emotion: '嘱咐', shot: '中景', musicNote: '垫底', scene: 'talk', brollHint: '留本人。' },
    { id: 'seg-end', durationMs: 1770, text: '能赚钱的人，到哪都能赚钱。', roleLabel: '收尾', emotion: '落点', shot: '中景', musicNote: '收住', scene: 'end', brollHint: '结尾留本人，停在最后一帧。' },
  ]
  return stampSource(inputs)
}

function breakfastSegments(): Segment[] {
  const inputs: SegmentInput[] = [
    { id: 'seg-open-a', durationMs: 4000, text: '早餐要热，步骤要少。', roleLabel: '开场', emotion: '干脆', shot: '中景', musicNote: '轻', scene: 'talk', brollHint: '留本人。' },
    { id: 'seg-bridge', durationMs: 6000, text: '锅热了再放蛋，不要一起倒进去。', roleLabel: '步骤', emotion: '说明', shot: '手部', musicNote: '轻', scene: 'talk', brollHint: '可以补一个锅的示意，本轮没有真实厨房素材。' },
    { id: 'seg-open-b', durationMs: 5000, text: '你为什么还在看菜谱？', roleLabel: '反问', emotion: '轻问', shot: '近景', musicNote: '留白', scene: 'question', brollHint: '另一种开头。' },
    { id: 'seg-end', durationMs: 5000, text: '十分钟之内端上桌就行。', roleLabel: '收尾', emotion: '放松', shot: '中景', musicNote: '收住', scene: 'end', brollHint: '留本人。' },
  ]
  return stampSource(inputs)
}

function stampSource(inputs: SegmentInput[]): Segment[] {
  let cursor = 0
  return inputs.map((input, index) => {
    const segment: Segment = {
      id: input.id,
      sourceOrder: index,
      sourceStartMs: cursor,
      durationMs: input.durationMs,
      text: input.text,
      originalText: input.text,
      roleLabel: input.roleLabel,
      emotion: input.emotion,
      shot: input.shot,
      musicNote: input.musicNote,
      scene: input.scene,
      brollId: null,
      brollHint: input.brollHint,
      note: '',
      keywords: input.keywords ? input.keywords.map((item) => ({ ...item })) : [],
    }
    cursor += input.durationMs
    return segment
  })
}

function dingmaOpenings(): OpeningOption[] {
  return [
    {
      id: 'open-a',
      segmentId: 'seg-open-a',
      title: '越问的人，其实越不买，买的人直接转账',
      reason: '先把「问得越多越不买」说破，后面的核单画面才有落点。',
      preview: '越问的人，其实越不买。买的人直接转账。',
    },
    {
      id: 'open-b',
      segmentId: 'seg-open-b',
      title: '你为什么不敢加价？',
      reason: '适合已经认识你的人，上来就碰定价这件事。',
      preview: '你为什么不敢加价？',
    },
  ]
}

function breakfastOpenings(): OpeningOption[] {
  return [
    {
      id: 'open-a',
      segmentId: 'seg-open-a',
      title: '早餐要热，步骤要少',
      reason: '先给一个做得到的标准。',
      preview: '早餐要热，步骤要少。',
    },
    {
      id: 'open-b',
      segmentId: 'seg-open-b',
      title: '你为什么还在看菜谱？',
      reason: '用反问把人拉进步骤。',
      preview: '你为什么还在看菜谱？',
    },
  ]
}

function understoodFor(projectId: string): Understood {
  if (projectId === 'breakfast') {
    return {
      point: '早餐要热，而且步骤必须少到工作日做得完。',
      question: '为什么还要先看完一份很长的菜谱。',
      quote: '锅热了再放蛋，不要一起倒进去。',
      before: '看之前，观众以为做早餐要先看完一份很长的菜谱。',
      after: '看到「锅热了再放蛋，不要一起倒进去」之后，会觉得步骤少到工作日做得完。',
      limit: '只适合工作日的热早餐，不承诺营养搭配或减肥效果。',
      sourceKind: 'fact',
      gaps: ['本轮没有真实厨房素材，步骤画面先留本人。'],
    }
  }
  return {
    point: '问得越多的人越不买，真要买的人会直接把购买信息发来。',
    question: '加一点价，客人会不会跑。',
    quote: '加个 20，加个 30，她们直接加 100。',
    before: '看之前，观众以为问得越细、加一点价，客人就会跑。',
    after: '看到「加个 20，加个 30，她们直接加 100」之后，会觉得真要买的人会自己把购买信息发来。',
    limit: '这是顶妈自己的出货经验，不能写成所有宝妈都这样。',
    sourceKind: 'experience',
    gaps: ['订单墙只是示意，不能当成真实成交证明。', '封箱只配「你帮我发」。问尺码时没有合适补镜，先留本人。'],
  }
}

export function planFrom(segments: Segment[], openingId: string) {
  return segments
    .filter((segment) => segment.id !== openingId)
    .sort((a, b) => a.sourceOrder - b.sourceOrder)
    .map((segment) => ({ segmentId: segment.id, keep: true }))
}

export function editOrderFrom(openingId: string, segments: Segment[]) {
  const rest = segments
    .filter((segment) => segment.id !== openingId)
    .sort((a, b) => a.sourceOrder - b.sourceOrder)
    .map((segment) => segment.id)
  return [openingId, ...rest]
}

export function templateFor(projectId: string): { segments: Segment[]; openings: OpeningOption[]; understood: Understood } {
  if (projectId === 'breakfast') {
    return { segments: breakfastSegments(), openings: breakfastOpenings(), understood: understoodFor(projectId) }
  }
  return { segments: dingmaSegments(), openings: dingmaOpenings(), understood: understoodFor('dingma') }
}

function clone<T>(value: T): T {
  return JSON.parse(JSON.stringify(value)) as T
}

export function cutFrom(task: Task): CutSnapshot {
  return {
    chapterOrder: [...task.chapterOrder],
    chapterExcluded: [...task.chapterExcluded],
    openingChapter: task.openingChapter,
    reviewDecisions: { ...task.reviewDecisions },
    clipIds: { ...task.clipIds },
    splitAudio: task.splitAudio,
    planFeedback: task.planFeedback,
    playheadMs: task.playheadMs,
    segments: clone(task.segments),
    plan: clone(task.plan),
    editOrder: [...task.editOrder],
    openingId: task.openingId,
    audio: clone(task.audio),
    beauty: task.beauty,
    cover: clone(task.cover),
  }
}

function baseTask(partial: {
  id: string
  projectId: string
  name: string
  status: Task['status']
  mode: Task['mode']
  step: Task['step']
  draft: CreateDraft
  ageMs: number
  origin?: 'seed' | 'user'
}): Task {
  const template = templateFor(partial.projectId)
  const openingId = 'seg-open-a'
  const now = Date.now()
  const segments = template.segments
  const plan = planFrom(segments, openingId)
  return {
    id: partial.id,
    projectId: partial.projectId,
    name: partial.name,
    status: partial.status,
    mode: partial.mode,
    step: partial.step,
    createdAt: now - partial.ageMs - 86_400_000,
    updatedAt: now - partial.ageMs,
    draft: partial.draft,
    openingId,
    segments,
    plan,
    editOrder: [],
    audio: defaultAudio(),
    beauty: partial.draft.beauty,
    cover: freshCover(partial.projectId),
    versions: [],
    lockedCut: null,
    playheadMs: 0,
    phaseStartedAt: null,
    failStage: null,
    failReason: '',
    understood: template.understood,
    openings: template.openings,
    planBackfill: null,
    sampleId: partial.projectId === 'dingma' ? 'dingma-cut' : null,
    chapterOrder: [0, 1, 2, 3, 4],
    chapterExcluded: [],
    openingChapter: 0,
    reviewDecisions: {},
    saveState: 'saved',
    undo: [],
    redo: [],
    origin: partial.origin ?? 'seed',
  }
}

function dingmaDraft(name: string): CreateDraft {
  const project = projectById('dingma')
  return {
    ...emptyDraft('dingma'),
    name,
    audience: project?.audience ?? '',
    tone: project?.tone ?? '',
    platform: project?.platform ?? '',
    goal: project?.goal ?? '',
    taboo: project?.taboo ?? '',
    mains: ['main-dingma'],
    mode: 'director',
  }
}

function breakfastDraft(name: string): CreateDraft {
  const project = projectById('breakfast')
  return {
    ...emptyDraft('breakfast'),
    name,
    audience: project?.audience ?? '',
    tone: project?.tone ?? '',
    platform: project?.platform ?? '',
    goal: project?.goal ?? '',
    taboo: project?.taboo ?? '',
    mains: ['main-breakfast'],
    mode: 'one_click',
  }
}

export function buildSeeds(): Task[] {
  const draft = baseTask({
    id: 'seed-draft',
    projectId: 'dingma',
    name: '周末口播草稿',
    status: 'draft',
    mode: 'director',
    step: 'processing',
    ageMs: 6 * 60_000,
    draft: { ...dingmaDraft('周末口播草稿'), goal: '', mains: ['main-dingma'] },
  })

  const plan = baseTask({
    id: 'seed-plan',
    projectId: 'dingma',
    name: '加价开头待确认',
    status: 'awaiting_plan',
    mode: 'director',
    step: 'plan',
    ageMs: 5 * 60_000,
    draft: dingmaDraft('加价开头待确认'),
  })

  const review = baseTask({
    id: 'seed-review',
    projectId: 'dingma',
    name: '完整样例',
    status: 'awaiting_review',
    mode: 'director',
    step: 'review',
    ageMs: 4 * 60_000,
    draft: dingmaDraft('完整样例'),
  })
  review.editOrder = editOrderFrom(review.openingId, review.segments)
  review.playheadMs = 1020
  const check = review.segments.find((segment) => segment.id === 'seg-check')
  const pack = review.segments.find((segment) => segment.id === 'seg-pack')
  if (check) check.brollId = 'check'
  if (pack) pack.brollId = 'box'
  review.lockedCut = cutFrom(review)

  const revise = baseTask({
    id: 'seed-revise',
    projectId: 'dingma',
    name: '待修订示例',
    status: 'awaiting_review',
    mode: 'director',
    step: 'review',
    ageMs: 3 * 60_000,
    draft: dingmaDraft('待修订示例'),
  })
  revise.editOrder = editOrderFrom(revise.openingId, revise.segments)
  const wrong = revise.segments.find((segment) => segment.id === 'seg-check')
  const packKeep = revise.segments.find((segment) => segment.id === 'seg-pack')
  if (wrong) wrong.brollId = 'box'
  if (packKeep) packKeep.brollId = null
  revise.playheadMs = 4410
  revise.lockedCut = cutFrom(revise)

  const done = baseTask({
    id: 'seed-done',
    projectId: 'breakfast',
    name: '早餐教学已完成',
    status: 'completed',
    mode: 'one_click',
    step: 'handoff',
    ageMs: 8 * 60_000,
    draft: breakfastDraft('早餐教学已完成'),
  })
  done.editOrder = editOrderFrom(done.openingId, done.segments)
  done.cover.selected = 'C'
  done.cover.active = 'C'
  done.lockedCut = cutFrom(done)

  const failed = baseTask({
    id: 'seed-failed',
    projectId: 'dingma',
    name: '初剪失败示例',
    status: 'failed',
    mode: 'director',
    step: 'processing',
    ageMs: 7 * 60_000,
    draft: dingmaDraft('初剪失败示例'),
  })
  failed.editOrder = editOrderFrom(failed.openingId, failed.segments)
  failed.failStage = 'editing'
  failed.failReason = '模拟初剪中断：示例队列超时。这是演示，没有真正渲染。'
  failed.openingId = 'seg-open-a'

  return [draft, plan, review, revise, done, failed]
}

export function applyTemplate(task: Task, projectId: string) {
  const template = templateFor(projectId)
  task.cover = freshCover(projectId)
  task.clipIds = {}
  task.planFeedback = ''
  task.segments = template.segments
  task.openings = template.openings
  task.understood = template.understood
  task.openingId = 'seg-open-a'
  task.plan = planFrom(task.segments, task.openingId)
  task.planBackfill = null
  task.sampleId = projectId === 'dingma' ? 'dingma-cut' : null
  task.chapterOrder = [0, 1, 2, 3, 4]
  task.chapterExcluded = []
  task.openingChapter = 0
  task.reviewDecisions = {}
  task.editOrder = []
  task.lockedCut = null
  task.undo = []
  task.redo = []
  task.playheadMs = 0
}
