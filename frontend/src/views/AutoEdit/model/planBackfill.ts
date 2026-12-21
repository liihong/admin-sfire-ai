import type { PlanBackfill, PlanDrop, PlanLine, SourceKind, Task } from './types'

/** 顶妈样片的已定方案，供方案页直接显示。 */
export const DINGMA_PLAN_TEXT = `标题：越问的人，其实越不买
选题：从接单、选款和定价，讲到怎么处理售后
文案：越问的人，其实越不买。买的人直接转账。你看我的订单都是，尺码、转账、地址。

看懂了什么：
看之前：顾客问得越细，购买意愿就越强吗？
看到之后：讲述者用自己的接单经历说明，有的买家会直接转账。
原话：越问的人，其实越不买
限定：只讲她自己的经验，不代表所有顾客。
来源：讲述者的经验

开头：
选用：越问的人，其实越不买
理由：保留完整反差，紧接核单细节。
未用：加个20，加个30

留下的原话：
1. 越问的人，其实越不买 | 提出反差
2. 买的人直接转账 | 补全判断
3. 你看我的订单都是 | 引入具体经历
4. 尺码、转账、地址 | 交代核单动作

去掉的原话：
无

还缺什么：
- 核单实拍要遮住姓名和地址。
- 封箱只配「你帮我发」。

取舍：先讲订单，再谈选款与加价，最后落到处理售后的态度。`

function sourceKindOf(label: string): SourceKind {
  if (label.includes('事实')) return 'fact'
  if (label.includes('经验')) return 'experience'
  return 'summary'
}

function section(raw: string, title: string, nextTitles: string[]): string {
  const start = raw.indexOf(title)
  if (start < 0) return ''
  const from = start + title.length
  let end = raw.length
  for (const next of nextTitles) {
    const index = raw.indexOf(next, from)
    if (index >= 0 && index < end) end = index
  }
  return raw.slice(from, end).trim()
}

function field(block: string, label: string): string {
  const line = block.split('\n').map((item) => item.trim()).find((item) => item.startsWith(label))
  return line ? line.slice(label.length).trim() : ''
}

/** 文案可能跨行，读到下一块标题为止。 */
function copyOf(raw: string): string {
  const start = raw.indexOf('文案：')
  if (start < 0) return ''
  const from = start + '文案：'.length
  const end = raw.indexOf('看懂了什么：', from)
  return raw.slice(from, end < 0 ? raw.length : end).trim()
}

function parseKept(block: string): PlanLine[] {
  return block.split('\n').map((line) => line.trim()).filter(Boolean).map((line) => {
    const cleaned = line.replace(/^\d+\.\s*/, '')
    const [text, purpose] = cleaned.split('|').map((item) => item.trim())
    return { text: text ?? '', purpose: purpose || '接住这一句' }
  }).filter((item) => item.text)
}

function parseDropped(block: string): PlanDrop[] {
  if (!block || block === '无') return []
  return block.split('\n').map((line) => line.trim()).filter((line) => line.startsWith('-')).map((line) => {
    const cleaned = line.replace(/^-\s*/, '')
    const [text, reason] = cleaned.split('|').map((item) => item.trim())
    return { text: text ?? '', reason: reason || '这句不进入成片。' }
  }).filter((item) => item.text)
}

function parseGaps(block: string): string[] {
  if (!block || block.includes('可以按这个方案剪')) return []
  return block.split('\n').map((line) => line.replace(/^-\s*/, '').trim()).filter(Boolean)
}

/** 把回填文本解析成方案。缺标题、开头或留下的原话时直接失败。 */
export function parsePlanBackfill(raw: string): PlanBackfill {
  const text = raw.trim()
  if (!text) throw new Error('请先粘贴剪辑结果')
  const understood = section(text, '看懂了什么：', ['开头：'])
  const opening = section(text, '开头：', ['留下的原话：'])
  const kept = parseKept(section(text, '留下的原话：', ['去掉的原话：']))
  const dropped = parseDropped(section(text, '去掉的原话：', ['还缺什么：']))
  const gaps = parseGaps(section(text, '还缺什么：', ['取舍：']))
  const payload: PlanBackfill = {
    title: field(text, '标题：'),
    topic: field(text, '选题：'),
    copy: copyOf(text),
    before: field(understood, '看之前：'),
    after: field(understood, '看到之后：'),
    quote: field(understood, '原话：'),
    limit: field(understood, '限定：'),
    sourceKind: sourceKindOf(field(understood, '来源：')),
    openingText: field(opening, '选用：'),
    openingReason: field(opening, '理由：'),
    unusedOpening: field(opening, '未用：'),
    kept,
    dropped,
    gaps,
    tradeoff: section(text, '取舍：', []),
  }
  if (!payload.title || !payload.topic || !payload.copy) throw new Error('回填内容需要包含标题、选题和文案')
  if (!payload.openingText || payload.kept.length === 0) throw new Error('回填内容需要包含选用的开头和留下的原话')
  return payload
}

export function samplePlanBackfill(): PlanBackfill {
  return parsePlanBackfill(DINGMA_PLAN_TEXT)
}

/** 按回填结果重排任务里的原话。对不上的句子会报错，避免悄悄丢句。 */
export function matchPlanToTask(task: Task, payload: PlanBackfill): { openingId: string; plan: { segmentId: string; keep: boolean }[] } {
  const byText = new Map(task.segments.map((segment) => [segment.text.trim(), segment]))
  const opening = byText.get(payload.openingText.trim())
  if (!opening) throw new Error(`开头原话在任务里找不到：${payload.openingText}`)
  const keptIds: string[] = []
  for (const line of payload.kept) {
    const segment = byText.get(line.text.trim())
    if (!segment) throw new Error(`留下的原话在任务里找不到：${line.text}`)
    if (segment.id !== opening.id && !keptIds.includes(segment.id)) keptIds.push(segment.id)
  }
  const droppedIds = new Set<string>()
  for (const line of payload.dropped) {
    const segment = byText.get(line.text.trim())
    if (!segment) throw new Error(`去掉的原话在任务里找不到：${line.text}`)
    droppedIds.add(segment.id)
  }
  const plan = [
    ...keptIds.map((segmentId) => ({ segmentId, keep: true })),
    ...task.segments
      .filter((segment) => segment.id !== opening.id && !keptIds.includes(segment.id))
      .map((segment) => ({ segmentId: segment.id, keep: false })),
  ]
  for (const item of plan) {
    if (droppedIds.has(item.segmentId)) item.keep = false
  }
  return { openingId: opening.id, plan }
}
