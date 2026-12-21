import { chapterByIndex, cutOffset, DINGMA_CUES, DINGMA_ISSUES, DINGMA_SRT, keptChapterIndexes } from './samplePack'
import type { Segment, Task } from './types'

// 用样片字幕的固定来源时间标识每一句。成片时间随开头、删段和调序重新计算。
export function alignSample(task: Task) {
  if (!task.sampleId) return
  const previous = task.segments
  if (!previous.some(item => item.id === 'line-0')) {
    const price = previous.find(item => item.id === 'seg-price')
    task.segments = DINGMA_SRT.map((line, i): Segment => ({
      id: 'line-' + i, sourceOrder: i, sourceStartMs: Math.round(line.start * 1000),
      durationMs: Math.round(line.end * 1000) - Math.round(line.start * 1000),
      originalText: line.text, text: line.text, scene: 'talk', brollId: null,
      roleLabel: '口播', emotion: '', shot: '', musicNote: '', brollHint: '', note: '',
      keywords: DINGMA_CUES.filter(cue => cue.start >= line.start && cue.start < line.end).map(cue => {
        const old = price?.keywords.find(item => item.text === cue.text)
        return {
          id: cue.id, text: cue.text, offsetMs: Math.round((cue.start - line.start) * 1000),
          durationMs: Math.round((cue.end - cue.start) * 1000),
          color: old?.color ?? '#ffffff', position: old?.position ?? 'center',
          enter: old?.enter ?? '上浮', exit: old?.exit ?? '淡出',
          enterSfx: old?.enterSfx ?? '轻点', exitSfx: old?.exitSfx ?? '轻点',
        }
      }),
    }))
    task.undo = []
    task.redo = []
  }
  const ids = keptChapterIndexes(task.chapterOrder, task.chapterExcluded).flatMap(index => {
    const ch = chapterByIndex(index, task.openingChapter)
    return task.segments.filter(seg => seg.sourceStartMs >= Math.round(ch.start * 1000)
      && seg.sourceStartMs < Math.round(ch.end * 1000)).map(seg => seg.id)
  })
  task.openingId = ids[0] ?? ''
  task.plan = ids.slice(1).map(segmentId => ({ segmentId, keep: true }))
  if (task.editOrder.length) task.editOrder = ids
}

export function reviewIssues(task: Task) {
  if (!task.sampleId) return []
  return keptChapterIndexes(task.chapterOrder, task.chapterExcluded).flatMap(index => {
    const chapter = chapterByIndex(index, task.openingChapter)
    const offset = cutOffset(task.chapterOrder, task.chapterExcluded, task.openingChapter, index)
    return DINGMA_ISSUES.filter(item => item.chapterIndex === index).map(item => {
      const start = Math.max(chapter.start, item.start)
      const end = Math.min(chapter.end, item.end)
      return { ...item, start, end, cutStart: offset + (start - chapter.start), cutEnd: offset + (end - chapter.start) }
    })
  })
}
