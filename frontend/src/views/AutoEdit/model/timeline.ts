import type { Segment, SfxMark, Task, TimelineClip, TimelineKeyword } from './types'

export function formatClock(ms: number): string {
  const clamped = Math.max(0, Math.round(ms))
  const minutes = Math.floor(clamped / 60000)
  const remain = clamped % 60000
  const seconds = Math.floor(remain / 1000)
  const centi = Math.floor((remain % 1000) / 10)
  return `${minutes}:${String(seconds).padStart(2, '0')}.${String(centi).padStart(2, '0')}`
}

export function formatClockText(ms: number | null): string {
  if (ms == null) return '待定'
  return formatClock(ms)
}

/** 成片顺序：已确认的剪辑顺序优先，否则用当前方案预览。 */
export function sequenceIds(task: Pick<Task, 'openingId' | 'plan' | 'editOrder'>): string[] {
  if (task.editOrder.length > 0) return [...task.editOrder]
  const body = task.plan.filter((item) => item.keep).map((item) => item.segmentId)
  const ids = [task.openingId, ...body.filter((id) => id !== task.openingId)]
  return ids.filter((id, index) => id && ids.indexOf(id) === index)
}

export function buildTimeline(task: Pick<Task, 'segments' | 'openingId' | 'plan' | 'editOrder'>): TimelineClip[] {
  const byId = new Map(task.segments.map((segment) => [segment.id, segment]))
  const clips: TimelineClip[] = []
  let cursor = 0
  for (const id of sequenceIds(task)) {
    const segment = byId.get(id)
    if (!segment) continue
    const startMs = cursor
    const endMs = cursor + segment.durationMs
    const keywords: TimelineKeyword[] = segment.keywords.map((keyword) => ({
      ...keyword,
      segmentId: segment.id,
      startMs: startMs + keyword.offsetMs,
      endMs: startMs + keyword.offsetMs + keyword.durationMs,
    }))
    clips.push({ segment, startMs, endMs, keywords })
    cursor = endMs
  }
  return clips
}

export function timelineDuration(clips: TimelineClip[]): number {
  if (clips.length === 0) return 0
  return clips[clips.length - 1]!.endMs
}

export function clipAt(clips: TimelineClip[], timeMs: number): TimelineClip | null {
  if (clips.length === 0) return null
  const found = clips.find((clip) => timeMs >= clip.startMs && timeMs < clip.endMs)
  if (found) return found
  return clips[clips.length - 1] ?? null
}

export function sfxMarks(clips: TimelineClip[]): SfxMark[] {
  const marks: SfxMark[] = []
  for (const clip of clips) {
    for (const keyword of clip.keywords) {
      marks.push({
        id: `${keyword.id}-in`,
        keywordId: keyword.id,
        segmentId: clip.segment.id,
        timeMs: keyword.startMs,
        kind: 'enter',
        name: keyword.enterSfx,
        missing: !keyword.enterSfx || keyword.enterSfx === '无',
      })
      marks.push({
        id: `${keyword.id}-out`,
        keywordId: keyword.id,
        segmentId: clip.segment.id,
        timeMs: keyword.endMs,
        kind: 'exit',
        name: keyword.exitSfx,
        missing: !keyword.exitSfx || keyword.exitSfx === '无',
      })
    }
  }
  return marks
}

export function segmentById(segments: Segment[], id: string | null): Segment | null {
  if (!id) return null
  return segments.find((segment) => segment.id === id) ?? null
}
