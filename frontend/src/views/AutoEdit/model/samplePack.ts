/**
 * 顶妈演示样片的时间表和媒体地址。
 * 只在任务明确使用该样片时读取，不写进通用组件，也不和回填文案互相套时间码。
 */

export const SAMPLE_MEDIA_ROOT = '/auto-edit-demo'

export interface SampleChapter {
  id: string
  index: number
  start: number
  end: number
  title: string
  note: string
  sourceLabel: string
  thumb: string
}

export interface SampleIssue {
  id: string
  start: number
  end: number
  title: string
  detail: string
  chapterIndex: number
}

export interface SampleCue {
  id: string
  text: string
  start: number
  end: number
  inAt: number
  outAt: number
}

export interface SampleLine {
  start: number
  end: number
  text: string
}

export const DINGMA_CHAPTERS: SampleChapter[] = [
  { id: 'ch-0', index: 0, start: 0, end: 7.182, title: '问得多，就会买吗？', note: '第一句说反差，紧接她收到订单的细节。', sourceLabel: '07:14.8', thumb: `${SAMPLE_MEDIA_ROOT}/thumbs-0.jpg` },
  { id: 'ch-1', index: 1, start: 7.182, end: 19.5, title: '顾客说什么，就卖什么？', note: '留住模仿顾客的语气，再听她如何选款。', sourceLabel: '05:36.7', thumb: `${SAMPLE_MEDIA_ROOT}/thumbs-1.jpg` },
  { id: 'ch-2', index: 2, start: 19.5, end: 34.091, title: '为什么不敢加价？', note: '让三个数字依次落下，接上路费和挑款的成本。', sourceLabel: '00:46.1', thumb: `${SAMPLE_MEDIA_ROOT}/thumbs-2.jpg` },
  { id: 'ch-3', index: 3, start: 34.091, end: 54.955, title: '遇到售后，先把事解决', note: '保留她从抱怨到笑着请人帮忙的转折。', sourceLabel: '03:19.0', thumb: `${SAMPLE_MEDIA_ROOT}/thumbs-3.jpg` },
  { id: 'ch-4', index: 4, start: 54.955, end: 59.5, title: '最后一句，回到人', note: '用她举手机的动作收住，再落回标题。', sourceLabel: '05:05.4', thumb: `${SAMPLE_MEDIA_ROOT}/thumbs-4.jpg` },
]

export const DINGMA_ISSUES: SampleIssue[] = [
  { id: 'check', start: 4.409, end: 7.182, title: '核对订单', detail: '口播说的是「尺码、转账、地址」。这里适合用手指滑屏核单的近景。先遮住姓名和地址，没合适的镜头就留本人。', chapterIndex: 0 },
  { id: 'price', start: 20.83, end: 23.5, title: '三次加价', detail: '听三个数字分别出现和退场。先单听音效，再回到混音，判断有没有盖住人声。', chapterIndex: 2 },
  { id: 'pack', start: 43.591, end: 46.045, title: '请对方发货', detail: '「你帮我发」才对应封箱。让胶带压下的动作落在「发」，说谢谢时切回她的表情。', chapterIndex: 3 },
]

export const DINGMA_PRICE_CUES: SampleCue[] = [
  { id: 'twenty', text: '+20', start: 21.0, end: 23.045, inAt: 21.0, outAt: 22.909 },
  { id: 'thirty', text: '+30', start: 21.682, end: 23.182, inAt: 21.682, outAt: 23.045 },
  { id: 'hundred', text: '+100', start: 22.364, end: 23.318, inAt: 22.364, outAt: 23.182 },
]

export const DINGMA_COVERS = [
  { id: 'A' as const, line1: '问得越多', line2: '越不下单？', name: '订单反差', quote: '越问的人，其实越不买', chapterIndex: 0 },
  { id: 'B' as const, line1: '有人加20元', line2: '有人加100元', name: '加价对比', quote: '加个20，加个30，她们直接加100', chapterIndex: 2 },
  { id: 'C' as const, line1: '能赚钱的人', line2: '到哪都能赚钱', name: '原题版', quote: '能赚钱的人，到哪都能赚钱', chapterIndex: 4 },
]

export const DINGMA_SRT: SampleLine[] = [
  { start: 0.0, end: 1.5, text: '越问的人，其实越不买' },
  { start: 1.5, end: 3.074, text: '买的人直接转账' },
  { start: 3.074, end: 4.464, text: '你看我的订单都是' },
  { start: 4.464, end: 6.214, text: '尺码、转账、地址' },
  { start: 6.214, end: 7.182, text: '嗖一下发给我' },
  { start: 7.182, end: 8.172, text: '你看今天有人问你' },
  { start: 8.172, end: 9.242, text: '你帮我看看这个吧' },
  { start: 9.242, end: 10.455, text: '她不敢拒绝别人' },
  { start: 10.455, end: 11.325, text: '然后又去给别人' },
  { start: 11.325, end: 12.635, text: '这个款看那个款' },
  { start: 12.635, end: 13.864, text: '就导致她不赚钱' },
  { start: 13.864, end: 15.724, text: '不要谁说什么你就卖什么' },
  { start: 15.724, end: 17.591, text: '而是我要卖什么，你买什么' },
  { start: 17.591, end: 19.5, text: '我先把我最好的东西发出来' },
  { start: 19.5, end: 20.97, text: '比方说你看她们有的人' },
  { start: 20.97, end: 22.28, text: '加个20，加个30' },
  { start: 22.28, end: 23.318, text: '她们直接加100' },
  { start: 23.318, end: 24.778, text: '你为什么不敢加价？' },
  { start: 24.778, end: 26.364, text: '那是因为你对自己不认可' },
  { start: 26.364, end: 27.844, text: '你来回路费不是钱吗？' },
  { start: 27.844, end: 29.274, text: '你精挑细选不是钱吗？' },
  { start: 29.274, end: 30.964, text: '你花那么多资源、精力' },
  { start: 30.964, end: 32.184, text: '跑到这儿来给她挑' },
  { start: 32.184, end: 32.944, text: '那不是钱吗？' },
  { start: 32.944, end: 34.091, text: '你就加20块钱' },
  { start: 34.091, end: 36.187, text: '你知道，我们会有很多的售后' },
  { start: 36.187, end: 37.437, text: '烦死了，你知道吗？' },
  { start: 37.437, end: 38.677, text: '我不烦吗？' },
  { start: 38.677, end: 39.707, text: '谁不烦？' },
  { start: 39.707, end: 40.727, text: '但是我不说' },
  { start: 40.727, end: 41.773, text: '我要平事' },
  { start: 41.773, end: 43.563, text: '而我就是，没事宝宝' },
  { start: 43.563, end: 44.613, text: '你帮我发，亲爱的' },
  { start: 44.613, end: 46.033, text: '麻烦你了，你真辛苦' },
  { start: 46.033, end: 47.013, text: '谢谢你了，爱你哟' },
  { start: 47.013, end: 47.909, text: '给你买咖啡' },
  { start: 47.909, end: 49.455, text: '因为我还要继续在他家赚钱' },
  { start: 49.455, end: 50.895, text: '我就不能跟他怼情绪' },
  { start: 50.895, end: 52.025, text: '我背地里我可以骂' },
  { start: 52.025, end: 52.785, text: '但是我当着他' },
  { start: 52.785, end: 54.955, text: '我不能把情绪摊在事前面' },
  { start: 54.955, end: 56.725, text: '遇到问题不要抱怨' },
  { start: 56.725, end: 57.727, text: '先去平事' },
  { start: 57.727, end: 58.637, text: '能赚钱的人' },
  { start: 58.637, end: 59.5, text: '到哪都能赚钱' },
]

export const DINGMA_CUES: SampleCue[] = [
  { id: 'ask', text: '越问的人', start: 0, end: 1.318, inAt: 0, outAt: 1.182 },
  { id: 'notbuy', text: '越不买', start: 0.682, end: 1.5, inAt: 0.682, outAt: 1.364 },
  { id: 'payoff', text: '转账', start: 2.136, end: 3.045, inAt: 2.136, outAt: 2.909 },
  { id: 'size', text: '尺码', start: 4.455, end: 6.091, inAt: 4.455, outAt: 5.955 },
  { id: 'pay', text: '转账', start: 5.045, end: 6.227, inAt: 5.045, outAt: 6.091 },
  { id: 'addr', text: '地址', start: 5.591, end: 6.364, inAt: 5.591, outAt: 6.227 },
  ...DINGMA_PRICE_CUES,
  { id: 'pack-line', text: '你帮我发', start: 43.563, end: 44.613, inAt: 43.563, outAt: 44.4 },
]

export function sampleVideoSrc(clean: boolean): string {
  return `${SAMPLE_MEDIA_ROOT}/${clean ? 'vids-1.mp4' : 'vids-0.mp4'}`
}

export function sampleFxSrc(): string {
  return `${SAMPLE_MEDIA_ROOT}/fx.m4a`
}

export function sampleCoverSrc(ratio: '3:4' | '9:16', index: number): string {
  return `${SAMPLE_MEDIA_ROOT}/covers-${ratio === '9:16' ? 1 : 0}-${index}.jpg`
}

export function sampleStripSrc(second: number): string {
  const index = Math.min(59, Math.max(0, Math.floor(second)))
  return `${SAMPLE_MEDIA_ROOT}/strip-${index}.jpg`
}

export function chapterByIndex(index: number, openingChapter: number): SampleChapter {
  const base = DINGMA_CHAPTERS[index] ?? DINGMA_CHAPTERS[0]!
  if (index !== 2) return base
  if (openingChapter === 2) {
    return { ...base, start: 20.97, sourceLabel: '00:47.6' }
  }
  return base
}

export function keptChapterIndexes(order: number[], excluded: number[]): number[] {
  return order.filter((index) => !excluded.includes(index))
}

export function chapterDuration(index: number, openingChapter: number): number {
  const chapter = chapterByIndex(index, openingChapter)
  return chapter.end - chapter.start
}

export function cutDuration(order: number[], excluded: number[], openingChapter: number): number {
  return keptChapterIndexes(order, excluded).reduce((sum, index) => sum + chapterDuration(index, openingChapter), 0)
}

export function cutOffset(order: number[], excluded: number[], openingChapter: number, chapterIndex: number): number {
  const kept = keptChapterIndexes(order, excluded)
  const at = kept.indexOf(chapterIndex)
  if (at < 0) return 0
  return kept.slice(0, at).reduce((sum, index) => sum + chapterDuration(index, openingChapter), 0)
}

export function chapterAtCutTime(order: number[], excluded: number[], openingChapter: number, cutTime: number): number {
  const kept = keptChapterIndexes(order, excluded)
  let cursor = 0
  for (const index of kept) {
    const duration = chapterDuration(index, openingChapter)
    if (cutTime < cursor + duration - 0.00001) return index
    cursor += duration
  }
  return kept[kept.length - 1] ?? 0
}

export function sourceTimeOf(order: number[], excluded: number[], openingChapter: number, cutTime: number): number {
  const index = chapterAtCutTime(order, excluded, openingChapter, cutTime)
  const chapter = chapterByIndex(index, openingChapter)
  return chapter.start + cutTime - cutOffset(order, excluded, openingChapter, index)
}

export function cutTimeOf(order: number[], excluded: number[], openingChapter: number, sourceTime: number): number {
  const chapter = DINGMA_CHAPTERS.find((item) => sourceTime >= item.start && sourceTime < item.end) ?? DINGMA_CHAPTERS[DINGMA_CHAPTERS.length - 1]!
  const current = chapterByIndex(chapter.index, openingChapter)
  if (sourceTime < current.start) return cutOffset(order, excluded, openingChapter, current.index)
  return cutOffset(order, excluded, openingChapter, current.index) + (sourceTime - current.start)
}

export function formatSampleClock(seconds: number, digits = 2): string {
  const safe = Math.max(0, seconds)
  return `00:${safe.toFixed(digits).padStart(digits ? 3 + digits : 2, '0')}`
}

export function formatSampleShort(seconds: number): string {
  const safe = Math.max(0, Math.floor(seconds))
  return `00:${String(safe).padStart(2, '0')}`
}

export function usesDingmaSample(projectId: string, mains: string[]): boolean {
  return projectId === 'dingma' && mains.includes('main-dingma')
}
