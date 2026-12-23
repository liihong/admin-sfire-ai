<script setup lang="ts">
import { ref, computed, onMounted, type Component } from 'vue'
import { usePageHudHold } from '@/composables/usePageHud'
import { useRouter } from 'vue-router'
import { useCountUp } from '@/composables/useCountUp'
import { ElMessage, ElMessageBox } from 'element-plus'
import { listProjects, deleteProject, getProject } from '@/api/projects'
import { getCoinBalance, getCoinStatistics } from '@/api/coin'
import { getQuickEntryCategories, getQuickEntryCommands } from '@/api/quickEntries'
import type { QuickEntryCategory, QuickEntryCommand } from '@/api/quickEntries'
import { Transition } from 'vue'
import {
  Lightning,
  MoreFilled,
  Document,
  CaretRight,
  Cpu,
  Clock,
  DataLine,
  Edit,
  Delete,
  ChatRound,
  Promotion,
  TrendCharts,
  Close,
  List,
} from '@element-plus/icons-vue'
import {
  ArrowRight,
  Baby,
  BookOpen,
  Briefcase,
  Cpu as LucideCpu,
  Plus,
  Sparkles,
  Utensils,
} from 'lucide-vue-next'

const REPORT_STORAGE_KEY = 'ip_report_result'
const EDIT_PREFILL_KEY = 'ip_edit_prefill'
/** 与 InitConfig / ResultReport 一致：多步表单草稿 */
const FORM_STORAGE_KEY = 'ip_form_draft'
const PROJECTS_STORAGE_KEY = 'ip_console_projects'
const PROJECTS_PREFETCH_KEY = 'ip_projects_prefetch'

const router = useRouter()

const defaultIpCards = [
  {
    id: 1,
    name: '火源少女·艾拉',
    category: '虚拟偶像 / 赛博朋克',
    slogan: '科技驱动想象，燃动未来灵魂',
    days: 42,
    assets: { scripts: 24, scenes: 12, models: 'Claude' },
    status: '内容自动生成中',
    progress: 85,
    color: 'from-orange-rose',
    traits: ['未来感', '高燃', '数字孪生'],
    energy: 92,
  },
  {
    id: 2,
    name: '古风茶圣·陆羽',
    category: '文化资产 / 传统焕新',
    slogan: '一盏清茶，跨越千年的智慧对话',
    days: 12,
    assets: { scripts: 8, scenes: 3, models: '豆包' },
    status: '剧本精磨期',
    progress: 35,
    color: 'from-emerald-teal',
    traits: ['禅意', '深度内容', '中式美学'],
    energy: 65,
  },
  {
    id: 3,
    name: '职场侦探老王',
    category: '职场攻略',
    slogan: '看穿职场潜规则，做清醒打工人',
    days: 5,
    assets: { scripts: 15, scenes: 0, models: 'DeepSeek' },
    status: '声音克隆中',
    progress: 15,
    color: 'from-slate',
    traits: ['干货', '人间清醒', '矩阵号'],
    energy: 40,
  },
  {
    id: 4,
    name: '萌宠团团',
    category: '生活方式 / 情感IP',
    slogan: '治愈每一个孤独的城市瞬间',
    days: 28,
    assets: { scripts: 45, scenes: 22, models: 'Claude' },
    status: '全平台分发中',
    progress: 60,
    color: 'from-sky-blue',
    traits: ['治愈', '萌宠', '高互动'],
    energy: 78,
  },
]

const CARD_COLORS = [
  'from-orange-rose',
  'from-emerald-teal',
  'from-slate',
  'from-sky-blue',
  'from-violet',
  'from-amber',
] as const

/** 与 CARD_COLORS 顺序一一对应，供 IP 矩阵卡片 1:1 参考样式 */
const CARD_THEME_HEX = ['#f97316', '#10b981', '#475569', '#3b82f6', '#8b5cf6', '#f59e0b'] as const

const IP_MATRIX_TAG_PALETTE = [
  { bg: '#eff6ff', text: '#3b82f6' },
  { bg: '#f5f3ff', text: '#8b5cf6' },
  { bg: '#ecfdf5', text: '#10b981' },
  { bg: '#fff7ed', text: '#f97316' },
] as const

function pickRandomColor() {
  return CARD_COLORS[Math.floor(Math.random() * CARD_COLORS.length)]
}

const VALID_MODELS = ['Claude', '豆包', 'DeepSeek'] as const
type IpCard = (typeof defaultIpCards)[0] & {
  isFromReport?: boolean
  avatarLetter?: string
  avatarColor?: string
  tone?: string
  targetAudience?: string
  /** 语气风格（来自 persona_settings.style_tones），用于头部标签展示 */
  styleTones?: string[]
  /** 编辑 Init 页回填：来自服务端的完整字段（列表接口可能不全） */
  introduction?: string
  catchphraseText?: string
  industryUnderstanding?: string
  industryDifferentView?: string
  targetAudiencePain?: string
  ipAge?: string
  ipConstellation?: string
  ipLocation?: string
  ipPersonality?: string
  ipIdentity?: string
  ipCurrentDoing?: string
  /** owner | editor | operator */
  myRole?: string
}
const ipCards = ref<IpCard[]>([])
const loading = ref(true)
const coinBalance = ref<number | null>(null)
/** /coin/statistics 的 withDay：陪伴天数 */
const companionWithDay = ref<number | null>(null)

const displayProjectCount = useCountUp(computed(() => ipCards.value.length), { duration: 800 })
const displayCompanionDays = useCountUp(companionWithDay, { duration: 900 })
const displayCoinBalance = useCountUp(coinBalance, { duration: 900 })

const stats = computed(() => [
  {
    label: 'SourceFire 已陪伴您',
    value: displayCompanionDays.value != null ? `${displayCompanionDays.value}天` : '—',
    icon: Clock,
    color: 'stat-orange',
  },
  { label: '孵化项目数', value: displayProjectCount.value != null ? String(displayProjectCount.value) : '0', icon: Document, color: 'stat-blue' },
  { label: '剩余算力(SF COIN)', value: displayCoinBalance.value != null ? `${displayCoinBalance.value.toLocaleString()} tokens` : '0 tokens', icon: Cpu, color: 'stat-purple' },
  { label: '资产中心', value: '查看使用情况', icon: DataLine, color: 'stat-emerald', path: '/asset-center' },
])

function normalizeModel(value: string): string {
  return VALID_MODELS.includes(value as (typeof VALID_MODELS)[number]) ? value : VALID_MODELS[0]
}

function styleToneDisplayText(ip: IpCard): string {
  if (ip.styleTones?.length) return ip.styleTones.join('、')
  return (ip.tone || '').trim()
}

function themeHexForIp(ip: IpCard, cardIndex: number): string {
  const idx = CARD_COLORS.indexOf(ip.color as (typeof CARD_COLORS)[number])
  const i = idx >= 0 ? idx : cardIndex % CARD_THEME_HEX.length
  return CARD_THEME_HEX[i % CARD_THEME_HEX.length]!
}

function getIpCardCssVars(ip: IpCard, cardIndex: number) {
  const c = themeHexForIp(ip, cardIndex)
  return {
    '--ip-card-color': c,
    '--ip-card-light': `${c}15`,
  } as Record<string, string>
}

function ipMatrixTagPillStyle(tagIdx: number, cardIdx: number) {
  const set = IP_MATRIX_TAG_PALETTE[(tagIdx + cardIdx) % IP_MATRIX_TAG_PALETTE.length]!
  return { '--ip-tag-bg': set.bg, '--ip-tag-text': set.text }
}

/** 描述区：去 ** 标记与多余空白，便于 4 行展示 */
function stripDescriptionMarkdown(raw: string): string {
  return raw
    .replace(/\*\*([^*]+)\*\*/g, '$1')
    .replace(/\*([^*]+)\*/g, '$1')
    .replace(/\s+/g, ' ')
    .trim()
}

function cardDescriptionPlain(ip: IpCard): string {
  const slogan = (ip.slogan || '')
    .trim()
    .replace(/^["「『]+|["」』]+$/g, '')
    .trim()
  const raw = firstNonEmptyStr(ip.introduction, slogan) || '基于 AI 分析的专属 IP'
  return stripDescriptionMarkdown(raw)
}

function shortCategoryLabel(category: string): string {
  if (!category) return '通用'
  const seg = category.split(/[/／、，,|]/)[0]?.trim() || category
  return seg.length > 8 ? seg.slice(0, 8) : seg
}

function lucideIconForIpCategory(category: string): Component {
  const c = category || ''
  if (/餐|食|厨|饮|美味/.test(c)) return Utensils
  if (/科技|数码|技术|AI|智能/.test(c)) return LucideCpu
  if (/母婴|宝宝|育儿|孕/.test(c)) return Baby
  if (/职场|办公|商业|管理/.test(c)) return Briefcase
  if (/文化|传统|国学|茶|书/.test(c)) return BookOpen
  if (/虚拟|偶像|赛博|数字|萌宠|生活|情感/.test(c)) return Sparkles
  return Sparkles
}

/** 解析 style_tones：支持字符串（含中英文分隔符）或数组 */
function parseStyleTones(raw: unknown): string[] {
  if (raw == null) return []
  if (Array.isArray(raw)) {
    return raw.map((x) => String(x).trim()).filter(Boolean)
  }
  const s = String(raw).trim()
  if (!s) return []
  const parts = s.split(/[,，、;；|/]+/).map((x) => x.trim()).filter(Boolean)
  return parts.length ? parts : [s]
}

/** 将 API 项目数据映射为 IpCard 展示格式 */
function mapProjectToIpCard(p: Record<string, unknown>, index: number): IpCard {
  const persona = (p.persona_settings as Record<string, unknown>) || p
  const keywords = (p.keywords as string[]) ?? (persona.keywords as string[]) ?? []
  const intro = (p.introduction as string) ?? (persona.introduction as string) ?? ''
  const color = CARD_COLORS[index % CARD_COLORS.length]
  const assets = (p.assets as Record<string, unknown>) || {}
  const createdAt = p.createdAt as string
  let days = (p.days as number) ?? 0
  if (!days && createdAt) {
    const ts = new Date(createdAt).getTime()
    if (!Number.isNaN(ts)) days = Math.floor((Date.now() - ts) / (24 * 60 * 60 * 1000))
  }
  return {
    id: (p.id as number) ?? (p.id as string) ?? index,
    name: (p.name as string) || '未命名',
    category: firstNonEmptyStr(p.industry, p.category, '通用'),
    slogan:
      firstNonEmptyStr(
        persona.ip_experience,
        p.ip_experience,
        p.catchphrase,
        persona.catchphrase,
        intro,
      ) || '基于 AI 分析的专属 IP',
    days,
    assets: {
      scripts: (assets.scripts as number) ?? 0,
      scenes: (assets.scenes as number) ?? 0,
      models: normalizeModel((assets.models as string) || 'Claude'),
    },
    status: (p.status as string) || '待完善',
    progress: (p.progress as number) ?? 0,
    color: color || CARD_COLORS[0],
    traits: (keywords.length ? keywords : ((p.traits as string[]) || [])).slice(0, 3),
    energy: (p.energy as number) ?? (p.progress as number) ?? 0,
    avatarLetter: (p.avatar_letter as string) || (p.name as string)?.slice(0, 1),
    avatarColor: (p.avatar_color as string) || undefined,
    ...(() => {
      const fromSettings = parseStyleTones(persona.style_tones ?? p.style_tones)
      const fromLegacy = parseStyleTones(p.tone ?? persona.tone)
      const styleTones = fromSettings.length ? fromSettings : fromLegacy
      return {
        styleTones,
        tone: styleTones.length ? styleTones.join('、') : String((p.tone ?? persona.tone) || ''),
      }
    })(),
    targetAudience: firstNonEmptyStr(
      String(persona.cl_targetPopulation ?? ''),
      p.target_audience,
      persona.target_audience,
    ),
    introduction: intro || undefined,
    catchphraseText:
      p.catchphrase != null && String(p.catchphrase).trim()
        ? String(p.catchphrase).trim()
        : undefined,
    industryUnderstanding: (() => {
      const v = p.industry_understanding ?? persona.industry_understanding
      return v != null && String(v).trim() ? String(v).trim() : undefined
    })(),
    industryDifferentView: (() => {
      const v = p.unique_views ?? persona.unique_views
      return v != null && String(v).trim() ? String(v).trim() : undefined
    })(),
    targetAudiencePain: (() => {
      const v = p.target_pains ?? persona.target_pains
      return v != null && String(v).trim() ? String(v).trim() : undefined
    })(),
    myRole: (p.myRole as string) || (p.my_role as string) || 'owner',
    ipAge: (() => {
      const v = p.ip_age ?? persona.ip_age
      return v != null && String(v).trim() ? String(v).trim() : undefined
    })(),
    ipConstellation: (() => {
      const v = p.ip_constellation ?? persona.ip_constellation
      return v != null && String(v).trim() ? String(v).trim() : undefined
    })(),
    ipLocation: (() => {
      const v = p.ip_location ?? persona.ip_location
      return v != null && String(v).trim() ? String(v).trim() : undefined
    })(),
    ipPersonality: (() => {
      const v = p.ip_personality ?? persona.ip_personality
      return v != null && String(v).trim() ? String(v).trim() : undefined
    })(),
    ipIdentity: (() => {
      const v = p.ip_identity ?? persona.ip_identity
      return v != null && String(v).trim() ? String(v).trim() : undefined
    })(),
    ipCurrentDoing: (() => {
      const v = p.ip_current_doing ?? persona.ip_current_doing
      return v != null && String(v).trim() ? String(v).trim() : undefined
    })(),
  }
}

function firstNonEmptyStr(...vals: unknown[]): string {
  for (const v of vals) {
    if (v == null) continue
    const s = String(v).trim()
    if (s) return s
  }
  return ''
}

/** 从卡片 + 可选详情接口组装 IP 初始化页表单回填 */
function buildInitPrefillPayload(ip: IpCard, server: Record<string, unknown> | null): Record<string, string | number> {
  const p = server || {}
  const persona = (p.persona_settings as Record<string, unknown>) || {}

  const ipName =
    firstNonEmptyStr(
      String(persona.ip_name ?? ''),
      p.name,
      ip.name,
    ) || '未命名'
  const industry =
    firstNonEmptyStr(
      String(persona.ip_industry ?? ''),
      p.industry,
      ip.category,
    ) || '通用'
  const experienceIntro = firstNonEmptyStr(
    String(persona.ip_experience ?? ''),
    p.industry_understanding,
    persona.industry_understanding,
    ip.industryUnderstanding,
    p.introduction,
    persona.introduction,
    ip.introduction,
  )
  const advantages = firstNonEmptyStr(
    String(persona.cl_advantages ?? ''),
    p.unique_views,
    persona.unique_views,
    ip.industryDifferentView,
  )
  const audienceTarget = firstNonEmptyStr(
    String(persona.cl_targetPopulation ?? ''),
    p.target_audience,
    persona.target_audience,
    ip.targetAudience,
  )
  const painPoints = firstNonEmptyStr(
    String(persona.cl_painPoints ?? ''),
    p.target_pains,
    persona.target_pains,
    ip.targetAudiencePain,
  )
  const toneStyle = firstNonEmptyStr(
    String(persona.style_tones ?? ''),
    p.tone,
    persona.tone,
    ip.tone,
  )
  const defaultSlogan = '基于 AI 分析的专属 IP'
  const catchphrase = firstNonEmptyStr(
    String(persona.style_mantra ?? ''),
    p.catchphrase,
    persona.catchphrase,
    ip.catchphraseText,
    ip.slogan && ip.slogan !== defaultSlogan ? ip.slogan : '',
  )

  const ipAge = firstNonEmptyStr(String(persona.ip_age ?? ''), p.ip_age, persona.ip_age, ip.ipAge)
  const ipCity = firstNonEmptyStr(
    String(persona.ip_city ?? ''),
    p.ip_location,
    persona.ip_location,
    ip.ipLocation,
  )
  const ipIdentity = firstNonEmptyStr(
    String(persona.ip_identityTag ?? ''),
    p.ip_identity,
    persona.ip_identity,
    ip.ipIdentity,
  )
  const mainProducts = firstNonEmptyStr(
    String(persona.cl_mainProducts ?? ''),
    p.ip_current_doing,
    persona.ip_current_doing,
    ip.ipCurrentDoing,
  )
  const customerFeedback = firstNonEmptyStr(
    String(persona.cl_feedback ?? ''),
    persona.customer_feedback,
    (persona as { customerFeedback?: string }).customerFeedback,
  )

  const out: Record<string, string | number> = {
    ipName,
    industry,
    ipAge,
    ipCity,
    ipIdentity,
    experienceIntro,
    mainProducts,
    audienceTarget,
    painPoints,
    advantages,
    customerFeedback,
    toneStyle,
    catchphrase,
  }
  /** 编辑已有项目：带入 id，InitConfig POST generate-ip-report（body 含 project_id）重新生成报告 */
  if (!ip.isFromReport && ip.id != null && String(ip.id).trim() !== '') {
    const nid = typeof ip.id === 'number' ? Math.trunc(ip.id) : Number.parseInt(String(ip.id).trim(), 10)
    if (Number.isFinite(nid)) {
      out.project_id = nid
    }
  }
  return out
}

function saveProjectsToStorage() {
  const list = ipCards.value.map(({ isFromReport, ...rest }) => rest)
  localStorage.setItem(PROJECTS_STORAGE_KEY, JSON.stringify(list))
}

function createIpFromReport(data: Record<string, unknown>): IpCard {
  const r = (data.report as Record<string, unknown>) || data
  const name = (r.name as string) || (data.ipName as string) || '新 IP'
  const oneLine = (r.one_line_intro as string) || (data.personaSummary as string)
  const tags = (r.persona_tags as string[]) || (data.keywords as string[]) || ['新 IP']
  const score = (data.score as number) ?? (data.potentialScore as number) ?? 90
  return {
    id: Date.now(),
    name,
    category: '数字化资产',
    slogan: oneLine || '基于 AI 分析的专属 IP',
    days: 0,
    assets: { scripts: 0, scenes: 0, models: 'Claude' },
    status: '分析完成',
    progress: 100,
    color: pickRandomColor() || CARD_COLORS[0],
    traits: tags.slice(0, 3),
    energy: score,
    isFromReport: true,
    tone: '',
    targetAudience: '',
    styleTones: [],
  }
}

async function loadProjects() {
  loading.value = true
  try {
    // 全新电脑首次进入：路由已预取数据，直接使用，避免重复请求
    const prefetched = sessionStorage.getItem(PROJECTS_PREFETCH_KEY)
    let rawList: Record<string, unknown>[] = []
    if (prefetched) {
      try {
        rawList = JSON.parse(prefetched) as Record<string, unknown>[]
        sessionStorage.removeItem(PROJECTS_PREFETCH_KEY)
      } catch (_) {}
    }
    if (rawList.length === 0) {
      const res = (await listProjects()) as { projects?: unknown[]; list?: unknown[] }
      rawList = (res?.projects ?? res?.list ?? (Array.isArray(res) ? res : [])) as Record<string, unknown>[]
    }
    const list: IpCard[] = rawList.map((p, i) => mapProjectToIpCard(p, i))
    let finalList = list

    const saved = sessionStorage.getItem(REPORT_STORAGE_KEY)
    if (saved) {
      const report = JSON.parse(saved) as Record<string, unknown>
      const newIp = createIpFromReport(report)
      finalList = [newIp, ...list]
      sessionStorage.removeItem(REPORT_STORAGE_KEY)
    }

    ipCards.value = finalList
    saveProjectsToStorage()
  } catch (_) {
    // API 失败时回退到 localStorage
    try {
      const persisted = localStorage.getItem(PROJECTS_STORAGE_KEY)
      let list: IpCard[] = []
      if (persisted) {
        const parsed = JSON.parse(persisted) as IpCard[]
        list = parsed.map((item) => ({
          ...item,
          color: item.color && CARD_COLORS.includes(item.color as (typeof CARD_COLORS)[number])
            ? item.color
            : pickRandomColor(),
          assets: { ...item.assets, models: normalizeModel(item.assets.models) },
        })) as IpCard[]
      }
      if (list.length === 0) list = defaultIpCards.map((c) => ({ ...c, color: pickRandomColor() })) as IpCard[]
      const saved = sessionStorage.getItem(REPORT_STORAGE_KEY)
      if (saved) {
        const report = JSON.parse(saved) as Record<string, unknown>
        const newIp = createIpFromReport(report)
        ipCards.value = [newIp, ...list]
        sessionStorage.removeItem(REPORT_STORAGE_KEY)
      } else {
        ipCards.value = list
      }
      saveProjectsToStorage()
    } catch (__) {
      ipCards.value = defaultIpCards.map((c) => ({ ...c, color: pickRandomColor() || CARD_COLORS[0] }))
      saveProjectsToStorage()
    }
  } finally {
    loading.value = false
  }
}

async function loadCoinBalance() {
  try {
    const res = (await getCoinBalance()) as unknown as Record<string, unknown>
    const bal = res?.balance ?? res?.remaining ?? res?.amount
    coinBalance.value = bal != null ? Number(bal) : null
  } catch (_) {
    coinBalance.value = null
  }
}

function parseWithDayFromStatistics(res: unknown): number | null {
  if (res == null || typeof res !== 'object') return null
  const r = res as Record<string, unknown>
  let raw: unknown = r.withDay ?? r.with_day
  if (raw == null && r.data != null && typeof r.data === 'object') {
    const d = r.data as Record<string, unknown>
    raw = d.withDay ?? d.with_day
  }
  if (raw == null) return null
  const n = Number(raw)
  if (!Number.isFinite(n)) return null
  return Math.max(0, Math.floor(n))
}

/** GET /api/v1/client/coin/statistics → withDay */
async function loadCoinStatistics() {
  try {
    const res = await getCoinStatistics()
    companionWithDay.value = parseWithDayFromStatistics(res)
  } catch (_) {
    companionWithDay.value = null
  }
}

const releasePageHud = usePageHudHold()

onMounted(async () => {
  try {
    await Promise.all([loadProjects(), loadCoinBalance(), loadCoinStatistics()])
  } finally {
    releasePageHud()
  }
})

function onNewProject() {
  /* 孵化新项目：清空初始化问卷草稿、编辑回填与报告缓存，进入 Init 页全部为全新数据 */
  sessionStorage.removeItem(FORM_STORAGE_KEY)
  sessionStorage.removeItem(EDIT_PREFILL_KEY)
  sessionStorage.removeItem(REPORT_STORAGE_KEY)
  router.push('/ip-console/init')
}

const WORKSPACE_PROJECT_KEY = 'ip_workspace_project'
const WORKSPACE_AGENT_KEY = 'ip_workspace_agent'
/** 仅 IP 矩阵卡片「进入排产工作区」进入时置位，供 Workspace 显示过渡加载（弹窗选智能体进入不设此标记） */
const WORKSPACE_HUB_ENTRY_LOADING_KEY = 'sf_workspace_hub_entry_loading'

/** 进入工作区时写入 session，供 Workspace 侧栏直接展示（与矩阵卡片一致，避免再依赖详情接口） */
function buildWorkspaceProjectSessionPayload(ip: IpCard) {
  return {
    id: ip.id,
    name: ip.name,
    avatarLetter: ip.avatarLetter ?? (ip.name as string)?.slice(0, 1) ?? '?',
    avatarColor: ip.avatarColor ?? undefined,
    industry: String(ip.category ?? '').trim(),
    styleTones: styleToneDisplayText(ip),
    keywords: Array.isArray(ip.traits) ? ip.traits.map((t) => String(t).trim()).filter(Boolean) : [],
  }
}

const workspaceDialogVisible = ref(false)
const pendingEnterIp = ref<IpCard | null>(null)

interface AgentItem {
  id: number
  name: string
  agent_type?: string
}
const workspaceAgents = ref<AgentItem[]>([])
const workspaceAgentsLoading = ref(false)

/** 爆款工作流 - 来自 /api/v1/client/quick-entries?type=category */
const quickCategories = ref<QuickEntryCategory[]>([])
const quickCategoriesLoading = ref(false)

/** 快捷指令库 - 来自 /api/v1/client/quick-entries?type=command */
const quickCommands = ref<QuickEntryCommand[]>([])
const quickCommandsLoading = ref(false)

/** iconfont 支持的 icon_class（与 assets/fonts/iconfont 一致） */
const ICONFONT_CLASSES = new Set([
  'linggan', 'notice', 'linggan3', 'linggan2', 'service', 'shenjidaili', 'works', 'suanli',
  'send2', 'send', 'ready2', 'tone', 'industry', 'target_audience', 'agent', 'qiehuan',
  'edit', 'delete', 'add', 'book', 'point', 'hotspot', 'knowledge', 'process',
])

/** API icon_class -> Element Plus 图标（iconfont 无匹配时回退） */
const ICON_MAP: Record<string, typeof Document> = {
  book: Document,
  'book-open': Document,
  document: Document,
  file: Document,
  target: ChatRound,
  send: Promotion,
  flame: Lightning,
  shenjidaili: Document,
  point: ChatRound,
  hotspot: Lightning,
  process: TrendCharts,
}

function getIconComponent(iconClass?: string) {
  if (!iconClass) return Document
  const key = String(iconClass).toLowerCase().replace(/\s/g, '-')
  return ICON_MAP[key] ?? Document
}

function getIconfontClass(iconClass?: string): string | null {
  if (!iconClass) return null
  const key = String(iconClass).toLowerCase().replace(/\s/g, '-')
  return ICONFONT_CLASSES.has(key) ? `iconfont icon-${key}` : null
}

/** 根据 action_value(agent_id) 或 matchNames 解析 agent；点击 item 时用 agentId = action_value 进入工作台 */
function resolveAgent(
  entry: { action_type?: string; action_value?: string; agent_id?: number; title?: string },
  matchNames?: string[]
): AgentItem | null {
  const agentId = entry.agent_id ?? (entry.action_value ? Number(entry.action_value) : undefined)
  if (agentId != null && !Number.isNaN(agentId)) {
    const agents = workspaceAgents.value
    const found = agents.find((a) => a.id === agentId)
    if (found) return { ...found, agent_type: found.agent_type ?? entry.action_type }
    const name = (entry as { title?: string }).title ?? ''
    return { id: agentId, name, agent_type: entry.action_type }
  }
  const name = (entry as { title?: string }).title ?? ''
  const names = matchNames ?? (name ? [name] : [])
  const agents = workspaceAgents.value
  if (!agents.length) return null
  for (const kw of names) {
    const found = agents.find((a) => a.name === kw || a.name.includes(kw) || kw.includes(a.name))
    if (found) return found
  }
  return agents[0] ?? null
}

function normalizeList<T>(res: unknown): T[] {
  if (Array.isArray(res)) return res as T[]
  const raw = res as Record<string, unknown>
  const data = raw?.data as Record<string, unknown> | unknown[] | undefined
  const list = (Array.isArray(data) ? data : data && Array.isArray(data.entries) ? data.entries : raw?.list ?? raw?.records ?? raw?.entries) ?? []
  return Array.isArray(list) ? list : []
}

async function openWorkspaceModal(ip: IpCard) {
  pendingEnterIp.value = ip
  workspaceDialogVisible.value = true
  workspaceAgentsLoading.value = false
  quickCategoriesLoading.value = true
  quickCommandsLoading.value = true
  workspaceAgents.value = []
  quickCategories.value = []
  quickCommands.value = []

  try {
    const [categoriesRes, commandsRes] = await Promise.all([
      getQuickEntryCategories(),
      getQuickEntryCommands(),
    ])

    quickCategories.value = normalizeList<QuickEntryCategory>(categoriesRes)
    quickCommands.value = normalizeList<QuickEntryCommand>(commandsRes)
  } catch (_) {
    quickCategories.value = []
    quickCommands.value = []
  } finally {
    quickCategoriesLoading.value = false
    quickCommandsLoading.value = false
  }
}

function onCategoryClick(entry: QuickEntryCategory) {
  sessionStorage.removeItem('ip_workspace_show_inspiration')
  const agent = resolveAgent(entry, [entry.title])
  if (agent) selectAgentAndEnter(agent)
  else ElMessage.warning('暂无可用智能体，请稍后再试')
}

function onCommandClick(entry: QuickEntryCommand) {
  if (entry.title === '想法碎片落地') {
    sessionStorage.setItem('ip_workspace_show_inspiration', '1')
  } else {
    sessionStorage.removeItem('ip_workspace_show_inspiration')
  }
  const matchNames = entry.title ? [entry.title] : []
  const agent = resolveAgent(entry, matchNames)
  if (agent) selectAgentAndEnter(agent)
  else ElMessage.warning('暂无可用智能体，请稍后再试')
}

function selectAgentAndEnter(agent: AgentItem) {
  const ip = pendingEnterIp.value
  if (!ip) return
  sessionStorage.setItem(WORKSPACE_PROJECT_KEY, JSON.stringify(buildWorkspaceProjectSessionPayload(ip)))
  sessionStorage.setItem(WORKSPACE_AGENT_KEY, JSON.stringify({
    id: agent.id,
    name: agent.name,
    agent_type: agent.agent_type,
  }))
  sessionStorage.setItem('ip_workspace_new_chat', '1')
  workspaceDialogVisible.value = false
  pendingEnterIp.value = null
  router.push({ path: `/ip-console/workspace/${ip.id}` })
}

function closeWorkspaceModal() {
  workspaceDialogVisible.value = false
  pendingEnterIp.value = null
}

function onEnterWorkspace(ip: IpCard) {
  const role = ip.myRole || 'owner'
  if (role !== 'owner') {
    router.push({ path: `/ip-console/pipeline/${ip.id}` })
    return
  }
  try {
    sessionStorage.setItem(WORKSPACE_HUB_ENTRY_LOADING_KEY, '1')
  } catch (_) {
    /* ignore */
  }
  sessionStorage.setItem(WORKSPACE_PROJECT_KEY, JSON.stringify(buildWorkspaceProjectSessionPayload(ip)))
  sessionStorage.removeItem(WORKSPACE_AGENT_KEY)
  sessionStorage.removeItem('ip_workspace_new_chat')
  router.push({ path: `/ip-console/workspace/${ip.id}` })
}

async function onEdit(ip: IpCard) {
  let server: Record<string, unknown> | null = null
  if (!ip.isFromReport && ip.id != null) {
    try {
      const res = (await getProject(ip.id as number | string)) as unknown
      server = (res && typeof res === 'object' ? res : null) as Record<string, unknown> | null
    } catch (_) {
      server = null
    }
  }
  const payload = buildInitPrefillPayload(ip, server)
  sessionStorage.setItem(EDIT_PREFILL_KEY, JSON.stringify(payload))
  router.push('/ip-console/init')
}

async function onDelete(ip: IpCard) {
  try {
    await ElMessageBox.confirm(
      `确定要删除项目「${ip.name}」吗？此操作不可恢复。`,
      '删除项目',
      {
        confirmButtonText: '删除',
        cancelButtonText: '取消',
        type: 'warning',
      }
    )
    if (!ip.isFromReport) {
      await deleteProject(ip.id)
    }
    ipCards.value = ipCards.value.filter((c) => c.id !== ip.id)
    if (ip.isFromReport) {
      sessionStorage.removeItem(REPORT_STORAGE_KEY)
    }
    saveProjectsToStorage()
    ElMessage.success('删除完成')
    if (ipCards.value.length === 0) {
      router.replace('/ip-console')
    }
  } catch (e: unknown) {
    const msg = (e as Error)?.message ?? (e as string)
    if (msg !== 'cancel' && msg !== 'closed') {
      ElMessage.error(typeof msg === 'string' ? msg : '删除失败')
    }
  }
}

function onCardMenuCommand(command: string, ip: IpCard) {
  if (command === 'edit') onEdit(ip)
  else if (command === 'delete') onDelete(ip)
}
</script>

<template>
  <div class="hub-page">
    <div class="hub-content">
      <!-- 头部导航 -->
      <header class="hub-header header-area">
        <div class="header-flex">
          <div class="title-section">
            <h1 class="page-title">项目矩阵</h1>
            <div class="badge-group">
              <span class="tag-pill">Project Matrix</span>
            </div>
          </div>
          <div class="v-divider" role="presentation" />
          <div class="description-box">
            <span class="page-desc-line">用AI重构生产力的边界。</span>
            <span class="page-desc-line">让创意不再孤军奋战，通过矩阵化布局实现影响力的无限裂变。</span>
          </div>
        </div>
      </header>

      <div class="hub-scroll hub-scroll-ip-matrix" v-loading="loading">
      <!-- 概览统计 -->
      <section class="stats-grid">
        <div
          v-for="(stat, i) in stats"
          :key="i"
          class="stat-card"
          :class="[stat.color, { 'stat-card-clickable': stat.path }]"
          @click="stat.path && router.push(stat.path)"
        >
          <div class="stat-icon-wrap">
            <el-icon :size="20"><component :is="stat.icon" /></el-icon>
          </div>
          <div class="stat-content">
            <p class="stat-value">{{ stat.value }}</p>
            <p class="stat-label">{{ stat.label }}</p>
          </div>
        </div>
      </section>

      <!-- IP 阵列：参考设计 1:1（标题条 + 点阵底 + 卡片） -->
      <div class="ip-matrix-toolbar">
        <header class="ip-matrix-page-header">
          <div class="ip-matrix-header-stripe" aria-hidden="true" />
          <h2 class="ip-matrix-page-title">IP 阵列资产</h2>
          <span class="live-badge ip-matrix-live-badge">LIVE: {{ ipCards.length }}<span class="live-dot" /></span>
        </header>
      </div>

      <div class="ip-matrix-cards-grid hub-cards-animate-in">
        <div
          v-for="(ip, i) in ipCards"
          :key="ip.id"
          class="ip-matrix-card"
          :style="getIpCardCssVars(ip, i)"
        >
          <div class="ip-matrix-card-num" aria-hidden="true">{{ String(i + 1).padStart(2, '0') }}</div>
          <div class="ip-matrix-card-content">
            <div class="ip-matrix-header-compact">
              <div class="ip-matrix-icon-box">
                <component
                  :is="lucideIconForIpCategory(ip.category)"
                  :size="22"
                  :stroke-width="2"
                  class="ip-matrix-lucide"
                  aria-hidden="true"
                />
              </div>
              <div class="ip-matrix-header-info">
                <div class="ip-matrix-title-row">
                  <span class="ip-matrix-name">{{ ip.name }}</span>
                  <span v-if="ip.myRole && ip.myRole !== 'owner'" class="ip-matrix-collab-badge">协作</span>
                  <span class="ip-matrix-category-badge">{{ shortCategoryLabel(ip.category) }}</span>
                </div>
                <div class="ip-matrix-tone-line">
                  风格调性：<span>{{ styleToneDisplayText(ip) || '—' }}</span>
                </div>
              </div>
              <el-dropdown
                trigger="click"
                class="ip-matrix-card-more"
                @click.stop
                @command="(cmd: string) => onCardMenuCommand(cmd, ip)"
              >
                <el-icon :size="18" class="ip-matrix-card-more-icon"><MoreFilled /></el-icon>
                <template #dropdown>
                  <el-dropdown-menu>
                    <el-dropdown-item v-if="!ip.myRole || ip.myRole === 'owner'" command="edit">
                      <el-icon :size="14"><Edit /></el-icon>
                      编辑
                    </el-dropdown-item>
                    <el-dropdown-item v-if="!ip.myRole || ip.myRole === 'owner'" command="delete" divided>
                      <el-icon :size="14"><Delete /></el-icon>
                      删除
                    </el-dropdown-item>
                  </el-dropdown-menu>
                </template>
              </el-dropdown>
            </div>
            <p class="ip-matrix-description">{{ cardDescriptionPlain(ip) }}</p>
            <div class="ip-matrix-tags-row">
              <span
                v-for="(t, ti) in ip.traits"
                :key="`${ip.id}-${t}-${ti}`"
                class="ip-matrix-tag-pill"
                :style="ipMatrixTagPillStyle(ti, i)"
              ># {{ t }}</span>
            </div>
            <button type="button" class="ip-matrix-btn-action" @click="onEnterWorkspace(ip)">
              {{ ip.myRole && ip.myRole !== 'owner' ? '进入排产' : '进入排产工作区' }}
              <ArrowRight :size="14" :stroke-width="2.5" aria-hidden="true" />
            </button>
          </div>
        </div>

        <button type="button" class="ip-matrix-card ip-matrix-card-empty" @click="onNewProject">
          <div class="ip-matrix-empty-icon">
            <Plus :size="24" :stroke-width="2" aria-hidden="true" />
          </div>
          <h3 class="ip-matrix-empty-title">孵化新 IP 项目</h3>
          <p class="ip-matrix-empty-caption">AI 深度建模，初始化您的数字资产</p>
        </button>
      </div>
      </div>
    </div>

    <!-- //选择创作模式弹窗（严格还原 HTML 样式） -->
    <Teleport to="body">
      <Transition name="workspace-modal">
        <div
          v-if="workspaceDialogVisible"
          class="workspace-modal-overlay"
          @click.self="closeWorkspaceModal"
        >
          <div class="workspace-modal-panel">
            <!-- 右上角关闭按钮 -->
            <button
              type="button"
              class="workspace-modal-close"
              aria-label="关闭"
              @click="closeWorkspaceModal"
            >
              <el-icon :size="24"><Close /></el-icon>
            </button>

            <!-- 弹窗标题 -->
            <h2 class="workspace-modal-title">选择创作模式</h2>

            <!-- 上半区：爆款工作流 (type=category) -->
            <div class="mode-section mode-section-today">
              <h3 class="mode-section-title">
                <el-icon :size="18" class="mode-section-icon"><TrendCharts /></el-icon>
                爆款工作流
              </h3>
              <div v-if="workspaceAgentsLoading || quickCategoriesLoading" class="mode-loading">加载中...</div>
              <div v-else-if="!quickCategories.length" class="mode-loading">暂无分类</div>
              <div v-else class="mode-today-row">
                <button
                  v-for="c in quickCategories"
                  :key="c.id"
                  type="button"
                  class="mode-today-btn"
                  @click="onCategoryClick(c)"
                >
                  <div class="mode-today-icon-wrap">
                    <i
                      v-if="getIconfontClass(c.icon_class)"
                      :class="getIconfontClass(c.icon_class)"
                      class="mode-today-icon"
                      :style="{ color: c.bg_color || '#64748b', fontSize: '28px' }"
                    />
                    <component
                      v-else
                      :is="getIconComponent(c.icon_class)"
                      class="mode-today-icon"
                      :style="{ color: c.bg_color || '#64748b' }"
                    />
                  </div>
                  <span class="mode-today-label">{{ c.title }}</span>
                </button>
              </div>
            </div>

            <!-- 下半区：快捷指令库 (type=command) -->
            <div class="mode-section mode-section-shortcut">
              <h3 class="mode-section-title">
                <el-icon :size="18" class="mode-section-icon"><List /></el-icon>
                快捷指令库
              </h3>
              <div v-if="workspaceAgentsLoading || quickCommandsLoading" class="mode-loading">加载中...</div>
              <div v-else-if="!quickCommands.length" class="mode-loading">暂无指令</div>
              <ul v-else class="mode-shortcut-list custom-scrollbar">
                <li v-for="cmd in quickCommands" :key="cmd.id">
                  <button
                    type="button"
                    class="mode-shortcut-card"
                    @click="onCommandClick(cmd)"
                  >
                    <div class="mode-shortcut-icon" :style="cmd.bg_color ? { color: cmd.bg_color } : undefined">
                      <i
                        v-if="getIconfontClass(cmd.icon_class)"
                        :class="getIconfontClass(cmd.icon_class)"
                        class="mode-shortcut-iconfont"
                      />
                      <el-icon v-else :size="20">
                        <component :is="getIconComponent(cmd.icon_class)" />
                      </el-icon>
                    </div>
                    <div class="mode-shortcut-body">
                      <span class="mode-shortcut-title">{{ cmd.title }}</span>
                      <span class="mode-shortcut-desc">{{ cmd.subtitle ?? '' }}</span>
                    </div>
                    <div class="mode-shortcut-arrow">
                      <el-icon :size="20"><CaretRight /></el-icon>
                    </div>
                  </button>
                </li>
              </ul>
            </div>
          </div>
        </div>
      </Transition>
    </Teleport>
  </div>
</template>

<style scoped>
/* 左右留白与自动剪辑一致，只保留主内容区边距 */
.hub-page {
  min-width: 0;
  width: 100%;
  max-width: none;
  margin: 0;
  background: #ffffff;
  display: flex;
  flex-direction: column;
  min-height: 0;
  height: calc(100vh - 48px);
  max-height: calc(100vh - 48px);
  overflow: hidden;
  box-sizing: border-box;
}

[data-theme='dark'] .hub-page {
  background: #12141a;
}

.hub-content {
  width: 100%;
  flex: 1;
  min-height: 0;
  min-width: 0;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

/* 页头固定，统计 + 工具栏 + IP 阵列统一在此区域内滚动 */
.hub-scroll {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  overflow-x: hidden;
}

/* IP 阵列滚动区：点阵 + 极光（对齐参考 HTML） */
.hub-scroll-ip-matrix {
  position: relative;
  padding: 0px 0px 48px;
  box-sizing: border-box;
  /* background-color: #f8f9fb;
  background-image:
    radial-gradient(circle at 0% 0%, rgba(249, 115, 22, 0.03) 0%, transparent 40%),
    radial-gradient(circle at 100% 100%, rgba(59, 130, 246, 0.02) 0%, transparent 40%),
    radial-gradient(#e2e8f0 1.2px, transparent 1.2px);
  background-size: 100% 100%, 100% 100%, 32px 32px; */
}

[data-theme='dark'] .hub-scroll-ip-matrix {
  background-color: #0f1117;
  background-image:
    radial-gradient(circle at 0% 0%, rgba(249, 115, 22, 0.08) 0%, transparent 42%),
    radial-gradient(circle at 100% 100%, rgba(59, 130, 246, 0.06) 0%, transparent 42%),
    radial-gradient(rgba(148, 163, 184, 0.22) 1.2px, transparent 1.2px);
}

.hub-header {
  flex-shrink: 0;
  min-width: 0;
}

/* 页头：与资产中心 / 思维中枢统一（不随下方区域滚动） */
.header-area {
  flex-shrink: 0;
  background: #ffffff;
  padding-bottom: 30px;
  box-sizing: border-box;
}

[data-theme='dark'] .header-area {
  background: #12141a;
}

.header-flex {
  display: flex;
  align-items: stretch;
  gap: 28px;
}

.title-section {
  display: flex;
  flex-direction: column;
  gap: 12px;
  flex-shrink: 0;
  align-self: flex-start;
}

.page-title {
  margin: 0;
  font-size: 40px;
  font-weight: 950;
  letter-spacing: -0.04em;
  color: #1e293b;
  line-height: 1;
}

[data-theme='dark'] .page-title {
  color: #f1f5f9;
}

.badge-group {
  display: flex;
  align-items: center;
  gap: 12px;
}

.tag-pill {
  font-size: 10px;
  font-weight: 800;
  color: #f97316;
  background: #fff7ed;
  padding: 4px 10px;
  border-radius: 6px;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  border: 1px solid rgba(249, 115, 22, 0.1);
  line-height: 1;
  display: inline-block;
}

[data-theme='dark'] .tag-pill {
  background: rgba(249, 115, 22, 0.12);
  color: #fb923c;
  border-color: rgba(251, 146, 60, 0.35);
}

.v-divider {
  width: 1px;
  align-self: stretch;
  min-height: 64px;
  height: auto;
  margin: 0;
  flex-shrink: 0;
  border: none;
  padding: 0;
  background: linear-gradient(
    to bottom,
    #cbd5e1 0%,
    rgba(203, 213, 225, 0.55) 50%,
    transparent 100%
  );
}

[data-theme='dark'] .v-divider {
  background: linear-gradient(
    to bottom,
    rgba(148, 163, 184, 0.55) 0%,
    rgba(148, 163, 184, 0.2) 55%,
    transparent 100%
  );
}

.description-box {
  flex: 0 1 auto;
  max-width: min(560px, 100%);
  min-width: 0;
  padding-top: 6px;
  align-self: flex-start;
}

.page-desc-line {
  font-size: 15px;
  color: #64748b;
  line-height: 1.8;
  font-weight: 500;
  display: block;
}

.page-desc-line:last-child {
  margin-bottom: 0;
}

[data-theme='dark'] .page-desc-line {
  color: #94a3b8;
}

@media (max-width: 1024px) {
  .hub-page {
    height: calc(100vh - 32px);
    max-height: calc(100vh - 32px);
  }
}

@media (max-width: 900px) {
  .header-area {
    padding: 24px 0 20px;
  }

  .header-flex {
    flex-direction: column;
    gap: 16px;
  }

  .page-title {
    font-size: 28px;
  }

  .v-divider {
    width: 100%;
    height: 1px;
    min-height: 0;
    align-self: stretch;
    margin: 0;
    background: linear-gradient(to right, #cbd5e1 0%, rgba(203, 213, 225, 0.35) 100%);
  }

  [data-theme='dark'] .v-divider {
    background: linear-gradient(to right, rgba(148, 163, 184, 0.45) 0%, transparent 100%);
  }
}

.brand-icon {
  width: 36px;
  height: 36px;
  background: #f97316;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
}

@keyframes hub-breathe-dot {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.5; }
}

[data-theme='dark'] .hub-agent-badge {
  background: rgba(255, 255, 255, 0.08);
  border-color: rgba(255, 255, 255, 0.08);
  color: #94a3b8;
}

.header-actions {
  display: flex;
  align-items: center;
  gap: 12px;
  width: 100%;
}

@media (min-width: 768px) {
  .header-actions {
    width: auto;
  }
}

.btn-new {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 10px 20px;
  background: #0f172a;
  color: #fff;
  border: none;
  border-radius: 24px;
  font-size: 14px;
  font-weight: 700;
  cursor: pointer;
  transition: background 0.2s, transform 0.1s;
}

.btn-new:hover {
  background: #f97316;
}

.btn-new:active {
  transform: scale(0.95);
}

[data-theme='dark'] .btn-new {
  background: #1e293b;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 12px;
  margin-bottom: 40px;
  flex-shrink: 0;
  min-width: 0;
}

@media (min-width: 768px) {
  .stats-grid {
    grid-template-columns: repeat(4, 1fr);
  }
}

.stat-card {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px 14px;
  background: #fff;
  border-radius: 8px;
  border: 1px solid #f1f5f9;
  position: relative;
  overflow: hidden;
  box-shadow: 0 10px 30px -8px rgba(15, 23, 42, 0.05), 0 0 0 1px rgba(15, 23, 42, 0.02);
  transition: transform 0.25s ease, box-shadow 0.25s ease, border-color 0.2s ease;
}

.stat-card::after {
  content: '';
  position: absolute;
  right: -22px;
  bottom: -24px;
  width: 86px;
  height: 86px;
  border-radius: 50%;
  pointer-events: none;
}

/* 右下角装饰圆与对应 icon 主色一致 */
.stat-card.stat-orange::after {
  background: #ea580c;
  opacity: 0.07;
}

.stat-card.stat-blue::after {
  background: #2563eb;
  opacity: 0.07;
}

.stat-card.stat-emerald::after {
  background: #059669;
  opacity: 0.07;
}

.stat-card.stat-purple::after {
  background: #7c3aed;
  opacity: 0.07;
}

[data-theme='dark'] .stat-card.stat-orange::after,
[data-theme='dark'] .stat-card.stat-blue::after,
[data-theme='dark'] .stat-card.stat-emerald::after,
[data-theme='dark'] .stat-card.stat-purple::after {
  opacity: 0.12;
}

.stat-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 20px 40px -16px rgba(15, 23, 42, 0.12), 0 0 0 1px rgba(15, 23, 42, 0.03);
}

.stat-card-clickable {
  cursor: pointer;
  transition: transform 0.2s ease, box-shadow 0.2s ease, border-color 0.2s ease;
}

.stat-card-clickable:hover {
  border-color: #e2e8f0;
}

[data-theme='dark'] .stat-card-clickable:hover {
  background: rgba(255, 255, 255, 0.08);
  border-color: rgba(255, 255, 255, 0.12);
}

[data-theme='dark'] .stat-card {
  background: rgba(255, 255, 255, 0.04);
  border-color: rgba(255, 255, 255, 0.08);
}

.stat-icon-wrap {
  width: 32px;
  height: 32px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.stat-blue .stat-icon-wrap { background: #eff6ff; color: #2563eb; }
.stat-orange .stat-icon-wrap { background: #fff7ed; color: #ea580c; }
.stat-emerald .stat-icon-wrap { background: #ecfdf5; color: #059669; }
.stat-purple .stat-icon-wrap { background: #f5f3ff; color: #7c3aed; }

[data-theme='dark'] .stat-blue .stat-icon-wrap { background: rgba(37, 99, 235, 0.2); }
[data-theme='dark'] .stat-orange .stat-icon-wrap { background: rgba(234, 88, 12, 0.2); }
[data-theme='dark'] .stat-emerald .stat-icon-wrap { background: rgba(5, 150, 105, 0.2); }
[data-theme='dark'] .stat-purple .stat-icon-wrap { background: rgba(124, 58, 237, 0.2); }

.stat-label {
  font-size: 11px;
  font-weight: 700;
  color: #94a3b8;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  margin: 2px 0 0 0;
}

.stat-value {
  font-size: 18px;
  line-height: 1.1;
  font-weight: 900;
  color: #0f172a;
  margin: 0;
  letter-spacing: -0.03em;
}

.stat-content {
  min-width: 0;
  display: flex;
  flex-direction: column;
  justify-content: center;
}

@media (max-width: 767px) {
  .stat-value {
    font-size: 16px;
  }
}

[data-theme='dark'] .stat-value {
  color: #f1f5f9;
}

.ip-matrix-toolbar {
  display: flex;
  justify-content: flex-start;
  align-items: center;
  flex-shrink: 0;
  margin-bottom: 32px;
}

.ip-matrix-page-header {
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 0;
  flex-wrap: wrap;
  row-gap: 8px;
}

.ip-matrix-header-stripe {
  width: 4px;
  height: 30px;
  background: #f97316;
  border-radius: 10px;
  flex-shrink: 0;
  align-self: center;
}

.ip-matrix-page-title {
  margin: 0;
  font-size: 28px;
  font-weight: 950;
  font-style: normal;
  letter-spacing: -0.03em;
  text-transform: none;
  color: #1e293b;
  line-height: 1.2;
}

.ip-matrix-live-badge {
  margin-left: 6px;
  flex-shrink: 0;
}

[data-theme='dark'] .ip-matrix-page-title {
  color: #f1f5f9;
}

.toolbar {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  /* margin-bottom: 24px; */
  padding: 0 2px;
  flex-shrink: 0;
  gap: 12px;
}

.toolbar-head-block {
  min-width: 0;
}

.toolbar-header-tags {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 6px;
}

.badge-brand {
  background: #fff7ed;
  color: #ff6b35;
  border: 1px solid #ffedd5;
  border-radius: 6px;
  padding: 4px 10px;
  font-size: 12px;
  font-weight: 900;
  text-transform: uppercase;
  letter-spacing: 0.1em;
  line-height: 1;
  display: inline-block;
}

.toolbar-tag-muted {
  color: #cbd5e1;
  font-size: 12px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.08em;
}

[data-theme='dark'] .badge-brand {
  background: rgba(255, 107, 53, 0.14);
  color: #fb923c;
  border-color: rgba(251, 146, 60, 0.35);
}

[data-theme='dark'] .toolbar-tag-muted {
  color: #94a3b8;
}

.toolbar-title {
  font-size: 1.125rem;
  font-weight: 800;
  letter-spacing: -0.02em;
  color: #0f172a;
  margin: 0;
}

[data-theme='dark'] .toolbar-title {
  color: #f1f5f9;
}

.live-badge {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 2px 8px;
  background: #e2e8f0;
  color: #475569;
  font-size: 10px;
  font-weight: 800;
  border-radius: 24px;
  text-transform: uppercase;
}

.live-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #22c55e;
  animation: live-dot-breathe 1.5s ease-in-out infinite;
}

@keyframes live-dot-breathe {
  0%, 100% { opacity: 1; transform: scale(1); }
  50% { opacity: 0.5; transform: scale(0.85); }
}

[data-theme='dark'] .live-badge {
  background: rgba(255, 255, 255, 0.1);
  color: #94a3b8;
}

.ip-matrix-cards-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
  gap: 16px;
  min-width: 0;
}

/* IP 卡片展示动画 */
.hub-cards-animate-in .ip-matrix-card {
  animation: hub-card-in 0.45s cubic-bezier(0.34, 1.56, 0.64, 1) both;
}

.hub-cards-animate-in .ip-matrix-card:nth-child(1) { animation-delay: 0.05s; }
.hub-cards-animate-in .ip-matrix-card:nth-child(2) { animation-delay: 0.1s; }
.hub-cards-animate-in .ip-matrix-card:nth-child(3) { animation-delay: 0.15s; }
.hub-cards-animate-in .ip-matrix-card:nth-child(4) { animation-delay: 0.2s; }
.hub-cards-animate-in .ip-matrix-card:nth-child(5) { animation-delay: 0.25s; }
.hub-cards-animate-in .ip-matrix-card:nth-child(6) { animation-delay: 0.3s; }
.hub-cards-animate-in .ip-matrix-card:nth-child(7) { animation-delay: 0.35s; }
.hub-cards-animate-in .ip-matrix-card:nth-child(8) { animation-delay: 0.4s; }
.hub-cards-animate-in .ip-matrix-card:nth-child(n+9) { animation-delay: 0.45s; }

@keyframes hub-card-in {
  from {
    opacity: 0;
    transform: translateY(16px) scale(0.97);
  }
  to {
    opacity: 1;
    transform: translateY(0) scale(1);
  }
}

/* —— IP 矩阵卡片（对齐参考 HTML 1:1） —— */
.ip-matrix-card {
  --ip-card-color: #f97316;
  --ip-card-light: #f9731615;
  background: #ffffff;
  border-radius: 24px;
  padding: 24px;
  position: relative;
  overflow: hidden;
  border: 1.5px solid #f1f5f9;
  box-shadow: 0 4px 15px rgba(15, 23, 42, 0.01);
  transition: all 0.4s cubic-bezier(0.16, 1, 0.3, 1);
  display: flex;
  flex-direction: column;
  /* min-height: 350px; */
}

[data-theme='dark'] .ip-matrix-card {
  background: rgba(255, 255, 255, 0.04);
  border-color: rgba(255, 255, 255, 0.1);
  box-shadow: none;
}

.ip-matrix-card:hover {
  transform: translateY(-6px);
  border-color: #f97316;
  box-shadow: 0 15px 35px -5px rgba(249, 115, 22, 0.1);
}

.ip-matrix-card-num {
  position: absolute;
  right: -5px;
  top: -5px;
  font-size: 80px;
  font-weight: 950;
  color: #f1f5f9;
  line-height: 1;
  z-index: 1;
  pointer-events: none;
  transition: color 0.5s ease;
}

.ip-matrix-card:hover .ip-matrix-card-num {
  color: rgba(249, 115, 22, 0.05);
}

[data-theme='dark'] .ip-matrix-card-num {
  color: rgba(148, 163, 184, 0.12);
}

.ip-matrix-card-content {
  position: relative;
  z-index: 10;
  flex: 1;
  display: flex;
  flex-direction: column;
  min-height: 0;
}

.ip-matrix-header-compact {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  margin-bottom: 20px;
}

.ip-matrix-icon-box {
  width: 44px;
  height: 44px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  background: var(--ip-card-light);
  color: var(--ip-card-color);
  border: 1px solid rgba(0, 0, 0, 0.01);
}

[data-theme='dark'] .ip-matrix-icon-box {
  border-color: rgba(255, 255, 255, 0.06);
}

.ip-matrix-lucide {
  flex-shrink: 0;
}

.ip-matrix-header-info {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}

.ip-matrix-title-row {
  display: flex;
  align-items: center;
  gap: 8px;
  min-width: 0;
}

.ip-matrix-name {
  font-size: 18px;
  font-weight: 950;
  color: #0f172a;
  letter-spacing: -0.5px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

[data-theme='dark'] .ip-matrix-name {
  color: #f1f5f9;
}

.ip-matrix-collab-badge {
  font-size: 11px;
  padding: 1px 6px;
  border-radius: 4px;
  background: var(--el-color-info-light-9);
  color: var(--el-color-info);
  font-weight: 500;
  margin-right: 6px;
}

.ip-matrix-category-badge {
  font-size: 10px;
  font-weight: 950;
  color: #fff;
  background: var(--ip-card-color);
  padding: 2px 6px;
  border-radius: 4px;
  text-transform: uppercase;
  opacity: 0.9;
  flex-shrink: 0;
}

.ip-matrix-tone-line {
  font-size: 11px;
  font-weight: 700;
  color: #64748b;
}

.ip-matrix-tone-line span {
  color: var(--ip-card-color);
  font-weight: 800;
}

.ip-matrix-card-more {
  flex-shrink: 0;
  margin-left: auto;
  padding: 4px;
  border-radius: 8px;
  cursor: pointer;
  outline: none;
}

.ip-matrix-card-more-icon {
  color: #94a3b8;
  transition: color 0.2s;
}

.ip-matrix-card-more:hover .ip-matrix-card-more-icon {
  color: #f97316;
}

.ip-matrix-description {
  font-size: 13px;
  color: #64748b;
  font-weight: 500;
  line-height: 1.6;
  height: 6.4em;
  display: -webkit-box;
  -webkit-line-clamp: 4;
  line-clamp: 4;
  -webkit-box-orient: vertical;
  overflow: hidden;
  text-overflow: ellipsis;
  margin: 0 0 16px 0;
  word-break: break-word;
}

[data-theme='dark'] .ip-matrix-description {
  color: #94a3b8;
}

.ip-matrix-tags-row {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-bottom: 24px;
}

.ip-matrix-tag-pill {
  font-size: 10px;
  font-weight: 900;
  padding: 3px 10px;
  border-radius: 8px;
  background: var(--ip-tag-bg, #eff6ff);
  color: var(--ip-tag-text, #3b82f6);
  border: 1px solid transparent;
}

.ip-matrix-btn-action {
  width: 100%;
  padding: 14px;
  border-radius: 12px;
  background: #0f172a;
  color: #fff;
  font-size: 13px;
  font-weight: 900;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  transition: background 0.2s;
  cursor: pointer;
  border: none;

}

.ip-matrix-btn-action:hover {
  background: #000000;
}

[data-theme='dark'] .ip-matrix-btn-action {
  background: #1e293b;
}

[data-theme='dark'] .ip-matrix-btn-action:hover {
  background: #0f172a;
}

/* 孵化占位卡片 */
.ip-matrix-card-empty {
  border: 2px dashed #e2e8f0;
  background: transparent;
  box-shadow: none;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  color: #94a3b8;
  cursor: pointer;
  padding: 24px;
}

.ip-matrix-card-empty:hover {
  border-color: #f97316;
  color: #f97316;
  background: #ffffff;
}

[data-theme='dark'] .ip-matrix-card-empty:hover {
  background: rgba(255, 255, 255, 0.06);
}

.ip-matrix-card-empty.ip-matrix-card:hover {
  box-shadow: none;
  transform: translateY(-6px);
}

.ip-matrix-empty-icon {
  width: 48px;
  height: 48px;
  border-radius: 50%;
  background: #f1f5f9;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 12px;
  transition: background 0.3s, color 0.3s;
  color: #64748b;
}

.ip-matrix-card-empty:hover .ip-matrix-empty-icon {
  background: #f97316;
  color: #ffffff;
}

.ip-matrix-empty-title {
  margin: 0;
  font-size: 14px;
  font-weight: 900;
  font-style: italic;
  color: inherit;
}

.ip-matrix-empty-caption {
  margin: 4px 0 0 0;
  font-size: 10px;
  font-weight: 700;
  text-align: center;
  line-height: 1.4;
  max-width: 220px;
  opacity: 0.5;
}

/* ========== 选择创作模式弹窗（严格还原 HTML） ========== */
/* 弹窗过渡动画 (Q弹入场) */
.workspace-modal-enter-active,
.workspace-modal-leave-active {
  transition: all 0.4s cubic-bezier(0.16, 1, 0.3, 1);
}
.workspace-modal-enter-from,
.workspace-modal-leave-to {
  opacity: 0;
}
.workspace-modal-enter-from .workspace-modal-panel,
.workspace-modal-leave-to .workspace-modal-panel {
  transform: scale(0.96) translateY(24px);
}

.workspace-modal-overlay {
  position: fixed;
  inset: 0;
  z-index: 2000;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 16px 24px;
  background: rgba(15, 23, 42, 0.4);
  backdrop-filter: blur(2px);
}

.workspace-modal-panel {
  position: relative;
  width: 100%;
  max-width: 640px;
  background: #fff;
  border-radius: 24px;
  box-shadow: 0 20px 60px -15px rgba(0, 0, 0, 0.1);
  border: 1px solid rgba(255, 255, 255, 0.2);
  overflow: hidden;
  display: flex;
  flex-direction: column;
  padding: 32px 40px;
  transition: transform 0.4s cubic-bezier(0.16, 1, 0.3, 1);
}

.workspace-modal-close {
  position: absolute;
  top: 24px;
  right: 24px;
  padding: 8px;
  color: #94a3b8;
  background: transparent;
  border: none;
  border-radius: 50%;
  cursor: pointer;
  transition: color 0.2s, background 0.2s;
}
.workspace-modal-close:hover {
  color: #475569;
  background: #f8fafc;
}
.workspace-modal-close:active {
  transform: scale(0.95);
}

.workspace-modal-title {
  font-size: 26px;
  font-weight: 700;
  color: #1e293b;
  letter-spacing: -0.025em;
  margin: 0 0 32px 0;
}

.mode-section {
  margin-bottom: 40px;
}
.mode-section-shortcut {
  flex: 1;
  margin-bottom: 0;
  min-height: 0;
}

.mode-section-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 15px;
  font-weight: 700;
  color: #334155;
  margin: 0 0 20px 0;
}

.mode-section-title .mode-section-icon {
  color: #f97316;
  flex-shrink: 0;
}
.mode-section-shortcut .mode-section-title {
  margin-bottom: 16px;
}

.mode-loading {
  padding: 24px;
  text-align: center;
  font-size: 13px;
  color: #94a3b8;
}

/* 爆款工作流 - 64x64 圆角方形容器 */
.mode-today-row {
  display: flex;
  align-items: center;
  gap: 8px;
  justify-content: space-between;
}

.mode-today-btn {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;
  flex: 1;
  padding: 0;
  background: transparent;
  border: none;
  cursor: pointer;
  transition: all 0.3s;
  min-width: 0;
}
.mode-today-btn:hover {
  transform: translateY(-4px);
}

.mode-today-icon-wrap {
  width: 64px;
  height: 64px;
  border-radius: 20px;
  background: #fff;
  border: 1px solid #f1f5f9;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.02);
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.3s;
}
.mode-today-btn:hover .mode-today-icon-wrap {
  box-shadow: 0 8px 20px rgba(0, 0, 0, 0.06);
  border-color: #e2e8f0;
  background: rgba(255, 237, 213, 0.3);
}

.mode-today-icon {
  width: 28px;
  height: 28px;
}

.mode-today-label {
  font-size: 14px;
  font-weight: 700;
  color: #334155;
  letter-spacing: 0.025em;
  transition: color 0.3s;
}
.mode-today-btn:hover .mode-today-label {
  color: #ff6b35;
}

/* 快捷指令库 - 卡片列表 */
.mode-shortcut-list {
  list-style: none;
  margin: 0;
  padding: 6px 20px 6px 6px;
  display: flex;
  flex-direction: column;
  gap: 12px;
  max-height: 280px;
  overflow-y: auto;
  overflow-x: hidden;
}

/* 优雅的细滚动条 */
.custom-scrollbar::-webkit-scrollbar {
  width: 5px;
  height: 5px;
}
.custom-scrollbar::-webkit-scrollbar-track {
  background: transparent;
}
.custom-scrollbar::-webkit-scrollbar-thumb {
  background: #cbd5e1;
  border-radius: 4px;
}
.custom-scrollbar::-webkit-scrollbar-thumb:hover {
  background: #94a3b8;
}

.mode-shortcut-card {
  display: flex;
  align-items: center;
  width: 100%;
  padding: 16px;
  background: #fff;
  border: 1px solid rgba(226, 232, 240, 0.8);
  border-radius: 16px;
  cursor: pointer;
  transition: all 0.2s;
  text-align: left;
}
.mode-shortcut-card:hover {
  border-color: rgba(255, 107, 53, 0.4);
  box-shadow: 0 6px 20px -6px rgba(255, 107, 53, 0.12);
  transform: translateY(-2px);
}

.mode-shortcut-icon {
  width: 44px;
  height: 44px;
  min-width: 44px;
  border-radius: 14px;
  background: #f8fafc;
  border: 1px solid #f1f5f9;
  color: #94a3b8;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-right: 16px;
  transition: all 0.2s;
}
.mode-shortcut-card:hover .mode-shortcut-icon {
  background: #fff7ed;
  color: #ff6b35;
  border-color: #ffedd5;
}

.mode-shortcut-iconfont {
  font-size: 20px;
}

.mode-shortcut-body {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  justify-content: center;
  gap: 4px;
}

.mode-shortcut-title {
  font-size: 16px;
  font-weight: 700;
  color: #1e293b;
  margin-bottom: 4px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  transition: color 0.2s;
}
.mode-shortcut-card:hover .mode-shortcut-title {
  color: #ff6b35;
}

.mode-shortcut-desc {
  font-size: 13px;
  color: #64748b;
  line-height: 1.4;
  max-width: 15em;
  min-height: calc(1.4em * 2);
  overflow: hidden;
  white-space: normal;
  word-break: break-all;
  display: -webkit-box;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
  line-clamp: 2;
  transition: color 0.2s;
}
.mode-shortcut-card:hover .mode-shortcut-desc {
  color: #475569;
}

.mode-shortcut-arrow {
  width: 32px;
  height: 32px;
  min-width: 32px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #cbd5e1;
  margin-left: 8px;
  transition: all 0.2s;
}
.mode-shortcut-card:hover .mode-shortcut-arrow {
  color: #ff6b35;
  transform: translateX(4px);
}

</style>
