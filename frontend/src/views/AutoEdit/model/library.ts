import type { AudioState, BeautyLevel, CoverCandidate, CoverState, CreateDraft, DemoProject, SampleMedia } from './types'

export const DEMO_BADGE = '交互演示 · 不上传、不扣费'

export const ANALYZE_MS = 3000
export const EDIT_MS = 5000

export const PROJECTS: DemoProject[] = [
  {
    id: 'dingma',
    name: '顶妈',
    audience: '想自己出货的宝妈',
    tone: '直给、少客套、用反问把顾虑说破',
    platform: '视频号',
    goal: '让人少问一句，直接把购买信息发来',
    taboo: '无额外禁忌',
  },
  {
    id: 'breakfast',
    name: '早餐教学',
    audience: '工作日想自己做早餐的人',
    tone: '短句、步骤清楚、不吓别人',
    platform: '抖音',
    goal: '让人跟着做完一份早餐',
    taboo: '不承诺减肥效果',
  },
]

export const SAMPLE_MEDIA: SampleMedia[] = [
  { id: 'main-dingma', group: 'main', name: '顶妈口播示例.mp4', durationLabel: '0:59.50', ratio: '9:16', scene: 'talk', projects: ['dingma'] },
  { id: 'main-breakfast', group: 'main', name: '早餐教学口播示例.mp4', durationLabel: '0:28.00', ratio: '9:16', scene: 'talk', projects: ['breakfast'] },
  { id: 'broll-check', group: 'broll', name: '核单手势示例.mp4', durationLabel: '0:02.80', ratio: '9:16', scene: 'check', projects: [] },
  { id: 'broll-pick', group: 'broll', name: '挑款示例.mp4', durationLabel: '0:03.20', ratio: '9:16', scene: 'pick', projects: [] },
  { id: 'broll-box', group: 'broll', name: '封箱示例.mp4', durationLabel: '0:02.40', ratio: '9:16', scene: 'box', projects: [] },
  { id: 'script-points', group: 'script', name: '口播要点示例.txt', durationLabel: '文本', ratio: '—', scene: 'note', projects: [] },
  { id: 'cover-ref', group: 'cover', name: '参考封面示例.jpg', durationLabel: '静帧', ratio: '3:4', scene: 'poster', projects: [] },
]

export const BROLL_OPTIONS = [
  { id: 'check', name: '核单', hint: '核对尺码、转账和地址的手部动作' },
  { id: 'pick', name: '挑款', hint: '两件衣服并排，给观众看差别' },
  { id: 'box', name: '封箱', hint: '把箱子封上，适合「你帮我发」' },
] as const

export const SFX_OPTIONS = ['轻点', '弹出', '硬币', '无']
export const MOTION_IN = ['上浮', '放大', '淡入']
export const MOTION_OUT = ['淡出', '下沉', '缩小']
export const FX_COLORS = [
  { id: 'white', label: '白', value: '#ffffff' },
  { id: 'warm', label: '暖黄', value: '#f6c453' },
  { id: 'blue', label: '浅蓝', value: '#b9d4ff' },
  { id: 'accent', label: '品牌橙', value: '#ff6b3d' },
]
export const FX_POSITIONS = [
  { id: 'top', label: '上方' },
  { id: 'center', label: '中间' },
  { id: 'bottom', label: '下方' },
] as const

export const MUSIC_OPTIONS = ['轻鼓点示例', '安静铺底', '无配乐']
export const BEAUTY_OPTIONS: { id: BeautyLevel; label: string }[] = [
  { id: 'off', label: '关闭' },
  { id: 'natural', label: '自然' },
  { id: 'medium', label: '适中' },
]

export const TABOO_OPTIONS = ['无额外禁忌', '不出现竞品名', '不承诺收益', '不使用惊吓镜头']

export function projectById(id: string): DemoProject | undefined {
  return PROJECTS.find((item) => item.id === id)
}

/** 本机选择的素材登记。预览地址只留在内存，刷新后仍能看到文件名。 */
const localMedia: SampleMedia[] = []
const previewUrls = new Map<string, string>()

export function mediaById(id: string): SampleMedia | undefined {
  return SAMPLE_MEDIA.find((item) => item.id === id) ?? localMedia.find((item) => item.id === id)
}

export function previewUrlOf(id: string): string | undefined {
  return previewUrls.get(id)
}

export function localMediaSnapshot(): SampleMedia[] {
  return localMedia.map((item) => ({ ...item }))
}

export function replaceLocalMedia(items: SampleMedia[]): void {
  for (const url of previewUrls.values()) URL.revokeObjectURL(url)
  previewUrls.clear()
  localMedia.splice(0, localMedia.length, ...items.map((item) => ({ ...item, source: 'local' as const })))
}

export function rememberLocalMedia(item: SampleMedia, previewUrl?: string): void {
  const next: SampleMedia = { ...item, source: 'local' }
  const index = localMedia.findIndex((entry) => entry.id === next.id)
  if (index >= 0) localMedia[index] = next
  else localMedia.push(next)
  if (previewUrl) {
    const previous = previewUrls.get(next.id)
    if (previous && previous !== previewUrl) URL.revokeObjectURL(previous)
    previewUrls.set(next.id, previewUrl)
  }
}

export function clearLocalMedia(): void {
  replaceLocalMedia([])
}

export function brollName(id: string | null): string {
  if (!id) return '本人'
  return BROLL_OPTIONS.find((item) => item.id === id)?.name ?? '本人'
}

export function emptyDraft(projectId = ''): CreateDraft {
  const project = projectById(projectId)
  return {
    projectId,
    name: '',
    audience: project?.audience ?? '',
    tone: project?.tone ?? '',
    platform: project?.platform ?? '',
    goal: project?.goal ?? '',
    taboo: project?.taboo ?? '',
    videoType: '自动判断',
    ratio: '自动判断',
    durationChoice: '自动判断',
    style: '自动判断',
    beauty: 'natural',
    notes: '',
    mode: 'director',
    mains: [],
    brolls: [],
    scripts: [],
    covers: [],
  }
}

export function defaultAudio(): AudioState {
  return {
    voice: { volume: 100, muted: false, name: '口播原声' },
    music: { volume: 35, muted: false, name: '轻鼓点示例' },
    sfx: { volume: 70, muted: false, name: '花字点音' },
  }
}

function line(text: string, color: string, size: number, x: number, y: number) {
  return { text, color, size, x, y }
}

export function defaultCandidates(): CoverCandidate[] {
  return [
    {
      id: 'A',
      name: '询单',
      bg: 'phone',
      layered: true,
      blur: 0,
      line1: line('问得越多', '#ffffff', 32, 50, 18),
      line2: line('越不下单？', '#f6c453', 32, 50, 30),
    },
    {
      id: 'B',
      name: '定价',
      bg: 'price',
      layered: true,
      blur: 0,
      line1: line('有人加20元', '#ffffff', 28, 50, 22),
      line2: line('有人直接加100元', '#b9d4ff', 26, 50, 78),
    },
    {
      id: 'C',
      name: '原题',
      bg: 'face',
      layered: false,
      blur: 0,
      line1: line('能赚钱的人', '#ffffff', 28, 50, 68),
      line2: line('到哪都能赚钱', '#ffffff', 24, 50, 80),
    },
  ]
}

export function freshCover(): CoverState {
  return {
    active: 'A',
    ratio: '9:16',
    selected: null,
    candidates: defaultCandidates(),
  }
}

export function cloneCoverCandidate(id: CoverCandidate['id']): CoverCandidate {
  const found = defaultCandidates().find((item) => item.id === id)
  if (!found) return defaultCandidates()[0]
  return JSON.parse(JSON.stringify(found)) as CoverCandidate
}
