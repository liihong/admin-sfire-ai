<script setup lang="ts">
import {
  ref,
  computed,
  watch,
  onMounted,
  onBeforeUnmount,
  reactive,
  nextTick,
  TransitionGroup,
  markRaw,
  type Component,
} from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  listConversations,
  getConversation,
  deleteConversation,
} from '@/api/conversations'
import { listInspirations, deleteInspiration, createInspiration } from '@/api/inspirations'
import { getTrendsList } from '@/api/trends'
import { getQuickEntryCategories, getQuickEntryCommands, type QuickEntryCategory, type QuickEntryCommand } from '@/api/quickEntries'
import { getDictItems, parseDictItemsToOptions } from '@/api/dict'
import { getCoinBalance, getCoinTransactions } from '@/api/coin'
import { switchProject, getActiveProject } from '@/api/projects'
import { useAuth } from '@/composables/useAuth'
import {
  useProductionPipeline,
  currentUserIdFromAuth,
  type LocalPipelineTask,
  type PipelineTeamMember,
} from '@/composables/useProductionPipeline'
import { inviteProjectMember, type ProjectMemberRole } from '@/api/projectMembers'
import { useRechargeModal } from '@/composables/useRechargeModal'
import { useCountUp } from '@/composables/useCountUp'
import { generateChatStream } from '@/api/chat'
import { extractDouyinCaption } from '@/api/tools'
import {
  listBenchmarkAccounts,
  addBenchmarkAccount,
  deleteBenchmarkAccount,
  refreshBenchmarkAccountProfile,
  listBenchmarkAccountVideos,
  type BenchmarkVideoItem,
  type BenchmarkAccountRecord,
} from '@/api/benchmarkAccounts'
import type { ChatRequest } from '@/api/types'
import { marked } from 'marked'
import { brandLogoUrl } from '@/assets/brand/logoUrl'
import {
  Promotion,
  ChatRound,
  MoreFilled,
  Edit,
  Delete,
  Loading,
  GoldMedal,
  ChatDotSquare,
  Lightning,
  TrendCharts,
  List,
  Close,
  Cpu,
  ArrowRight,
  ArrowLeft,
  CircleCheck,
  CircleClose,
  CirclePlus,
  EditPen,
  VideoCamera,
  MagicStick,
  Folder,
  Link,
  Odometer,
} from '@element-plus/icons-vue'
import {
  Anchor,
  CircleCheck as LucideCircleCheck,
  Copy,
  Crosshair,
  Drama,
  FileText,
  Heading,
  LayoutGrid,
  Lightbulb,
  Link2,
  List as LucideList,
  Megaphone,
  MessageCircle,
  MessageCircleQuestion,
  MessagesSquare,
  Mic,
  PenLine,
  PenTool,
  Scissors,
  Search,
  ShieldAlert,
  Sparkles,
  TrendingUp,
  Video,
  Wand2,
  Zap,
  Flame,
  Heart,
  Share2,
  Bookmark,
  ChevronsRight,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  ChevronUp,
  ArrowLeft as LucideArrowLeft,
  Check,
  PlusCircle,
  Calendar,
  Plus,
  Ghost,
  X,
  Radar,
  Monitor,
  RefreshCw,
  LayoutDashboard,
} from 'lucide-vue-next'

/** 矩阵卡片用 Lucide 默认图标（与 Element 的 TrendCharts 角色一致） */
const MATRIX_LUCIDE_FALLBACK = TrendingUp

const router = useRouter()
const route = useRoute()
const { openRechargeModal } = useRechargeModal()
const { getUserInfo } = useAuth()
const projectId = computed(() => route.params.id as string)

const loginUserInfo = ref<{
  nickname?: string
  avatar?: string
  level?: string
  level_code?: string
  level_name?: string
  partner_status?: string
  partnerStatus?: string
  levelInfo?: { code?: string; name?: string }
  vip_expire_date?: string
} | null>(null)
function loadLoginUserInfo() {
  loginUserInfo.value = getUserInfo() as typeof loginUserInfo.value
}
function resolveLevelCode(): string {
  return String(
    loginUserInfo.value?.level_code
      ?? loginUserInfo.value?.levelInfo?.code
      ?? loginUserInfo.value?.level
      ?? 'normal',
  ).toLowerCase()
}

function resolveLevelName(code: string): string {
  const map: Record<string, string> = {
    normal: '普通用户',
    vip: '黄金会员',
    svip: '铂金/钻石会员',
    max: '旗舰/至尊版',
  }
  return String(
    loginUserInfo.value?.level_name
      ?? loginUserInfo.value?.partner_status
      ?? loginUserInfo.value?.partnerStatus
      ?? loginUserInfo.value?.levelInfo?.name
      ?? map[code]
      ?? '普通用户',
  )
}

function isVipExpired(expireDate?: string): boolean {
  if (!expireDate) return false
  try {
    const exp = new Date(expireDate)
    if (Number.isNaN(exp.getTime())) return false
    return exp.getTime() < Date.now()
  } catch {
    return false
  }
}

const levelBadgeClass = computed(() => {
  const code = resolveLevelCode()
  if (code === 'svip' || code === 'max') return 'compute-level-svip'
  if (code === 'vip') return 'compute-level-vip'
  return ''
})

const isVipExpiredState = computed(() => isVipExpired(loginUserInfo.value?.vip_expire_date))
const levelBadgeText = computed(() =>
  isVipExpiredState.value ? '会员到期' : resolveLevelName(resolveLevelCode())
)

interface AgentItem {
  id: number
  name: string
  agent_type?: string
  icon?: object
}
const selectedAgent = ref<AgentItem | null>(null)
/** 空对话页红框区：当前选中工作流/指令的副标题（接口 subtitle，对应卡片 desc） */
const agentGreetingSubtitle = ref('')

function applyAgentSubtitleFromMatrixName(name?: string) {
  const n = String(name ?? '').trim()
  if (!n) {
    agentGreetingSubtitle.value = ''
    return
  }
  const w = matrixWorkflows.value.find((x) => x.title === n)
  const t = matrixOthers.value.find((x) => x.title === n)
  agentGreetingSubtitle.value = String(w?.desc ?? t?.desc ?? '').trim()
}

/** 当前会话的 model_type（来自 conversations 列表/详情） */
const currentConversationModelType = ref<number | undefined>(undefined)

/** 蹭热点 view 数据：全网实时热点榜，优先从 API 拉取 */
const trendsList = ref<{ id: number | string; rank: number; title: string; url?: string; heat: string; hot?: boolean }[]>([])
const trendsLoading = ref(false)
const TRENDS_FALLBACK: typeof trendsList.value = [
  { id: 1, rank: 1, title: '美联储宣布维持利率不变', url: 'https://example.com/1', heat: '1207w', hot: true },
  { id: 2, rank: 2, title: '手机为什么会涨价', url: 'https://example.com/2', heat: '1188w', hot: true },
  { id: 3, rank: 3, title: '春季文旅市场暖意正浓', url: 'https://example.com/3', heat: '1161w', hot: false },
  { id: 4, rank: 4, title: '网友是懂如何拍太阳的', url: 'https://example.com/4', heat: '1123w', hot: false },
  { id: 5, rank: 5, title: '国产大模型应用落地加速', url: 'https://example.com/5', heat: '1098w', hot: false },
  { id: 6, rank: 6, title: '清明小长假出行预订创新高', url: 'https://example.com/6', heat: '1056w', hot: false },
  { id: 7, rank: 7, title: '新能源汽车价格战趋缓', url: 'https://example.com/7', heat: '1022w', hot: false },
  { id: 8, rank: 8, title: 'Citywalk 城市漫步又上热搜', url: 'https://example.com/8', heat: '991w', hot: false },
  { id: 9, rank: 9, title: '短剧出海成内容新赛道', url: 'https://example.com/9', heat: '964w', hot: false },
  { id: 10, rank: 10, title: '年轻人开始流行「反向消费」', url: 'https://example.com/10', heat: '938w', hot: false },
  { id: 11, rank: 11, title: 'AI 办公助手渗透率持续提升', url: 'https://example.com/11', heat: '905w', hot: false },
  { id: 12, rank: 12, title: '露营装备租赁订单翻倍', url: 'https://example.com/12', heat: '872w', hot: false },
  { id: 13, rank: 13, title: '老字号联名潮玩引排队', url: 'https://example.com/13', heat: '841w', hot: false },
  { id: 14, rank: 14, title: '低空经济试点城市扩容', url: 'https://example.com/14', heat: '816w', hot: false },
  { id: 15, rank: 15, title: '预制菜团餐标准征求意见', url: 'https://example.com/15', heat: '789w', hot: false },
  { id: 16, rank: 16, title: '独立游戏工作室获融资潮', url: 'https://example.com/16', heat: '754w', hot: false },
  { id: 17, rank: 17, title: '银发族短视频学习成趋势', url: 'https://example.com/17', heat: '721w', hot: false },
  { id: 18, rank: 18, title: '跨境直播带货合规提醒', url: 'https://example.com/18', heat: '698w', hot: false },
  { id: 19, rank: 19, title: '城市夜经济街区改造清单发布', url: 'https://example.com/19', heat: '665w', hot: false },
  { id: 20, rank: 20, title: '职场人「午休充电」话题走红', url: 'https://example.com/20', heat: '632w', hot: false },
]
function formatHotValue(hot: string): string {
  const n = parseInt(hot, 10)
  if (Number.isNaN(n)) return hot || '—'
  if (n >= 10000) return Math.round(n / 10000) + 'w'
  return String(n)
}

async function fetchTrendsList() {
  trendsLoading.value = true
  trendsList.value = []
  try {
    const timeout = new Promise<never>((_, reject) =>
      setTimeout(() => reject(new Error('timeout')), 8000)
    )
    const res = (await Promise.race([getTrendsList(), timeout])) as unknown
    let raw: unknown[] = []
    if (Array.isArray(res)) {
      raw = res
    } else if (res && typeof res === 'object') {
      const o = res as { data?: unknown; list?: unknown[] }
      if (Array.isArray(o.data)) raw = o.data
      else if (Array.isArray(o.list)) raw = o.list
      else if (o.data && typeof o.data === 'object' && Array.isArray((o.data as { list?: unknown[] }).list)) {
        raw = (o.data as { list: unknown[] }).list
      }
    }
    const items = raw.map((r, i: number) => {
      const row = r as { id?: string; title?: string; url?: string; hot?: string }
      const hotVal = row.hot ?? ''
      const hotNum = parseInt(hotVal, 10)
      return {
        id: row.id ?? String(i + 1),
        rank: i + 1,
        title: row.title ?? '',
        url: row.url,
        heat: formatHotValue(hotVal),
        hot: !Number.isNaN(hotNum) && hotNum >= 1000000,
      }
    })
    trendsList.value = items.length ? items : [...TRENDS_FALLBACK]
  } catch {
    trendsList.value = [...TRENDS_FALLBACK]
  } finally {
    trendsLoading.value = false
  }
}

/** 首屏为 true，避免矩阵区在请求返回前误判为空而闪「暂无指令」 */
const matrixLoading = ref(true)
/** 与 IPConsoleHub 中 WORKSPACE_HUB_ENTRY_LOADING_KEY 一致：仅点击矩阵「进入排产工作区」后显示 */
const WORKSPACE_HUB_ENTRY_LOADING_KEY = 'sf_workspace_hub_entry_loading'

function readHubEntryLoadingFlag(): boolean {
  if (typeof sessionStorage === 'undefined') return false
  try {
    return sessionStorage.getItem(WORKSPACE_HUB_ENTRY_LOADING_KEY) === '1'
  } catch {
    return false
  }
}

/** 全屏加载：仅由 IP 矩阵黑按钮跳转时置位 session，其它进入工作台不展示 */
const workspaceInitialLoading = ref(readHubEntryLoadingFlag())

const matrixPal = { blue: '#475569', purple: '#6366F1', green: '#10B981', cyan: '#0EA5E9', amber: '#D97706', rose: '#F43F5E' }
const MATRIX_WORKFLOW_COLORS = ['#3B82F6', '#FF6B35', '#8B5CF6', '#10B981', '#475569', '#0EA5E9']
const matrixWorkflows = ref<{ id: number | string; title: string; desc: string; icon: Component; color?: string; agent_type_name?: string; agent_id?: number }[]>([])

/** 专业指令扩展库 Tab：从后台 sys_dict id=3（Agent 类型）动态加载 */
const AGENT_TYPE_DICT_ID = 3
const agentTypeOptions = ref<{ label: string; value: string }[]>([])
const matrixExtensionTabs = computed(() => ['全部', ...agentTypeOptions.value.map((o) => o.label)])
const matrixExtensionActiveTab = ref<string>('全部')

const MATRIX_TAG_COLOR_SETS = [
  { bg: '#eff6ff', text: '#3b82f6' },
  { bg: '#f5f3ff', text: '#8b5cf6' },
  { bg: '#ecfdf5', text: '#10b981' },
  { bg: '#fff1f2', text: '#f43f5e' },
  { bg: '#fefce8', text: '#ca8a04' },
] as const

type MatrixOtherItem = {
  id: number | string
  title: string
  cat: string
  desc: string
  icon: Component
  color: string
  agent_type?: string
  agent_type_name?: string
  agent_id?: number
  tags: string[]
}
const matrixOthers = ref<MatrixOtherItem[]>([])

/** 加载 Agent 类型字典项，供扩展库 Tab 筛选使用 */
async function loadAgentTypeOptions() {
  try {
    const res = await getDictItems(AGENT_TYPE_DICT_ID, { enabled_only: true })
    agentTypeOptions.value = parseDictItemsToOptions(res)
  } catch {
    agentTypeOptions.value = []
  }
}

function inferCommandTags(c: QuickEntryCommand, cat: string): string[] {
  const raw = (c as { tags?: unknown }).tags
  if (Array.isArray(raw) && raw.length) {
    return raw.map((t) => String(t).trim()).filter(Boolean).slice(0, 5)
  }
  const labels = (c as { labels?: string }).labels
  if (typeof labels === 'string' && labels.trim()) {
    return labels.split(/[,，]/).map((s) => s.trim()).filter(Boolean).slice(0, 5)
  }
  const agentTag = (c as { agent_type_name?: string }).agent_type_name
  const parts = [cat, agentTag, 'SourceFire'].filter((x) => x && String(x).trim()) as string[]
  const out: string[] = []
  for (const p of parts) {
    if (!out.includes(p)) out.push(p)
    if (out.length >= 3) break
  }
  while (out.length < 3) out.push(['高效产出', '智能辅助', '一键调用'][out.length] ?? '扩展')
  return out.slice(0, 3)
}

function matrixTagStyle(idx: number, cardIdx: number) {
  const colorSet = MATRIX_TAG_COLOR_SETS[(idx + cardIdx) % MATRIX_TAG_COLOR_SETS.length]
  return { background: colorSet.bg, color: colorSet.text }
}

const filteredMatrixOthers = computed(() => {
  if (matrixExtensionActiveTab.value === '全部') return matrixOthers.value
  const activeLabel = matrixExtensionActiveTab.value
  const matched = agentTypeOptions.value.find((o) => o.label === activeLabel)
  return matrixOthers.value.filter((t) => {
    if (matched) {
      return t.agent_type === matched.value || t.agent_type_name === matched.label
    }
    return t.agent_type_name === activeLabel
  })
})

function workflowCardLightBg(hex: string | undefined): string {
  const h = (hex || '#64748b').replace('#', '')
  if (h.length === 6) return `#${h}15`
  if (h.length === 3) {
    const e = h.split('').map((ch) => ch + ch).join('')
    return `#${e}15`
  }
  return 'rgba(100, 116, 139, 0.09)'
}

/** 后端 icon_class → Lucide（扩展库与未单独配置标题的工作流） */
const MATRIX_ICON_MAP: Record<string, Component> = {
  trend: TrendingUp,
  trendcharts: TrendingUp,
  process: LucideList,
  edit: PenLine,
  editpen: PenLine,
  document: FileText,
  copy: Copy,
  documentcopy: Copy,
  grid: LayoutGrid,
  lightning: Zap,
  list: LucideList,
  magic: Wand2,
  magicstick: Wand2,
  chat: MessageCircle,
  promotion: Megaphone,
  microphone: Mic,
  video: Video,
  check: LucideCircleCheck,
  aim: Crosshair,
  link: Link2,
}
/** 工作流标题 → Lucide（图2：核心自研生产流） */
const WORKFLOW_TITLE_ICON_MAP: Record<string, Component> = {
  账号定位: Crosshair,
  创作文案: PenTool,
  找选题: Search,
  文案仿写: Copy,
  蹭热点: Zap,
  爆款选题: Crosshair,
  人设文案: PenLine,
  涨粉文案: Megaphone,
  引流文案: Link2,
  爆款文案: PenLine,
  爆款仿写: Copy,
  爆款朋友圈: LayoutGrid,
  爆款分析: LucideList,
}
/** 扩展指令标题 → Lucide（图3：专业指令扩展库） */
const COMMAND_TITLE_LUCIDE_MAP: Record<string, Component> = {
  灵魂深度访谈: MessagesSquare,
  爆款标题生成器: Heading,
  黄金3秒开头: Anchor,
  剪辑逻辑大师: Scissors,
  薛辉风格选题: Sparkles,
  爆款文案仿写: Copy,
  要不要告诉她: MessageCircleQuestion,
  违禁词自检: ShieldAlert,
  想法碎片落地: Lightbulb,
  老板有病: Drama,
}
const MATRIX_COLORS = [matrixPal.blue, matrixPal.purple, matrixPal.green, matrixPal.cyan, matrixPal.amber, matrixPal.rose]

function getMatrixIcon(iconClass?: string) {
  if (!iconClass) return MATRIX_LUCIDE_FALLBACK
  const key = String(iconClass).toLowerCase().replace(/\s/g, '-')
  return MATRIX_ICON_MAP[key] ?? MATRIX_LUCIDE_FALLBACK
}

function getWorkflowIcon(title?: string, iconClass?: string) {
  if (title && WORKFLOW_TITLE_ICON_MAP[title]) return WORKFLOW_TITLE_ICON_MAP[title]
  return getMatrixIcon(iconClass)
}

/** 扩展库：优先按标题匹配图3，再按 icon_class */
function getCommandIcon(title?: string, iconClass?: string) {
  const t = (title || '').trim()
  if (t && COMMAND_TITLE_LUCIDE_MAP[t]) return COMMAND_TITLE_LUCIDE_MAP[t]
  return getMatrixIcon(iconClass)
}

function getAgentIconByName(name?: string) {
  if (!name) return MATRIX_LUCIDE_FALLBACK
  const fromWorkflow = matrixWorkflows.value.find((w) => w.title === name)?.icon
  if (fromWorkflow) return fromWorkflow
  const fromOthers = matrixOthers.value.find((t) => t.title === name)?.icon
  if (fromOthers) return fromOthers
  return getWorkflowIcon(name)
}

function normalizeQuickList<T>(res: unknown): T[] {
  if (Array.isArray(res)) return res as T[]
  const raw = res as Record<string, unknown>
  const data = raw?.data as unknown[] | Record<string, unknown> | undefined
  let list: unknown[] = []
  if (Array.isArray(data)) {
    list = data
  } else if (data && typeof data === 'object') {
    const d = data as { list?: unknown[]; entries?: unknown[]; records?: unknown[] }
    list = (Array.isArray(d.entries) ? d.entries : Array.isArray(d.list) ? d.list : Array.isArray(d.records) ? d.records : []) as unknown[]
  }
  if (list.length === 0) {
    list = (raw?.list ?? raw?.records ?? raw?.entries ?? []) as unknown[]
  }
  return (Array.isArray(list) ? list : []) as T[]
}

async function loadMatrixData() {
  matrixLoading.value = true
  try {
    const [categoriesRes, commandsRes] = await Promise.all([
      getQuickEntryCategories(),
      getQuickEntryCommands(),
      loadAgentTypeOptions(),
    ])
    const categories = normalizeQuickList<QuickEntryCategory>(categoriesRes)
    const commands = normalizeQuickList<QuickEntryCommand>(commandsRes)
    matrixWorkflows.value = categories.length
      ? categories.map((c, i) => ({
          id: c.id ?? i + 1,
          title: c.title ?? '',
          desc: (c as { subtitle?: string; instructions?: string }).subtitle
            ?? (c.instructions as string)
            ?? '火源文化旗舰自研引擎',
          icon: markRaw(getWorkflowIcon(c.title as string, c.icon_class as string)),
          color: (c.bg_color as string) ?? MATRIX_WORKFLOW_COLORS[i % MATRIX_WORKFLOW_COLORS.length],
          agent_type_name: (c as { agent_type_name?: string }).agent_type_name,
          agent_id: (c as { agent_id?: number }).agent_id ?? (c.action_value ? Number(c.action_value) : undefined),
        }))
      : []
    matrixOthers.value = commands.length
      ? commands.map((c, i) => {
          const cat =
            (c as { cat?: string; category?: string; tag?: string }).cat
            ?? (c as { category?: string }).category
            ?? (c as { tag?: string }).tag
            ?? '指令'
          return {
            id: c.id ?? i + 6,
            title: c.title ?? '',
            cat,
            desc: c.subtitle ?? '',
            icon: markRaw(getCommandIcon(c.title as string, c.icon_class as string)),
            color: (c.bg_color as string) ?? MATRIX_COLORS[i % MATRIX_COLORS.length],
            agent_type: (c as { agent_type?: string }).agent_type,
            agent_type_name: (c as { agent_type_name?: string }).agent_type_name,
            agent_id: (c as { agent_id?: number }).agent_id ?? (c.action_value ? Number(c.action_value) : undefined),
            tags: inferCommandTags(c, cat),
          }
        })
      : []
  } catch {
    matrixWorkflows.value = []
    matrixOthers.value = []
  } finally {
    matrixLoading.value = false
    applyAgentSubtitleFromMatrixName(selectedAgent.value?.name)
  }
}

/** 点击操盘矩阵卡片后更新 AI 任务，并切换到空对话页面 */
function onMatrixCardClick(item: { title: string; desc?: string; id?: number | string; agent_id?: number; icon?: object }) {
  if (item.title) {
    workflowMatrixUserDismissed.value = false
    if (item.title === '蹭热点') {
      openWorkspaceDrawer('trends')
    }
    const agentId = item.agent_id ?? (typeof item.id === 'number' ? item.id : (typeof item.id === 'string' && !Number.isNaN(Number(item.id)) ? Number(item.id) : undefined))
    selectedAgent.value = {
      id: agentId ?? selectedAgent.value?.id ?? 0,
      name: item.title,
      agent_type: selectedAgent.value?.agent_type,
      icon: item.icon ?? getAgentIconByName(item.title),
    }
    agentGreetingSubtitle.value = String(item.desc ?? '').trim()
    hasUserSelectedFromHistory.value = true
    /* 从矩阵新开一轮对话：必须回到占位会话 id，否则仍停留在历史真实会话上，流式首包不会在左侧插入新条 */
    pendingSidebarHighlightId.value = null
    activeChatId.value = 1
    chatContentMap[1] = defaultContent()
    activeContent.value = reactive({ ...defaultContent() })
    inputText.value = ''
    outputPanelHasContent.value = false
    outputPanelContent.value = ''
    outputPanelReferencedMessageIndex.value = null
  }
}

/** 热点榜卡片「蹭热点」：与矩阵点选「蹭热点」一致进入任务主区，回填标题并关抽屉 */
function onHotTrendRideClick(trend: { title: string }) {
  const matrixItem =
    matrixWorkflows.value.find((w) => w.title === '蹭热点') ?? matrixOthers.value.find((t) => t.title === '蹭热点')
  const title = (trend.title || '').trim()
  if (!matrixItem) {
    if (title) inputText.value = title
    workspaceDrawerVisible.value = false
    void nextTick(() => inputFieldRef.value?.focus())
    return
  }
  workflowMatrixUserDismissed.value = false
  const agentId =
    matrixItem.agent_id ??
    (typeof matrixItem.id === 'number'
      ? matrixItem.id
      : typeof matrixItem.id === 'string' && !Number.isNaN(Number(matrixItem.id))
        ? Number(matrixItem.id)
        : undefined)
  selectedAgent.value = {
    id: agentId ?? selectedAgent.value?.id ?? 0,
    name: matrixItem.title,
    agent_type: selectedAgent.value?.agent_type,
    icon: matrixItem.icon ?? getAgentIconByName(matrixItem.title),
  }
  agentGreetingSubtitle.value = String(matrixItem.desc ?? '').trim()
  hasUserSelectedFromHistory.value = true
  pendingSidebarHighlightId.value = null
  activeChatId.value = 1
  chatContentMap[1] = defaultContent()
  activeContent.value = reactive({ ...defaultContent() })
  inputText.value = title
  outputPanelHasContent.value = false
  outputPanelContent.value = ''
  outputPanelReferencedMessageIndex.value = null
  workspaceDrawerVisible.value = false
  void nextTick(() => inputFieldRef.value?.focus())
}

/** 从 sessionStorage 恢复预选 agent；返回是否需在加载后预置新对话（不立即创建，等 conversations 加载完再 prepend） */
async function initSelectedAgentFromStorage(): Promise<{ shouldPrependNewChat: boolean; newChatTitle?: string }> {
  try {
    const raw = sessionStorage.getItem('ip_workspace_agent')
    if (raw) {
      const pre = JSON.parse(raw) as { id?: number; name?: string; agent_type?: string }
      if (pre.id != null || pre.name) {
        selectedAgent.value = {
          id: pre.id ?? 0,
          name: pre.name ?? '—',
          agent_type: pre.agent_type,
        }
        const shouldNewChat = sessionStorage.getItem('ip_workspace_new_chat')
        if (shouldNewChat) {
          sessionStorage.removeItem('ip_workspace_new_chat')
          const agent = selectedAgent.value
          const title = agent ? agent.name : '新对话'
          return { shouldPrependNewChat: true, newChatTitle: title }
        }
      }
    }
  } catch (_) {}
  return { shouldPrependNewChat: false }
}

type ContentMessage = { role: 'user' | 'assistant'; content: string }

const chatContentMap: Record<number | string, { aiInsight: string; outputContent: string; structureAnalysis: string[]; inputText: string; messages?: ContentMessage[] }> = {
  1: {
    aiInsight: '当前育儿领域"松弛感"话题热度飙升 240%，建议将您的"深夜辅导"灵感结合反向教育角度重构。',
    outputContent: "孩子说妈妈做的饭有'太阳的味道'，那一刻心都化了。这种治愈系文案适合做情感共鸣类笔记，建议用温暖滤镜和慢节奏剪辑。",
    structureAnalysis: ['原文[日常做饭] -> [太阳的味道意象]', '原文[孩子评价] -> [情感升华点]'],
    inputText: "孩子说妈妈做的饭有'太阳的味道'，那一刻心都化了",
  },
  2: {
    aiInsight: '"反向育儿"话题近期热度持续走高，建议结合您的深夜辅导经历做反差对比。',
    outputContent: '关于反向育儿，核心是放下焦虑、给孩子试错空间。很多家长越管越累，不如试试"懒"一点，让孩子自己承担后果。',
    structureAnalysis: ['原文[传统鸡娃] -> [反向育儿人设]', '原文[焦虑管控] -> [放手试错]'],
    inputText: '关于反向育儿的深度探讨',
  },
  3: {
    aiInsight: '深夜辅导类内容容易引发家长共鸣，建议突出真实感和幽默吐槽。',
    outputContent: '深夜辅导作业，我的血压在和闹钟玩命赛跑。每次看到孩子磨蹭到11点，我都怀疑人生。但说实话，吼完又后悔，当妈太难了。',
    structureAnalysis: ['原文[辅导场景] -> [血压赛跑梗]', '原文[情绪爆发] -> [后悔共鸣]'],
    inputText: '深夜辅导血压飙升指南',
  },
  4: {
    aiInsight: '私房创业+早餐赛道有稳定受众，建议突出差异化卖点。',
    outputContent: '小学生早餐私房创业，核心是营养+省时。我做的「一周早餐计划」让很多妈妈省心，孩子爱吃、家长省事，复购率很高。',
    structureAnalysis: ['原文[创业项目] -> [早餐私房定位]', '原文[产品卖点] -> [一周计划]'],
    inputText: '小学生早餐私房创业方案',
  },
  5: {
    aiInsight: '新中式+药膳结合是当前食品赛道热点，建议强调健康与传统文化。',
    outputContent: '我是河南新乡的顶妈，专注给小学生做早餐的私房主理人。这些年我研发了一款「新中式药膳馒头」，把传统馒头和药食同源的理念结合，做成了孩子们爱吃的营养早餐。很多妈妈问我怎么坚持下来的，其实就一句话：用心做，孩子能感受到。',
    structureAnalysis: ['原文[内蒙身份] -> [河南新乡人设]', '原文[蒸面包] -> [新中式药膳馒头]'],
    inputText: '新中式药膳馒头产品介绍',
  },
  6: {
    aiInsight: '育儿博主幕后揭秘类内容容易获得高赞，建议真实呈现一地鸡毛。',
    outputContent: '育儿博主的真实一天：镜头前岁月静好，镜头后一地鸡毛。早上5点起来拍素材，孩子不配合重拍十遍，下午剪片到崩溃。但看到评论区说"太真实了"，又觉得值了。',
    structureAnalysis: ['原文[博主人设] -> [幕后揭秘]', '原文[完美呈现] -> [一地鸡毛反差]'],
    inputText: '育儿博主运营策略分析',
  },
}

const defaultContent = (): {
  aiInsight: string
  outputContent: string
  structureAnalysis: string[]
  inputText: string
  messages: ContentMessage[]
} => ({
  aiInsight: '输入您的灵感，AI 将为您生成策略洞察与仿写建议。',
  outputContent: '',
  structureAnalysis: [] as string[],
  inputText: '',
  messages: [],
})

const activeChatId = ref<number | string>(1)
const chatHistory = ref<
  { id: number | string; title: string; date: string; agent_name?: string; agent_id?: number; time_hint?: string }[]
>([])
const conversationsLoading = ref(false)
const conversationPageNum = ref(1)
/** 服务端返回的总条数；为 0 表示未返回或未提供，需结合「本页是否满页」判断是否还有下一页 */
const conversationTotal = ref(0)
const conversationsLoadingMore = ref(false)
/** 已确认没有更多会话（短页、空追加或已凑满 total） */
const conversationListExhausted = ref(false)
const hasMoreConversations = computed(() => {
  if (conversationListExhausted.value) return false
  const n = chatHistory.value.length
  const t = conversationTotal.value
  if (t > 0 && n >= t) return false
  return true
})

/** 与侧栏「暂无历史记录」一致：无会话且已结束首屏加载 */
const isSidebarHistoryEmpty = computed(
  () => chatHistory.value.length === 0 && !conversationsLoading.value,
)

const historyOpenMenuId = ref<number | string | null>(null)
const deleteConfirmOpen = ref(false)
const deleteTargetChat = ref<{ id: number | string; title: string } | null>(null)
/** 用户是否已从左侧创作记录中点击选中某条对话（选中后隐藏自研核心工作流，显示对话区） */
const hasUserSelectedFromHistory = ref(false)
/** 用户在内嵌工作流页再次点击「收回工作流」时收起矩阵，回到对话区布局 */
const workflowMatrixUserDismissed = ref(false)
/** 新会话首包返回时高亮左侧新插入项（不改 activeChatId，避免 watch 打断流式中间态） */
const pendingSidebarHighlightId = ref<number | string | null>(null)
function selectConversation(chat: { id: number | string; agent_name?: string; agent_id?: number }) {
  workflowMatrixUserDismissed.value = false
  isSwitchingConversation.value = true
  activeChatId.value = chat.id
  hasUserSelectedFromHistory.value = true
  if (chat.agent_name || chat.agent_id != null) {
    selectedAgent.value = {
      id: chat.agent_id ?? selectedAgent.value?.id ?? 0,
      name: chat.agent_name ?? selectedAgent.value?.name ?? '',
      agent_type: selectedAgent.value?.agent_type,
      icon: getAgentIconByName(chat.agent_name ?? selectedAgent.value?.name ?? ''),
    }
    applyAgentSubtitleFromMatrixName(chat.agent_name ?? selectedAgent.value?.name)
  }
}

/** 头部显示的 AI 任务名称：优先 selectedAgent，其次当前选中对话的 agent_name */
const displayAgentName = computed(() => {
  if (selectedAgent.value?.name) return selectedAgent.value.name
  const chat = chatHistory.value.find((c) => c.id === activeChatId.value)
  return chat?.agent_name ?? ''
})
const displayAgentIcon = computed(() => selectedAgent.value?.icon ?? getAgentIconByName(displayAgentName.value))
const historyDeleteMenuPosition = ref({ top: 0, right: 0 })
function toggleHistoryMenu(id: number | string, ev?: MouseEvent) {
  if (historyOpenMenuId.value === id) {
    historyOpenMenuId.value = null
    return
  }
  if (ev?.currentTarget instanceof HTMLElement) {
    const rect = ev.currentTarget.getBoundingClientRect()
    historyDeleteMenuPosition.value = { top: rect.bottom + 4, right: window.innerWidth - rect.right }
  }
  historyOpenMenuId.value = id
}

/** 根据 agent_name 生成确定性随机色，用于标签背景 */
const AGENT_TAG_COLORS = ['#3B82F6', '#10B981', '#F59E0B', '#EF4444', '#8B5CF6', '#EC4899', '#06B6D4', '#84CC16', '#F97316', '#6366F1']
function getAgentTagColor(agentName?: string): string {
  if (!agentName) return '#94a3b8'
  let h = 0
  for (let i = 0; i < agentName.length; i++) h = (h << 5) - h + agentName.charCodeAt(i)
  return AGENT_TAG_COLORS[Math.abs(h) % AGENT_TAG_COLORS.length] ?? '#94a3b8'
}
function closeHistoryMenu() {
  historyOpenMenuId.value = null
}

const chatHistoryScrollRef = ref<HTMLElement | null>(null)
let chatHistoryScrollLoadingGate = false
/** 历史列表滚到底附近时自动加载下一页（与「加载更多」按钮一致） */
function onChatHistoryScroll() {
  if (!hasMoreConversations.value || conversationsLoadingMore.value || conversationsLoading.value) return
  const el = chatHistoryScrollRef.value
  if (!el || chatHistoryScrollLoadingGate) return
  const { scrollTop, clientHeight, scrollHeight } = el
  if (scrollHeight - scrollTop - clientHeight > 100) return
  chatHistoryScrollLoadingGate = true
  void loadConversations(true).finally(() => {
    chatHistoryScrollLoadingGate = false
  })
}

const inputText = ref('')
const inputFieldRef = ref<HTMLTextAreaElement | null>(null)

function resizeInputField() {
  nextTick(() => {
    const el = inputFieldRef.value
    if (!el) return
    el.style.height = 'auto'
    const h = Math.max(44, Math.min(el.scrollHeight, 120))
    el.style.height = h + 'px'
  })
}

watch(inputText, () => resizeInputField())

/** 底部快捷工具：提取文案 / 违禁词 / BGM */
type QuickToolModal = null | 'extractor' | 'violation' | 'bgm'
const quickToolModal = ref<QuickToolModal>(null)
const quickToolLoading = ref(false)
const extractTargetUrl = ref('')
const extractResultContent = ref('')
const violationCheckText = ref('')
const violationCheckResult = ref(false)
const bgmTargetUrl = ref('')
const bgmResult = ref<{ name: string; author: string } | null>(null)

const quickToolTitles: Record<Exclude<QuickToolModal, null>, string> = {
  extractor: '像素级视频文案提取',
  violation: '专业词库自检引擎',
  bgm: 'AI 音频指纹识别',
}

function pickExtractedCaption(data: unknown): string {
  if (data == null) return ''
  if (typeof data === 'string') return data.trim()
  if (typeof data === 'object') {
    const o = data as Record<string, unknown>
    const keys = ['text', 'caption', 'content', 'result', 'copy', 'copywriting', 'data', 'msg', 'message']
    for (const k of keys) {
      const v = o[k]
      if (typeof v === 'string' && v.trim()) return v.trim()
    }
    const nested = o.data
    if (nested != null && typeof nested === 'object') {
      return pickExtractedCaption(nested)
    }
  }
  return ''
}

function openQuickToolModal(type: Exclude<QuickToolModal, null>) {
  quickToolModal.value = type
  quickToolLoading.value = false
  extractResultContent.value = ''
  violationCheckResult.value = false
  bgmResult.value = null
  if (type === 'extractor') {
    extractTargetUrl.value = ''
  } else if (type === 'violation') {
    violationCheckText.value = ''
  } else if (type === 'bgm') {
    bgmTargetUrl.value = ''
  }
}

function closeQuickToolModal() {
  quickToolModal.value = null
}


async function runQuickToolAction() {
  const m = quickToolModal.value
  if (!m) return
  if (m === 'extractor') {
    const url = extractTargetUrl.value.trim()
    if (!url) {
      ElMessage.warning('请粘贴短视频分享链接')
      return
    }
    quickToolLoading.value = true
    try {
      const data = await extractDouyinCaption(url)
      const text = pickExtractedCaption(data)
      if (!text) {
        ElMessage.warning('未解析到文案内容')
        return
      }
      extractResultContent.value = text
    } catch {
      /* ElMessage 由 request 拦截器处理 */
    } finally {
      quickToolLoading.value = false
    }
    return
  }
  if (m === 'violation') {
    if (!violationCheckText.value.trim()) {
      ElMessage.warning('请粘贴需要检测的文案')
      return
    }
    quickToolLoading.value = true
    window.setTimeout(() => {
      quickToolLoading.value = false
      violationCheckResult.value = true
    }, 800)
    return
  }
  if (m === 'bgm') {
    if (!bgmTargetUrl.value.trim()) {
      ElMessage.warning('请粘贴视频链接')
      return
    }
    quickToolLoading.value = true
    window.setTimeout(() => {
      quickToolLoading.value = false
      bgmResult.value = { name: 'Deep Thought (Hacker Mix)', author: 'SourceFire Studio' }
    }, 800)
  }
}

async function adoptExtractedCaptionToInput() {
  const text = extractResultContent.value.trim()
  if (!text) return
  try {
    await navigator.clipboard.writeText(text)
    ElMessage.success('复制成功')
  } catch {
    ElMessage.success('已填入创作框')
  }
  inputText.value = text
  closeQuickToolModal()
  nextTick(() => resizeInputField())
}

function copyBgmToInput() {
  if (!bgmResult.value) return
  const name = `${bgmResult.value.name} - ${bgmResult.value.author}`
  inputText.value = `[参考背景音乐: ${name}] ${inputText.value}`.trim()
  closeQuickToolModal()
  nextTick(() => resizeInputField())
}

const violationHighlightedHtml = computed(() => {
  const words = ['赚钱', '第一', '最', '绝对']
  let text = violationCheckText.value || '暂无输入内容'
  for (const w of words) {
    const reg = new RegExp(w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'), 'g')
    text = text.replace(reg, `<span class="quick-tool-danger-word">${w}</span>`)
  }
  return text
})

const violationFoundCount = computed(() => {
  const words = ['赚钱', '第一', '最', '绝对']
  const t = violationCheckText.value
  return words.filter((w) => t.includes(w)).length
})

const activeContent = ref(reactive(defaultContent()))
/** 流式输出时累积的内容，用于实时展示 */
const streamingContent = ref('')
/** 生成中时保留的用户输入，用于展示（因 inputText 已清空） */
const generatingUserInput = ref('')

const isSwitchingConversation = ref(false)

/** 可拖拽分屏：左侧历史栏宽度 */
const leftPanelWidth = ref(280)

/** 右侧能力抽屉：文案精炼 / 灵感碎片 / 蹭热点 / 对标监控 / 排产看板 */
type WorkspaceDrawerTab = 'refine' | 'inspiration' | 'trends' | 'monitor' | 'pipeline'
const workspaceDrawerVisible = ref(false)
const workspaceDrawerTab = ref<WorkspaceDrawerTab>('refine')

const workspaceDrawerWidth = computed(() => {
  if (workspaceDrawerTab.value === 'monitor') return '1120px'
  if (workspaceDrawerTab.value === 'pipeline') return '1180px'
  return '440px'
})

const workspaceDrawerTitle = computed(() => {
  if (workspaceDrawerTab.value === 'refine') return '文案精炼'
  if (workspaceDrawerTab.value === 'inspiration') return '灵感碎片'
  if (workspaceDrawerTab.value === 'monitor') return '同行对标情报中心'
  if (workspaceDrawerTab.value === 'pipeline') return '排产中枢'
  return '蹭热点'
})

/** 无障碍标题：蹭热点 / 灵感双态与顶栏文案一致 */
const workspaceDrawerAriaTitle = computed(() => {
  if (workspaceDrawerTab.value === 'trends') return '全网实时热点榜'
  if (workspaceDrawerTab.value === 'monitor') return '同行对标情报中心'
  if (workspaceDrawerTab.value === 'pipeline') return '排产中枢 (Production Control)'
  if (workspaceDrawerTab.value === 'inspiration') {
    return inspirationCaptureMode.value ? '灵感捕捉舱' : '灵感库管理'
  }
  return workspaceDrawerTitle.value
})

/** 同行对标情报中心：对接 /projects/{id}/benchmark-accounts */
type MonitorAccountRow = {
  id: number
  name: string
  fans: string
  followingShort: string
  favoritedShort: string
  avatar: string
  followerCount: number
  followingCount: number
  totalFavorited: number
  /** 跳转抖音：优先 share_url，无则用 profile_url */
  douyinOpenUrl: string
}

/** 对标账号列表接口中的粉丝/关注/获赞展示（与接口数值一致，0 显示为 0） */
function formatFollowerShort(n: number): string {
  if (n == null || !Number.isFinite(n)) return '—'
  if (n === 0) return '0'
  if (n < 0) return '—'
  if (n >= 1e8) return `${(n / 1e8).toFixed(n >= 1e9 ? 1 : 2).replace(/\.?0+$/, '')}亿`
  if (n >= 1e4) return `${(n / 1e4).toFixed(n >= 1e6 ? 1 : 2).replace(/\.?0+$/, '')}万`
  return String(Math.round(n))
}

function mapBenchmarkToRow(a: BenchmarkAccountRecord): MonitorAccountRow {
  return {
    id: a.id,
    name: a.nickname,
    avatar: a.avatar,
    followerCount: a.follower_count,
    followingCount: a.following_count,
    totalFavorited: a.total_favorited,
    fans: formatFollowerShort(a.follower_count),
    followingShort: formatFollowerShort(a.following_count),
    favoritedShort: formatFollowerShort(a.total_favorited),
    douyinOpenUrl: (() => {
      const s = (a.share_url ?? '').trim()
      if (s) return s
      return (a.profile_url ?? '').trim()
    })(),
  }
}

/** 视频卡片底部：点赞 / 评论 / 分享数字展示 */
function formatMonitorVideoCount(n: number): string {
  if (n == null || !Number.isFinite(n) || n <= 0) return '0'
  if (n >= 100000000) return `${(n / 100000000).toFixed(1).replace(/\.0$/, '')}亿`
  if (n >= 10000) return `${(n / 10000).toFixed(1).replace(/\.0$/, '')}万`
  if (n >= 1000) return `${(n / 1000).toFixed(1).replace(/\.0$/, '')}k`
  return String(Math.round(n))
}

function openBenchmarkDouyinProfile() {
  const row = activeMonitorProfile.value
  const url = row?.douyinOpenUrl?.trim()
  if (!url) {
    ElMessage.warning('暂无抖音主页或分享链接')
    return
  }
  const href = /^https?:\/\//i.test(url) ? url : `https://${url}`
  window.open(href, '_blank', 'noopener,noreferrer')
}

const monitorAccountRows = ref<MonitorAccountRow[]>([])
const activeMonitorAccountId = ref<number | null>(null)
const monitorListLoading = ref(false)
const monitorAddSubmitting = ref(false)
const monitorProfileRefreshing = ref(false)
const newMonitorLink = ref('')

const monitorVideos = ref<BenchmarkVideoItem[]>([])
const monitorVideosLoading = ref(false)
const monitorVideoCursor = ref(0)
const monitorVideosHasMore = ref(false)

const activeMonitorProfile = computed(() => {
  const id = activeMonitorAccountId.value
  if (id == null) return null
  return monitorAccountRows.value.find((r) => r.id === id) ?? null
})

/** 右侧详情区：已选中列表中的账号时才展示真实资料与作品 */
const monitorMainDetailReady = computed(
  () => activeMonitorAccountId.value != null && activeMonitorProfile.value != null,
)

async function onRefreshBenchmarkProfile() {
  const pid = projectId.value
  const row = activeMonitorProfile.value
  if (!pid || !row || monitorProfileRefreshing.value) return
  monitorProfileRefreshing.value = true
  try {
    await refreshBenchmarkAccountProfile(pid, row.id)
    ElMessage.success('已刷新资料')
    await loadMonitorAccounts()
  } catch {
    /* 错误由 request 拦截器提示 */
  } finally {
    monitorProfileRefreshing.value = false
  }
}

async function loadMonitorAccounts(opts?: { selectNewest?: boolean }) {
  const pid = projectId.value
  if (!pid) {
    monitorAccountRows.value = []
    activeMonitorAccountId.value = null
    return
  }
  monitorListLoading.value = true
  try {
    const list = await listBenchmarkAccounts(pid)
    const sorted = [...list].sort((a, b) => Number(b.id) - Number(a.id))
    monitorAccountRows.value = sorted.map(mapBenchmarkToRow)
    if (!monitorAccountRows.value.length) {
      activeMonitorAccountId.value = null
    } else if (opts?.selectNewest) {
      const newest = monitorAccountRows.value[0]
      if (newest) activeMonitorAccountId.value = newest.id
    } else if (
      activeMonitorAccountId.value == null
      || !monitorAccountRows.value.some((r) => r.id === activeMonitorAccountId.value)
    ) {
      const first = monitorAccountRows.value[0]
      if (first) activeMonitorAccountId.value = first.id
    }
  } catch {
    monitorAccountRows.value = []
    activeMonitorAccountId.value = null
    monitorVideos.value = []
    monitorVideoCursor.value = 0
    monitorVideosHasMore.value = false
  } finally {
    monitorListLoading.value = false
  }
  if (activeMonitorAccountId.value != null) {
    await loadMonitorVideos(true)
  }
}

function selectMonitorAccount(id: number) {
  activeMonitorAccountId.value = id
  void loadMonitorVideos(true)
}

async function loadMonitorVideos(reset: boolean) {
  const pid = projectId.value
  const aid = activeMonitorAccountId.value
  if (!pid || aid == null) {
    if (reset) {
      monitorVideos.value = []
      monitorVideoCursor.value = 0
      monitorVideosHasMore.value = false
    }
    return
  }
  if (reset) {
    monitorVideos.value = []
    monitorVideoCursor.value = 0
    monitorVideosHasMore.value = false
  }
  monitorVideosLoading.value = true
  try {
    const page = await listBenchmarkAccountVideos(pid, aid, {
      max_cursor: reset ? 0 : monitorVideoCursor.value,
      count: 20,
    })
    const items = page.items ?? []
    monitorVideos.value = reset ? items : [...monitorVideos.value, ...items]
    monitorVideoCursor.value = page.next_cursor ?? 0
    monitorVideosHasMore.value = !!page.has_more
  } catch {
    if (reset) {
      monitorVideos.value = []
      monitorVideoCursor.value = 0
      monitorVideosHasMore.value = false
    }
  } finally {
    monitorVideosLoading.value = false
  }
}

watch(projectId, () => {
  monitorAccountRows.value = []
  activeMonitorAccountId.value = null
  monitorVideos.value = []
  monitorVideoCursor.value = 0
  monitorVideosHasMore.value = false
})

async function confirmMonitorAdd() {
  const v = newMonitorLink.value.trim()
  if (!v) return
  const pid = projectId.value
  if (!pid) {
    ElMessage.warning('当前页面缺少项目信息，无法添加对标账号')
    return
  }
  if (monitorAddSubmitting.value) return
  monitorAddSubmitting.value = true
  try {
    await addBenchmarkAccount(pid, v)
    ElMessage.success('已添加对标账号')
    newMonitorLink.value = ''
    await loadMonitorAccounts({ selectNewest: true })
  } catch {
    /* 错误提示由 request 拦截器统一处理 */
  } finally {
    monitorAddSubmitting.value = false
  }
}

async function onRemoveBenchmarkAccount(row: MonitorAccountRow) {
  try {
    await ElMessageBox.confirm('确定取消监控该对标账号？将从当前项目中移除。', '取消监控', {
      type: 'warning',
      confirmButtonText: '确定',
      cancelButtonText: '取消',
    })
  } catch {
    return
  }
  const pid = projectId.value
  if (!pid) return
  try {
    await deleteBenchmarkAccount(pid, row.id)
    ElMessage.success('已取消监控')
    await loadMonitorAccounts()
  } catch {
    /* 拦截器已提示 */
  }
}

function copyMonitorVideoDesc(video: BenchmarkVideoItem) {
  const text = (video.desc ?? '').trim()
  if (!text) {
    ElMessage.warning('暂无可复制文案')
    return
  }
  void navigator.clipboard.writeText(text).then(
    () => ElMessage.success('已复制文案'),
    () => ElMessage.error('复制失败，请手动选择复制'),
  )
}

function showMonitorDeepReport() {
  ElMessage.info('IP 深度诊断报告生成中（演示）')
}

function extractMonitorToRefine(video: BenchmarkVideoItem) {
  const desc = (video.desc ?? '').trim() || '（暂无描述）'
  outputPanelContent.value =
    `【对标作品文案 · 拆解】\n\n作品 ID：${video.aweme_id}\n\n[待重构文本]\n${desc}`
  outputPanelHasContent.value = true
  outputPanelReferencedMessageIndex.value = null
  openWorkspaceDrawer('refine')
}

function closeWorkspaceDrawer(closeFromSlot?: () => void) {
  if (typeof closeFromSlot === 'function') closeFromSlot()
  else workspaceDrawerVisible.value = false
}

function openWorkspaceDrawer(tab: WorkspaceDrawerTab) {
  workspaceDrawerTab.value = tab
  workspaceDrawerVisible.value = true
  if (tab === 'inspiration') {
    inspirationCaptureMode.value = false
    newInspirationText.value = ''
    loadInspirations()
  }
  if (tab === 'trends') {
    fetchTrendsList()
  }
  if (tab === 'monitor') {
    newMonitorLink.value = ''
    void loadMonitorAccounts()
  }
}

/** 顶栏「排产看板」：右侧大抽屉排产中枢 */
function openProductionBoard() {
  openWorkspaceDrawer('pipeline')
}

const groupedHistory = computed(() => {
  const acc: Record<string, typeof chatHistory.value> = {}
  chatHistory.value.forEach((chat) => {
    const d = chat.date ?? ''
    if (!acc[d]) acc[d] = []
    acc[d].push(chat)
  })
  return acc
})

/** 用于展示的消息列表（含生成中时追加的当前输入及流式输出） */
const displayMessages = computed(() => {
  const base = getDisplayMessages(activeContent.value)
  const userInput = generatingUserInput.value || inputText.value.trim()
  if (generateLoading.value && userInput) {
    const lastMsg = base[base.length - 1]
    const alreadyHasUser = lastMsg?.role === 'user' && lastMsg?.content === userInput
    const withUser = alreadyHasUser ? base : [...base, { role: 'user' as const, content: userInput }]
    if (streamingContent.value) {
      return [...withUser, { role: 'assistant' as const, content: streamingContent.value }]
    }
    return withUser
  }
  return base
})

/** 主区域无内容且用户未选中对话时，内嵌显示操盘大屏；用户点击创作记录后隐藏工作流、显示对话区 */
const showMatrixInline = computed(
  () =>
    !workflowMatrixUserDismissed.value &&
    !hasUserSelectedFromHistory.value &&
    !displayMessages.value.length &&
    !(generateLoading.value && generatingUserInput.value),
)

watch(projectId, async (newPid) => {
  hasUserSelectedFromHistory.value = false
  workflowMatrixUserDismissed.value = false
  if (newPid) {
    try {
      const switched = await switchProject(newPid)
      applyWorkspaceProjectFromApi(switched as unknown)
    } catch (_) {
      await loadActiveProjectKeywords()
    }
  } else {
    await loadActiveProjectKeywords()
  }
  applyHubProjectSnapshot(newPid || null)
  loadConversations()
  loadInspirations()
})

const coinBalance = ref<number | null>(null)
const displayCoinBalance = useCountUp(coinBalance, { duration: 900 })

type TaskLog = {
  id: number | string
  type: string
  title: string
  agent: string
  model: string
  amount: number
  remark: string
  time: string
  date: string
  beforeBalance: number | null
  afterBalance: number | null
  status: 'success' | 'failed'
  fullDate: string
}
const computeDetailModalOpen = ref(false)
const taskLogs = ref<TaskLog[]>([])
const taskLogsLoading = ref(false)

function parseRemarkForAgentModel(remark: string): { title: string; agent: string; model: string } {
  let title = 'AI对话消耗'
  let agent = '—'
  let model = '—'
  const agentMatch = remark.match(/智能体[：:]\s*([^,，]+)/)
  const modelMatch = remark.match(/模型[：:]\s*([^,，\s]+)/)
  const dashIdx = remark.indexOf(' - ')
  if (dashIdx > 0) {
    title = remark.slice(0, dashIdx).trim() || title
  }
  if (agentMatch?.[1]) agent = agentMatch[1].trim()
  if (modelMatch?.[1]) model = modelMatch[1].trim()
  return { title, agent, model }
}

function formatTaskTime(createdAt: string): string {
  if (!createdAt) return '—'
  const d = new Date(createdAt)
  const now = new Date()
  const todayStart = new Date(now.getFullYear(), now.getMonth(), now.getDate()).getTime()
  const thatStart = new Date(d.getFullYear(), d.getMonth(), d.getDate()).getTime()
  const diffDays = Math.floor((todayStart - thatStart) / (24 * 60 * 60 * 1000))
  const timeStr = `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`
  if (diffDays === 0) return `今日 ${timeStr}`
  if (diffDays === 1) return `昨日 ${timeStr}`
  return `${d.getFullYear()}.${String(d.getMonth() + 1).padStart(2, '0')}.${String(d.getDate()).padStart(2, '0')} ${timeStr}`
}

function formatTaskNumber(n: number): string {
  return n.toLocaleString()
}

function mapToTaskLog(raw: Record<string, unknown>, index: number): TaskLog | null {
  const action = String(raw.typeName ?? raw.type_name ?? raw.action ?? raw.actionType ?? raw.type ?? raw.operation ?? '—')
  let amount = Number(raw.amount ?? raw.changeAmount ?? raw.change_amount ?? raw.delta ?? 0)
  const beforeB = raw.beforeBalance ?? raw.before_balance
  const afterB = raw.afterBalance ?? raw.after_balance
  const beforeBalance = beforeB != null ? Number(beforeB) : null
  const afterBalance = afterB != null ? Number(afterB) : null
  if (amount === 0 && afterBalance != null && beforeBalance != null) {
    amount = afterBalance - beforeBalance
  }
  if (amount === 0) return null
  const createdAt = (raw.createTime ?? raw.create_time ?? raw.createdAt ?? raw.created_at ?? raw.operateTime ?? raw.date) as string
  const remark = String(raw.remark ?? raw.detail ?? raw.description ?? '') || '—'
  const { title, agent, model } = parseRemarkForAgentModel(remark)
  const isRecharge = action === '充值' || amount > 0
  const displayTitle = isRecharge ? '算力充值' : title
  const displayType = isRecharge ? '充值' : (action === '消耗' ? '消耗' : action)
  const displayAgent = isRecharge ? (remark || '系统发放') : agent
  const displayModel = isRecharge ? '系统发放' : String(raw.model ?? raw.aiModel ?? raw.ai_model ?? model)
  const statusVal = String(raw.status ?? raw.state ?? 'success').toLowerCase()
  const status = statusVal === 'failed' || statusVal === 'fail' ? 'failed' : 'success'
  let fullDate = ''
  if (createdAt) {
    const d = new Date(createdAt)
    fullDate = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')} ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}:${String(d.getSeconds()).padStart(2, '0')}`
  }
  return {
    id: (raw.id ?? raw.recordId ?? index) as number | string,
    type: displayType,
    title: displayTitle,
    agent: displayAgent,
    model: displayModel,
    amount,
    remark,
    time: formatTaskTime(createdAt),
    date: '',
    beforeBalance: Number.isNaN(beforeBalance) ? null : beforeBalance,
    afterBalance: Number.isNaN(afterBalance) ? null : afterBalance,
    status,
    fullDate,
  }
}

async function loadTaskLogs() {
  taskLogsLoading.value = true
  try {
    const res = (await getCoinTransactions({ pageNum: 1, pageSize: 20 })) as unknown
    const data = (res as Record<string, unknown>) ?? {}
    const list = ((data.list ?? data.records ?? data.data ?? res) as Record<string, unknown>[]) ?? []
    const arr = Array.isArray(list) ? list : []
    const mapped = arr.map((item, i) => mapToTaskLog(item, i)).filter((x): x is TaskLog => x != null)
    taskLogs.value = mapped
  } catch (_) {
    taskLogs.value = []
  } finally {
    taskLogsLoading.value = false
  }
}

function openComputeDetailModal() {
  computeDetailModalOpen.value = true
  loadTaskLogs()
}

const displayedTasks = computed(() => taskLogs.value.slice(0, 5))

const WORKSPACE_PROJECT_KEY = 'ip_workspace_project'
const projectDisplayName = ref('隔壁老陈')
const projectDisplayAvatar = ref('老')
const projectDisplayAvatarColor = ref<string | undefined>(undefined)

/** Markdown 气泡主题色与项目/IP 头像 `avatarColor` 一致；未配置时用样式里默认天蓝 */
const aiContentRichThemeStyle = computed(() => {
  const c = projectDisplayAvatarColor.value?.trim()
  if (!c) return undefined
  return { '--brand-color': c } as Record<string, string>
})

/** 核心心智标签：persona_settings.keywords（switch / active 嵌套或扁平） */
const activeProjectKeywords = ref<string[]>([])
/** project.industry */
const activeProjectIndustry = ref<string>('')
/** persona_settings.style_tones（字符串或数组） */
const activeProjectStyleTones = ref<string>('')

function normalizeStyleTonesField(raw: unknown): string {
  if (raw == null) return ''
  if (typeof raw === 'string') return raw.trim()
  if (Array.isArray(raw)) {
    return raw.map((x) => String(x).trim()).filter(Boolean).join('、')
  }
  return String(raw).trim()
}

/** 解析 switch / projects:active：project.industry + persona_settings.keywords + style_tones */
function extractProjectWorkspaceContext(raw: unknown): {
  id?: string
  industry: string
  styleTones: string
  keywords: string[]
  name?: string
  avatarLetter?: string
  avatarColor?: string
} {
  const empty = {
    industry: '',
    styleTones: '',
    keywords: [] as string[],
  }
  if (raw == null || typeof raw !== 'object') return empty
  const o = raw as Record<string, unknown>
  const project = (o.project as Record<string, unknown> | undefined) ?? o
  const persona = (o.persona_settings as Record<string, unknown> | undefined) ?? {}

  const idRaw = project.id ?? o.id
  const id = idRaw != null ? String(idRaw) : undefined

  const industry = String(
    project.industry ?? persona.ip_industry ?? o.industry ?? ''
  ).trim()

  const styleTones = normalizeStyleTonesField(
    persona.style_tones ?? project.style_tones ?? o.style_tones
  )

  let keywords: string[] = []
  const pk = persona.keywords ?? project.keywords ?? o.keywords
  if (Array.isArray(pk)) {
    keywords = pk.map((x) => String(x).trim()).filter(Boolean)
  }

  const name = project.name ?? o.name
  const avatarLetter = project.avatar_letter ?? o.avatar_letter
  const avatarColor = project.avatar_color ?? o.avatar_color

  return {
    id,
    industry,
    styleTones,
    keywords,
    name: name != null ? String(name) : undefined,
    avatarLetter: avatarLetter != null ? String(avatarLetter) : undefined,
    avatarColor: avatarColor != null ? String(avatarColor) : undefined,
  }
}

function resetWorkspaceProjectContext() {
  activeProjectIndustry.value = ''
  activeProjectStyleTones.value = ''
  activeProjectKeywords.value = []
}

function applyWorkspaceProjectFromApi(raw: unknown) {
  if (raw == null || typeof raw !== 'object') {
    resetWorkspaceProjectContext()
    return
  }
  const ctx = extractProjectWorkspaceContext(raw)
  activeProjectIndustry.value = ctx.industry
  activeProjectStyleTones.value = ctx.styleTones
  activeProjectKeywords.value = ctx.keywords
  if (ctx.name) projectDisplayName.value = ctx.name
  if (ctx.avatarLetter) {
    const l = ctx.avatarLetter.trim()
    projectDisplayAvatar.value = l.slice(0, 1) || projectDisplayAvatar.value
  }
  if (ctx.avatarColor) projectDisplayAvatarColor.value = ctx.avatarColor
}

const INSPIRATION_DOT_COLORS: string[] = ['#FF6B35', '#3b82f6', '#10b981', '#8b5cf6', '#ec4899', '#06b6d4']
function getInspirationDotColor(tag: string): string {
  if (!tag) return INSPIRATION_DOT_COLORS[0]!
  const hash = Math.abs(tag.split('').reduce((a, c) => a + c.charCodeAt(0), 0))
  return INSPIRATION_DOT_COLORS[hash % INSPIRATION_DOT_COLORS.length] ?? INSPIRATION_DOT_COLORS[0]!
}

async function loadActiveProjectKeywords() {
  try {
    const active = await getActiveProject()
    applyWorkspaceProjectFromApi(active as unknown)
  } catch (_) {
    resetWorkspaceProjectContext()
  }
}

type HubProjectSnapshot = {
  id?: number | string
  name?: string
  avatarLetter?: string
  avatarColor?: string
  industry?: string
  styleTones?: string
  keywords?: string[]
}

/**
 * 从 IP 矩阵点击「进入工作区」写入的 session 恢复快照；id 与当前路由项目一致时才覆盖赛道/风格/关键词，避免串项。
 * 旧版 session 无 id 时仍只恢复名称与头像（与历史行为一致）。
 */
function applyHubProjectSnapshot(routeProjectId: string | null | undefined) {
  try {
    const raw = sessionStorage.getItem(WORKSPACE_PROJECT_KEY)
    if (!raw) return
    const data = JSON.parse(raw) as HubProjectSnapshot
    const snapId = data.id
    if (snapId != null) {
      if (!routeProjectId || String(snapId) !== String(routeProjectId)) return
      if (data.name) projectDisplayName.value = data.name
      const av = data.avatarLetter?.trim()
      projectDisplayAvatar.value = av
        ? av.slice(0, 1)
        : (data.name?.slice(0, 1) ?? projectDisplayAvatar.value)
      if (data.avatarColor !== undefined) projectDisplayAvatarColor.value = data.avatarColor
      activeProjectIndustry.value = String(data.industry ?? '').trim()
      activeProjectStyleTones.value = String(data.styleTones ?? '').trim()
      if (Array.isArray(data.keywords)) {
        activeProjectKeywords.value = data.keywords.map((x) => String(x).trim()).filter(Boolean)
      }
      return
    }
    if (data.name) projectDisplayName.value = data.name
    projectDisplayAvatar.value = data.avatarLetter ?? (data.name?.slice(0, 1) ?? projectDisplayAvatar.value)
    if (data.avatarColor !== undefined) projectDisplayAvatarColor.value = data.avatarColor
  } catch (_) {
    // 保持默认
  }
}

const inspirations = ref<{ id: number | string; text: string; date: string; tag: string }[]>([])
const inspirationPageNum = ref(1)
const inspirationTotal = ref(0)
const inspirationsLoadingMore = ref(false)
const hasMoreInspirations = computed(
  () => inspirations.value.length < inspirationTotal.value && inspirationTotal.value > 0
)

/** 灵感抽屉：列表「灵感库管理」/ 录入「灵感捕捉舱」（对齐设计 HTML） */
const INSPIRATION_CAPTURE_TAGS = ['故事碎片', '爆款金句', '生活槽点'] as const
const inspirationCaptureMode = ref(false)
const newInspirationText = ref('')
const inspirationSelectedTag = ref<string>('故事碎片')
const inspirationSaving = ref(false)

/** 排产看板（对接排产 API） */
type PipelineStatus = '待拍摄' | '待剪辑' | '待发布' | '已发布'
type PipelineTask = LocalPipelineTask

const PIPELINE_STATUSES: PipelineStatus[] = ['待拍摄', '待剪辑', '待发布', '已发布']

const pipelineApi = useProductionPipeline(projectId, { defaultScope: 'all' })
const pipelineTasks = pipelineApi.tasks
const pipelineScope = pipelineApi.scope
const pipelineTeamMembers = pipelineApi.members
const pipelineTableLoading = pipelineApi.loading

/** 表格「发布时间」：上行 YYYY/MM/DD（蓝色），下行 HH:mm */
function pipelinePublishTableParts(publishAt: string): { dateSlash: string; hour: string } {
  const m = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})/.exec(publishAt?.trim() ?? '')
  if (!m) return { dateSlash: '—', hour: '—' }
  return { dateSlash: `${m[1]}/${m[2]}/${m[3]}`, hour: `${m[4]}:${m[5]}` }
}

function parsePipelineModalSchedule(dateSlash: string, timeStr: string): string | null {
  const d = dateSlash.trim().replace(/\//g, '-')
  const dm = d.match(/^(\d{4})-(\d{2})-(\d{2})$/)
  const tm = timeStr.trim().match(/^(\d{1,2}):(\d{2})$/)
  if (!dm || !tm) return null
  const hh = Number(tm[1])
  const mm = Number(tm[2])
  if (!Number.isFinite(hh) || !Number.isFinite(mm) || hh < 0 || hh > 23 || mm < 0 || mm > 59) return null
  return `${dm[1]}-${dm[2]}-${dm[3]}T${String(hh).padStart(2, '0')}:${tm[2]}`
}

function pipelineSortedExecutorIds(ids: number[]): number[] {
  const order = new Map(pipelineTeamMembers.value.map((m, i) => [m.id, i]))
  return [...(ids ?? [])].sort((a, b) => (order.get(a) ?? 99) - (order.get(b) ?? 99))
}

function pipelineMembersByIds(ids: number[]): PipelineTeamMember[] {
  return pipelineApi.membersByIds(ids ?? [])
}

async function loadPipelineDrawerData() {
  if (!projectId.value) return
  try {
    await pipelineApi.refreshAll(true)
  } catch (e) {
    ElMessage.error((e as Error)?.message || '排产数据加载失败')
  }
}

const pipelineInviteOpen = ref(false)
const pipelineInvitePhone = ref('')
const pipelineInviteRole = ref<ProjectMemberRole>('editor')
const pipelineInviteSubmitting = ref(false)

async function submitPipelineMemberInvite() {
  const phone = pipelineInvitePhone.value.trim()
  if (!phone) {
    ElMessage.warning('请输入手机号')
    return
  }
  pipelineInviteSubmitting.value = true
  try {
    await inviteProjectMember(projectId.value, {
      phone,
      role: pipelineInviteRole.value,
    })
    ElMessage.success('已邀请')
    pipelineInvitePhone.value = ''
    pipelineInviteOpen.value = false
    await pipelineApi.loadMembers(true)
  } catch (e) {
    ElMessage.error((e as Error)?.message || '邀请失败')
  } finally {
    pipelineInviteSubmitting.value = false
  }
}

const pipelineEditingTask = ref<PipelineTask | null>(null)
/** 弹窗内档期展示：YYYY/MM/DD 与 HH:mm（与右侧合并输入框绑定） */
const pipelineModalDateSlash = ref('')
const pipelineModalTime = ref('')
const pipelineShowAssigneeDropdown = ref(false)
/** 预计发布档期：日历浮层开关（默认关闭，点输入区/日历图标打开） */
const pipelineSchedulePickerOpen = ref(false)

/** 内联日期时间面板（显示在档期输入框下方） */
const PIPELINE_CAL_WEEKDAYS = ['日', '一', '二', '三', '四', '五', '六'] as const
const pipelineCalHours = Array.from({ length: 24 }, (_, i) => i)
const pipelineCalMinutes = Array.from({ length: 60 }, (_, i) => i)

const pipelineCalYear = ref(2026)
const pipelineCalMonth = ref(3)
const pipelineCalSelectedDate = ref(new Date(2026, 3, 12))
const pipelineCalHour = ref(10)
const pipelineCalMinute = ref(0)

const pipelineCalCells = computed(() => {
  const y = pipelineCalYear.value
  const m = pipelineCalMonth.value
  const first = new Date(y, m, 1).getDay()
  const dim = new Date(y, m + 1, 0).getDate()
  const cells: ({ type: 'blank' } | { type: 'day'; day: number })[] = []
  for (let i = 0; i < first; i++) cells.push({ type: 'blank' })
  for (let d = 1; d <= dim; d++) cells.push({ type: 'day', day: d })
  while (cells.length % 7 !== 0) cells.push({ type: 'blank' })
  return cells
})

function pipelineCalIsSelectedDay(day: number): boolean {
  const s = pipelineCalSelectedDate.value
  return (
    s.getFullYear() === pipelineCalYear.value &&
    s.getMonth() === pipelineCalMonth.value &&
    s.getDate() === day
  )
}

function applyPipelineInlineCalToModal() {
  const s = pipelineCalSelectedDate.value
  const y = s.getFullYear()
  const mo = s.getMonth() + 1
  const d = s.getDate()
  pipelineModalDateSlash.value = `${y}/${String(mo).padStart(2, '0')}/${String(d).padStart(2, '0')}`
  pipelineModalTime.value = `${String(pipelineCalHour.value).padStart(2, '0')}:${String(pipelineCalMinute.value).padStart(2, '0')}`
}

function initPipelineInlineCalFromModal() {
  const p = parsePipelineModalSchedule(pipelineModalDateSlash.value, pipelineModalTime.value)
  if (!p) {
    const n = new Date()
    pipelineCalYear.value = n.getFullYear()
    pipelineCalMonth.value = n.getMonth()
    pipelineCalSelectedDate.value = new Date(n.getFullYear(), n.getMonth(), n.getDate())
    pipelineCalHour.value = n.getHours()
    pipelineCalMinute.value = n.getMinutes()
    return
  }
  initPipelineInlineCalFromParsed(p)
}

function initPipelineInlineCalFromParsed(p: string) {
  const [datePart, timePart] = p.split('T')
  const [y, mo, d] = datePart.split('-').map(Number)
  const [hh, mm] = timePart.split(':').map(Number)
  pipelineCalYear.value = y
  pipelineCalMonth.value = mo - 1
  pipelineCalSelectedDate.value = new Date(y, mo - 1, d)
  pipelineCalHour.value = hh
  pipelineCalMinute.value = mm
}

function pipelineCalPickDay(day: number) {
  pipelineCalSelectedDate.value = new Date(pipelineCalYear.value, pipelineCalMonth.value, day)
}

function pipelineCalPrevMonth() {
  if (pipelineCalMonth.value === 0) {
    pipelineCalMonth.value = 11
    pipelineCalYear.value -= 1
  } else {
    pipelineCalMonth.value -= 1
  }
}

function pipelineCalNextMonth() {
  if (pipelineCalMonth.value === 11) {
    pipelineCalMonth.value = 0
    pipelineCalYear.value += 1
  } else {
    pipelineCalMonth.value += 1
  }
}

function pipelineCalSetToday() {
  const n = new Date()
  pipelineCalYear.value = n.getFullYear()
  pipelineCalMonth.value = n.getMonth()
  pipelineCalSelectedDate.value = new Date(n.getFullYear(), n.getMonth(), n.getDate())
  pipelineCalHour.value = n.getHours()
  pipelineCalMinute.value = n.getMinutes()
}

/** 浮层内清除：仅清空展示值，点「确定」后生效；并关闭浮层 */
function pipelineCalClear() {
  pipelineModalDateSlash.value = ''
  pipelineModalTime.value = ''
  pipelineSchedulePickerOpen.value = false
}

function pipelineCalSelectHour(h: number) {
  pipelineCalHour.value = h
}

function pipelineCalSelectMinute(m: number) {
  pipelineCalMinute.value = m
}

function syncInlineCalFromModalInputs() {
  const p = parsePipelineModalSchedule(pipelineModalDateSlash.value, pipelineModalTime.value)
  if (p) initPipelineInlineCalFromParsed(p)
}

watch([pipelineModalDateSlash, pipelineModalTime], () => {
  if (pipelineSchedulePickerOpen.value) return
  syncInlineCalFromModalInputs()
})

function openPipelineSchedulePicker() {
  if (!pipelineEditingTask.value) return
  if (!pipelineSchedulePickerOpen.value) {
    initPipelineInlineCalFromModal()
    pipelineSchedulePickerOpen.value = true
  }
}

function closePipelineSchedulePickerWithoutCommit() {
  pipelineSchedulePickerOpen.value = false
}

/** 浮层「确定」：将当前日历草稿写回输入框并关闭 */
function pipelineSchedulePickerConfirm() {
  applyPipelineInlineCalToModal()
  pipelineSchedulePickerOpen.value = false
}

function openPipelineTaskDetail(task: PipelineTask) {
  pipelineEditingTask.value = JSON.parse(JSON.stringify(task)) as PipelineTask
  const { dateSlash, hour } = pipelinePublishTableParts(task.publishAt)
  pipelineModalDateSlash.value = dateSlash
  pipelineModalTime.value = hour
  pipelineShowAssigneeDropdown.value = false
  pipelineSchedulePickerOpen.value = false
}

function closePipelineTaskDetail() {
  pipelineEditingTask.value = null
  pipelineShowAssigneeDropdown.value = false
  pipelineSchedulePickerOpen.value = false
}

function togglePipelineExecutor(memberId: number) {
  const draft = pipelineEditingTask.value
  if (!draft) return
  const ids = draft.executorIds
  const i = ids.indexOf(memberId)
  if (i >= 0) ids.splice(i, 1)
  else ids.push(memberId)
}

function isPipelineExecutorSelected(memberId: number): boolean {
  return !!pipelineEditingTask.value?.executorIds.includes(memberId)
}

async function confirmPipelineTaskSync() {
  const draft = pipelineEditingTask.value
  if (!draft) return
  const parsed = parsePipelineModalSchedule(pipelineModalDateSlash.value, pipelineModalTime.value)
  if (!parsed) {
    ElMessage.warning('请填写预计发布档期：日期如 2026/04/12，时间如 10:00')
    return
  }
  draft.publishAt = parsed
  if (!draft.executorIds?.length) {
    ElMessage.warning('请至少指定 1 位负责人')
    return
  }
  try {
    await pipelineApi.updateTaskFull(draft)
    pipelineEditingTask.value = null
    pipelineShowAssigneeDropdown.value = false
    ElMessage.success('已更新')
  } catch (e) {
    ElMessage.error((e as Error)?.message || '保存失败')
  }
}

async function confirmDeletePipelineTaskById(id: number): Promise<boolean> {
  try {
    await ElMessageBox.confirm('确定删除该条排产任务？删除后不可恢复。', '删除任务', {
      type: 'warning',
      confirmButtonText: '删除',
      cancelButtonText: '取消',
    })
  } catch {
    return false
  }
  try {
    await pipelineApi.removeTask(id)
    if (pipelineEditingTask.value?.id === id) {
      pipelineEditingTask.value = null
      pipelineShowAssigneeDropdown.value = false
    }
    ElMessage.success('已删除')
    return true
  } catch (e) {
    ElMessage.error((e as Error)?.message || '删除失败')
    return false
  }
}

async function deletePipelineTaskRow(id: number) {
  await confirmDeletePipelineTaskById(id)
}

async function deletePipelineTaskFromModal() {
  const draft = pipelineEditingTask.value
  if (!draft) return
  await confirmDeletePipelineTaskById(draft.id)
}

watch(workspaceDrawerVisible, (vis) => {
  if (!vis) {
    inspirationCaptureMode.value = false
    newInspirationText.value = ''
    pipelineEditingTask.value = null
  }
})

watch(workspaceDrawerTab, (tab) => {
  if (tab !== 'inspiration') {
    inspirationCaptureMode.value = false
    newInspirationText.value = ''
  }
  if (tab === 'pipeline') {
    void loadPipelineDrawerData()
  } else {
    pipelineEditingTask.value = null
  }
})

watch(pipelineScope, () => {
  if (workspaceDrawerTab.value === 'pipeline') void loadPipelineDrawerData()
})

async function saveInspirationFromCapture() {
  const content = newInspirationText.value.trim()
  if (!content || inspirationSaving.value) return
  inspirationSaving.value = true
  try {
    await createInspiration({
      content,
      tags: [inspirationSelectedTag.value],
      project_id: projectId.value || undefined,
    })
    ElMessage.success('已存入灵感库')
    newInspirationText.value = ''
    inspirationCaptureMode.value = false
    await loadInspirations()
  } catch (e) {
    ElMessage.error((e as Error)?.message || '保存失败，请稍后重试')
  } finally {
    inspirationSaving.value = false
  }
}

/** 字符数（含空格与换行），与精炼台设计稿一致 */
const outputWordCount = computed(() => (outputPanelContent.value || '').length)

/** 口播预估：按「字/分钟」换算。原 250 偏慢（长文案会显得过久）；350 更接近短视频口播常见节奏 */
const REFINE_ORAL_CHARS_PER_MIN = 350

const outputDuration = computed(() => {
  const count = outputWordCount.value
  if (count <= 0) return '0分钟'
  const minutes = (count / REFINE_ORAL_CHARS_PER_MIN).toFixed(1)
  return `${minutes}分钟`
})

function copyOutputLink() {
  const url = window.location.href
  navigator.clipboard.writeText(url).then(() => {
    ElMessage.success('链接已复制到剪贴板')
  }).catch(() => {
    ElMessage.error('复制失败')
  })
}

function copyOutputContent() {
  const text = outputPanelContent.value ?? ''
  if (!text) {
    ElMessage.warning('暂无内容可复制')
    return
  }
  navigator.clipboard.writeText(text).then(() => {
    ElMessage.success('已复制到剪贴板')
  }).catch(() => {
    ElMessage.error('复制失败')
  })
}

async function setPipelineScope(next: 'all' | 'mine') {
  if (pipelineScope.value === next) return
  pipelineScope.value = next
}

/** 精炼文案生成排产标题：取首行非空，去 # 与【】前缀并截断 */
function derivePipelineTitleFromRefineScript(text: string): string {
  const line = text.trim().split(/\n/).find((l) => l.trim()) ?? ''
  const t = line
    .trim()
    .replace(/^#+\s*/, '')
    .replace(/^【[^】]*】\s*/, '')
    .replace(/^\[[^\]]*]\s*/, '')
    .slice(0, 40)
  return t || '来自文案精炼'
}

function formatNowForPipelineTask(): { createDate: string; createTime: string; publishAt: string } {
  const n = new Date()
  const mm = String(n.getMonth() + 1).padStart(2, '0')
  const dd = String(n.getDate()).padStart(2, '0')
  const hh = String(n.getHours()).padStart(2, '0')
  const mi = String(n.getMinutes()).padStart(2, '0')
  const y = n.getFullYear()
  return {
    createDate: `${mm}-${dd}`,
    createTime: `${hh}:${mi}`,
    publishAt: `${y}-${mm}-${dd}T${hh}:${mi}`,
  }
}

/** 文案精炼底栏：当前 textarea 内容写入排产列表并打开排产抽屉 */
async function addRefineContentToPipeline() {
  const script = (outputPanelContent.value ?? '').trim()
  if (!script) {
    ElMessage.warning('暂无文案可加入排产')
    return
  }
  const selfId = currentUserIdFromAuth()
  if (selfId == null) {
    ElMessage.warning('请先登录')
    return
  }
  const { createDate, createTime, publishAt } = formatNowForPipelineTask()
  const task: PipelineTask = {
    id: 0,
    createDate,
    createTime,
    publishTitle: derivePipelineTitleFromRefineScript(script),
    topics: ['文案精炼'],
    scriptContent: script,
    publishAt,
    executorIds: [selfId],
    status: '待拍摄',
  }
  try {
    await pipelineApi.createTask(task)
    openWorkspaceDrawer('pipeline')
    ElMessage.success('添加成功')
  } catch (e) {
    ElMessage.error((e as Error)?.message || '添加失败')
  }
}

/** 清空精炼区内容（设计稿顶栏 X，与关闭抽屉不同） */
function clearRefineOutputPanel() {
  outputPanelHasContent.value = false
  outputPanelReferencedMessageIndex.value = null
  outputPanelContent.value = ''
}

const generateLoading = ref(false)

/** 底部输入区上方引擎条：首包前 / 流式中 文案 */
const inputEngineChipMain = computed(() => {
  if (!generateLoading.value) return ''
  return streamingContent.value
    ? 'SourceFire Engine 正在生成回复'
    : 'SourceFire Engine 正在分析对话内容'
})

const inputEngineChipCaps = computed(() => {
  if (!generateLoading.value) return ''
  return streamingContent.value ? 'STREAMING...' : 'COMPUTING...'
})

/** 用于中止进行中的流式请求（返回项目矩阵、切换对话时） */
const streamAbortController = ref<AbortController | null>(null)
const mainScrollRef = ref<HTMLElement | null>(null)

/** 距离底部超过此值视为用户在上滑阅读，流式阶段不强制滚到底 */
const STREAM_SCROLL_THRESHOLD_PX = 100
/** 流式输出时用户是否停留在上方滚动位置 */
const streamingUserHoldingScroll = ref(false)

function onMainScroll() {
  const el = mainScrollRef.value
  if (!el) return
  const distFromBottom = el.scrollHeight - el.scrollTop - el.clientHeight
  streamingUserHoldingScroll.value = distFromBottom > STREAM_SCROLL_THRESHOLD_PX
}

function scrollToBottom() {
  nextTick(() => {
    const el = mainScrollRef.value
    if (el) el.scrollTop = el.scrollHeight
  })
}

function scrollToBottomSmart() {
  if (streamingUserHoldingScroll.value) return
  scrollToBottom()
}

/** 当前这条是否为「正在流式生成」的助手消息（用于打字机光标） */
function isLiveStreamingAssistant(idx: number): boolean {
  if (!generateLoading.value || !streamingContent.value) return false
  const msgs = displayMessages.value
  if (idx !== msgs.length - 1) return false
  return msgs[idx]?.role === 'assistant'
}

watch(streamingContent, () => {
  if (generateLoading.value && streamingContent.value) {
    nextTick(() => scrollToBottomSmart())
  }
})

// 全新对话欢迎屏 - 快捷指令
const greetingSuggestions = [
  {
    icon: EditPen,
    title: '撰写爆款小红书文案',
    desc: '帮我针对"春季减脂餐"主题，写一篇带有 emoji 和强互动钩子的小红书种草文案。',
  },
  {
    icon: List,
    title: '拆解竞品文章结构',
    desc: '我将发送一篇同行的爆款文章，请帮我分析其标题公式、行文逻辑和情绪价值点。',
  },
  {
    icon: VideoCamera,
    title: '生成短视频分镜脚本',
    desc: '围绕"职场新人如何高效沟通"这个主题，生成一个 60 秒的口播类短视频分镜脚本。',
  },
  {
    icon: MagicStick,
    title: '头脑风暴内容选题',
    desc: '我是做美妆评测账号的，请帮我发散 10 个下个月可能会爆的选题方向。',
  },
]

function handleSuggestionClick(suggestion: (typeof greetingSuggestions)[0]) {
  inputText.value = suggestion.desc
}

function isNormalMemberUser() {
  const info = loginUserInfo.value
  const code = String(info?.level_code ?? info?.levelInfo?.code ?? info?.level ?? '').toLowerCase()
  return code === 'normal'
}

async function onReconstruct() {
  if (generateLoading.value) {
    ElMessage.warning('请等待AI回复完成后再发送')
    return
  }
  const text = inputText.value.trim()
  if (!text) return
  const pid = projectId.value
  if (!pid) {
    ElMessage.warning('请先选择项目')
    return
  }
  if (isNormalMemberUser()) {
    ElMessage.warning('您现在还不是会员，请联系管理员开通后在使用')
    return
  }
  streamAbortController.value?.abort()
  streamAbortController.value = new AbortController()
  generateLoading.value = true
  streamingUserHoldingScroll.value = false
  streamingContent.value = ''
  generatingUserInput.value = text
  scrollToBottom()
  const idBeforeRequest = activeChatId.value
  if (!chatContentMap[idBeforeRequest]) chatContentMap[idBeforeRequest] = defaultContent()
  chatContentMap[idBeforeRequest].inputText = text
  activeContent.value.inputText = text
  activeContent.value.outputContent = ''
  inputText.value = ''
  let success = false
  try {
    const convId = activeChatId.value
    const isRealConversation = isRealConversationId(convId)
    const curContent = chatContentMap[idBeforeRequest]
    const prevMessages = (curContent?.messages ?? []).map((m) => ({ role: m.role, content: m.content }))
    const messages: { role: 'user' | 'assistant'; content: string }[] = [...prevMessages, { role: 'user', content: text }]
    const currentAgentId = (() => {
      const fromAgent = selectedAgent.value?.id != null && selectedAgent.value.id !== 0
        ? (typeof selectedAgent.value.id === 'number' ? selectedAgent.value.id : Number(selectedAgent.value.id))
        : null
      if (fromAgent != null && !Number.isNaN(fromAgent)) return fromAgent
      const chat = chatHistory.value.find((c) => c.id === activeChatId.value)
      return chat?.agent_id ?? null
    })()
    const conversationIdForApi = getConversationIdForApi(convId)
    const payload: ChatRequest = {
      project_id: Number(pid),
      agent_type: currentAgentId != null && currentAgentId !== 0 ? String(currentAgentId) : (selectedAgent.value?.agent_type ?? 'default'),
      agent_id: currentAgentId != null && currentAgentId !== 0 ? currentAgentId : null,
      messages,
      ...(conversationIdForApi != null ? { conversation_id: conversationIdForApi } : {}),
    }
    const res = await generateChatStream(
      payload,
      (chunk) => { streamingContent.value += chunk },
      streamAbortController.value?.signal,
      (meta) => {
        if (!isRealConversation) {
          const rawId = meta?.conversation_id ?? meta?.conversationId ?? meta?.id
          const idToUse: number | string =
            rawId != null && (typeof rawId === 'string' || typeof rawId === 'number')
              ? rawId
              : ('streaming_' + Date.now())
          const exists = chatHistory.value.some((c) => String(c.id) === String(idToUse))
          if (!exists) {
            const rawTitle = (selectedAgent.value?.name || text?.slice(0, 30) || '新对话').replace(/\n/g, ' ').trim() || '新对话'
            const title = rawTitle + (text && text.length > 30 && !selectedAgent.value?.name ? '...' : '')
            chatHistory.value.unshift({
              id: idToUse as number | string,
              title,
              date: getTodayDate(),
              agent_name: selectedAgent.value?.name,
              agent_id: selectedAgent.value?.id != null && selectedAgent.value.id !== 0
                ? (typeof selectedAgent.value.id === 'number' ? selectedAgent.value.id : Number(selectedAgent.value.id))
                : undefined,
              time_hint: formatConversationTimeHint(new Date().toISOString()),
            })
          } else {
            bumpConversationToFirstInDateGroup(idToUse)
          }
          pendingSidebarHighlightId.value = idToUse
          hasUserSelectedFromHistory.value = true
        } else {
          bumpConversationToFirstInDateGroup(convId)
        }
      }
    )
    const content = String(res?.content ?? '')
    if (content) {
      const newConvId = res?.conversation_id ?? res?.conversationId ?? res?.id
      if (newConvId != null && !isRealConversation) {
        const si = chatHistory.value.findIndex((c) => String(c.id).startsWith('streaming_'))
        if (si !== -1) {
          const row = chatHistory.value[si]!
          chatHistory.value[si] = {
            ...row,
            id: newConvId as number | string,
            title: row.title || '新对话',
            date: row.date || getTodayDate(),
          }
        }
        if (pendingSidebarHighlightId.value != null && String(pendingSidebarHighlightId.value).startsWith('streaming_')) {
          pendingSidebarHighlightId.value = newConvId as number | string
        }
        const src = chatContentMap[idBeforeRequest]
        if (!chatContentMap[newConvId as number | string] && src) {
          chatContentMap[newConvId as number | string] = {
            ...defaultContent(),
            ...src,
            messages: src.messages ? [...src.messages] : [],
          }
        } else if (!chatContentMap[newConvId as number | string]) {
          chatContentMap[newConvId as number | string] = defaultContent()
        }
        activeChatId.value = newConvId as number | string
      }
      const id = activeChatId.value
      if (!chatContentMap[id]) chatContentMap[id] = defaultContent()
      const cur = chatContentMap[id] as { messages?: ContentMessage[]; inputText?: string; outputContent?: string; structureAnalysis?: string[] }
      const prevMessages = cur.messages ?? []
      const newMessages: ContentMessage[] = [...prevMessages, { role: 'user', content: text }, { role: 'assistant', content }]
      cur.messages = newMessages
      cur.inputText = ''
      cur.outputContent = content
      activeContent.value.messages = newMessages
      activeContent.value.outputContent = content
      activeContent.value.inputText = ''
      inputText.value = ''
      success = true
      const sa = res?.structure_analysis ?? res?.structureAnalysis
      if (Array.isArray(sa)) {
        cur.structureAnalysis = sa.map(String)
        activeContent.value.structureAnalysis = sa.map(String)
      }
      await refreshConversationList()
      if (newConvId != null && !isRealConversation) {
        const exists = chatHistory.value.some((c) => String(c.id) === String(newConvId))
        if (!exists) {
          const rawTitle = (selectedAgent.value?.name || text?.slice(0, 30) || '新对话').replace(/\n/g, ' ').trim() || '新对话'
          const title = rawTitle + (text && text.length > 30 && !selectedAgent.value?.name ? '...' : '')
          chatHistory.value.unshift({
            id: newConvId as number | string,
            title,
            date: getTodayDate(),
            agent_name: selectedAgent.value?.name,
            agent_id: selectedAgent.value?.id != null && selectedAgent.value.id !== 0
              ? (typeof selectedAgent.value.id === 'number' ? selectedAgent.value.id : Number(selectedAgent.value.id))
              : undefined,
            time_hint: formatConversationTimeHint(new Date().toISOString()),
          })
        }
        hasUserSelectedFromHistory.value = true
      }
      /* 刷新列表后 id 可能与接口数字/字符串不一致，对齐 activeChatId 以便左侧高亮 */
      const syncTarget = newConvId != null && !isRealConversation ? newConvId : activeChatId.value
      const synced = chatHistory.value.find((c) => String(c.id) === String(syncTarget))
      if (synced) activeChatId.value = synced.id
    } else {
      ElMessage.warning('未获取到生成内容')
    }
  } catch (e) {
    if ((e as Error)?.name === 'AbortError') return
    ElMessage.error((e as Error)?.message || '生成失败')
  } finally {
    generateLoading.value = false
    streamingContent.value = ''
    generatingUserInput.value = ''
    if (success) inputText.value = ''
    pendingSidebarHighlightId.value = null
    scrollToBottom()
  }
}

/** 产出与精炼平台：默认空状态，用户点击「编辑」后显示内容并保持 */
const outputPanelHasContent = ref(false)
/** 产出平台可编辑内容（与中间对话框展示分离，编辑不影响中间展示） */
const outputPanelContent = ref('')
/** 右侧精炼区当前引用的助手消息在 displayMessages 中的下标（用于高亮对应「编辑」按钮） */
const outputPanelReferencedMessageIndex = ref<number | null>(null)

watch(outputPanelHasContent, (has) => {
  if (!has) outputPanelReferencedMessageIndex.value = null
})

function toggleOutputPanelFromAssistantMessage(idx: number) {
  const list = displayMessages.value
  const msg = list[idx]
  if (!msg || msg.role !== 'assistant') return
  if (outputPanelHasContent.value && outputPanelReferencedMessageIndex.value === idx) {
    outputPanelHasContent.value = false
    outputPanelReferencedMessageIndex.value = null
    if (workspaceDrawerVisible.value && workspaceDrawerTab.value === 'refine') {
      workspaceDrawerVisible.value = false
    }
    return
  }
  outputPanelContent.value = markdownToPlainTextForOutputPanel(msg.content)
  outputPanelReferencedMessageIndex.value = idx
  outputPanelHasContent.value = true
  openWorkspaceDrawer('refine')
}

watch(activeChatId, async (id, oldId) => {
  if (id === oldId) {
    await nextTick()
    scrollToBottomSmart()
    return
  }
  pendingSidebarHighlightId.value = null
  isSwitchingConversation.value = true
  if (generateLoading.value) {
    streamAbortController.value?.abort()
  }
  outputPanelHasContent.value = false
  outputPanelContent.value = ''
  outputPanelReferencedMessageIndex.value = null
  if (oldId != null && chatContentMap[oldId]) {
    const out = activeContent.value?.outputContent
    if (out != null && out !== '') {
      const prev = chatContentMap[oldId] as { outputContent?: string; messages?: ContentMessage[] }
      prev.outputContent = out
      const msgs = prev.messages
      if (msgs?.length && msgs[msgs.length - 1]!.role === 'assistant') {
        msgs[msgs.length - 1]!.content = out
      }
    }
  }
  if (id != null && !chatContentMap[id] && (typeof id === 'number' || (typeof id === 'string' && !Number.isNaN(Number(id))))) {
    await loadConversationDetail(id)
  }
  const content = chatContentMap[id] ?? defaultContent()
  currentConversationModelType.value = (content as { model_type?: number }).model_type
  activeContent.value = reactive({ ...defaultContent(), ...content })
  /** 切换会话时不在底部输入框回填历史首条/末条用户文案，避免与上方对话记录重复且干扰新输入 */
  inputText.value = ''
  await nextTick()
  /** 切换左侧历史会话：右侧文案精炼保持关闭，仅当用户在中间对话里点击某条 AI 回复的「编辑」后才展开 */
  nextTick(() => scrollToBottomSmart())
  isSwitchingConversation.value = false
}, { immediate: false })

const lastClickedInspirationId = ref<number | string | null>(null)

async function onDeleteInspiration(e: Event, item: { id: number | string; text: string }) {
  e.stopPropagation()
  try {
    await ElMessageBox.confirm(`确定删除这条灵感吗？`, '删除灵感', {
      confirmButtonText: '删除',
      cancelButtonText: '取消',
      type: 'warning',
    })
    await deleteInspiration(item.id)
    await loadInspirations()
    ElMessage.success('已删除')
    if (lastClickedInspirationId.value === item.id) lastClickedInspirationId.value = null
  } catch (err) {
    // Element Plus：取消/关窗会 reject 字符串 'cancel' / 'close'，不是 Error.message
    if (err === 'cancel' || err === 'close') return
    const msg = err instanceof Error ? err.message : ''
    if (msg === 'cancel' || msg === 'close' || msg === 'closed') return
    ElMessage.error('删除失败')
  }
}

/** 灵感库纸飞机：进入「想法碎片落地」任务区并回填该条正文，关闭抽屉 */
function onInspirationSendToIdeaTool(item: { id: number | string; text: string }) {
  const target = matrixOthers.value.find((t) => t.title === '想法碎片落地')
  if (!target) {
    ElMessage.warning('未找到「想法碎片落地」工具，请稍后重试或刷新页面')
    return
  }
  onMatrixCardClick(target)
  lastClickedInspirationId.value = item.id
  inputText.value = String(item.text ?? '').trim()
  closeWorkspaceDrawer()
}

function onInspirationItemClick(item: { id: number | string; text: string }) {
  lastClickedInspirationId.value = item.id
  inputText.value = item.text
}

/** 当前会话是否为服务端真实会话（非占位符 1） */
function isRealConversationId(id: number | string): boolean {
  if (id === 1 || id === '1') return false
  if (typeof id === 'string' && id.startsWith('streaming_')) return false
  return typeof id === 'number' || (typeof id === 'string' && !Number.isNaN(Number(id)))
}

/** 请求 /chat 时携带的 conversation_id（数字），仅真实会话返回 */
function getConversationIdForApi(id: number | string): number | undefined {
  if (!isRealConversationId(id)) return undefined
  if (typeof id === 'number') return id
  const n = Number(String(id).trim())
  return Number.isNaN(n) ? undefined : n
}

/** 流式首包到达时：把该会话挪到「历史对话」里同日期分组的第一条（不改变日期标签顺序） */
function bumpConversationToFirstInDateGroup(id: number | string) {
  const idx = chatHistory.value.findIndex((c) => String(c.id) === String(id))
  if (idx === -1) return
  const item = chatHistory.value[idx]!
  const d = item.date ?? ''
  chatHistory.value.splice(idx, 1)
  const insertAt = chatHistory.value.findIndex((c) => (c.date ?? '') === d)
  if (insertAt === -1) {
    chatHistory.value.push(item)
  } else {
    chatHistory.value.splice(insertAt, 0, item)
  }
}

function goBack() {
  if (generateLoading.value) {
    streamAbortController.value?.abort()
  }
  router.push('/ip-console/hub')
}

onBeforeUnmount(() => {
  streamAbortController.value?.abort()
})

function formatInspirationDateTime(createdAt: string | number | Date | null | undefined): string {
  if (createdAt == null) return ''
  const d = new Date(createdAt)
  if (Number.isNaN(d.getTime())) return ''
  const y = d.getFullYear()
  const m = String(d.getMonth() + 1).padStart(2, '0')
  const day = String(d.getDate()).padStart(2, '0')
  const h = String(d.getHours()).padStart(2, '0')
  const min = String(d.getMinutes()).padStart(2, '0')
  return `${y}-${m}-${day} ${h}:${min}`
}

function getTodayDate() {
  const d = new Date()
  const y = d.getFullYear()
  const m = String(d.getMonth() + 1).padStart(2, '0')
  const day = String(d.getDate()).padStart(2, '0')
  return `${y}年${m}月${day}日`
}

/**
 * 整段被包在 ```markdown / ``` 里时，marked 会输出成 <pre>，标题会显示成字面量 ###。
 * 去掉（流式场景下可能尚未闭合的）最外层围栏后再解析。
 */
function unwrapOuterMarkdownCodeFence(text: string): string {
  const s = text.replace(/^\uFEFF/, '')
  const fullFence =
    /^\s*```[ \t]*(?:markdown|md)?[ \t]*\r?\n([\s\S]*)\r?\n[ \t]*```\s*$/i.exec(s)
  if (fullFence?.[1] != null) return fullFence[1]

  const openFence = /^\s*```[ \t]*(?:markdown|md)?[ \t]*\r?\n/i
  if (openFence.test(s)) {
    let inner = s.replace(openFence, '')
    inner = inner.replace(/\r?\n[ \t]*```\s*$/, '')
    return inner
  }
  return text
}

/**
 * 去掉「仅含分割线」的引用块（模型误用 `> ---` 会在卡片间产生空白壳子）。
 */
function stripBlockquoteHrOnly(html: string): string {
  return html
    .replace(/<blockquote[^>]*>\s*<hr\s*\/?>\s*<\/blockquote>/gi, '')
    .replace(/<blockquote[^>]*>\s*<p>\s*<\/p>\s*<hr\s*\/?>\s*<\/blockquote>/gi, '')
}

/**
 * 将 Markdown 转为 HTML，注入 .ai-markdown-body（流式整段解析）。
 * marked：gfm + breaks: true，与系统 Prompt 中 ## / > / ** / - 规范一致。
 */
function renderMarkdown(text: string): string {
  if (!text || typeof text !== 'string') return ''
  try {
    const src = unwrapOuterMarkdownCodeFence(text)
    const raw = marked.parse(src, { gfm: true, breaks: true }) as string
    return stripBlockquoteHrOnly(raw)
  } catch {
    return text
  }
}

/** 从 marked 产出的 HTML 抽纯文本，保留段落/换行，供 DOMParser 解码实体 */
function htmlToPlainTextFromAiHtml(html: string): string {
  if (!html) return ''
  let s = html
    .replace(/<\/(p|h[1-6]|blockquote|div|section|article|header|footer)>/gi, '\n')
    .replace(/<\/tr>/gi, '\n')
    .replace(/<br\s*\/?>/gi, '\n')
    .replace(/<hr\s*\/?>/gi, '\n')
    .replace(/<li[^>]*>/gi, '\n• ')
    .replace(/<\/li>/gi, '')
  try {
    const doc = new DOMParser().parseFromString(`<div>${s}</div>`, 'text/html')
    let t = doc.body?.textContent ?? ''
    t = t.replace(/\u00a0/g, ' ')
    t = t.replace(/\n{3,}/g, '\n\n')
    return t.trimEnd()
  } catch {
    return s.replace(/<[^>]+>/g, ' ').replace(/[ \t]+\n/g, '\n').replace(/\n{3,}/g, '\n\n').trimEnd()
  }
}

/**
 * 右侧「文案精炼」编辑区：与左侧气泡同一套 Markdown 语义，但落为纯文本，避免出现 ** 等标记；
 * 字符数、预计时长也与用户实际可读文案一致。
 */
function markdownToPlainTextForOutputPanel(text: string): string {
  if (!text || typeof text !== 'string') return ''
  try {
    const src = unwrapOuterMarkdownCodeFence(text)
    const raw = marked.parse(src, { gfm: true, breaks: true }) as string
    const html = stripBlockquoteHrOnly(raw)
    return htmlToPlainTextFromAiHtml(html)
  } catch {
    return text
  }
}

function formatConversationDate(createdAt: string | undefined): string {
  if (!createdAt) return getTodayDate()
  try {
    const d = new Date(createdAt)
    return `${d.getFullYear()}年${String(d.getMonth() + 1).padStart(2, '0')}月${String(d.getDate()).padStart(2, '0')}日`
  } catch {
    return getTodayDate()
  }
}

/** 列表项右侧时间：当日 HH:mm，昨日「昨天」，其它「M月D日」如 3月17日 */
function formatConversationTimeHint(createdAt: string | undefined): string {
  if (!createdAt) return ''
  try {
    const d = new Date(createdAt)
    if (Number.isNaN(d.getTime())) return ''
    const now = new Date()
    const startOf = (x: Date) => new Date(x.getFullYear(), x.getMonth(), x.getDate()).getTime()
    const dayDiff = (startOf(now) - startOf(d)) / 86400000
    if (dayDiff === 0) {
      return `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`
    }
    if (dayDiff === 1) return '昨天'
    return `${d.getMonth() + 1}月${d.getDate()}日`
  } catch {
    return ''
  }
}

/** 从 content 获取用于展示的消息列表（支持旧格式：无 messages 时从 inputText+outputContent 构建） */
function getDisplayMessages(content: { messages?: ContentMessage[]; inputText?: string; outputContent?: string } | null): ContentMessage[] {
  if (!content) return []
  if (content.messages && content.messages.length > 0) return content.messages
  const msgs: ContentMessage[] = []
  if (content.inputText) msgs.push({ role: 'user', content: content.inputText })
  if (content.outputContent) msgs.push({ role: 'assistant', content: content.outputContent })
  return msgs
}

/** 从会话详情解析为 chatContentMap 格式，保留全部 messages 用于展示 */
function parseConversationToContent(detail: Record<string, unknown>) {
  const rawMessages = (detail.messages ?? detail.message_list ?? detail.chat_messages ?? []) as Array<{ role?: string; content?: string }>
  const messages: ContentMessage[] = []
  if (Array.isArray(rawMessages)) {
    for (const m of rawMessages) {
      const role = (m.role === 'user' || m.role === 'assistant' ? m.role : 'assistant') as 'user' | 'assistant'
      const content = String(m.content ?? '')
      if (content.trim()) messages.push({ role, content })
    }
  }
  const lastUser = [...messages].reverse().find((m) => m.role === 'user')
  const lastAssistant = [...messages].reverse().find((m) => m.role === 'assistant')
  const inputText = lastUser?.content ?? String(detail.input_text ?? detail.inputText ?? detail.input ?? '')
  const outputContent = lastAssistant?.content ?? String(detail.output_content ?? detail.outputContent ?? detail.output ?? '')
  const structureAnalysis: string[] = []
  const sa = detail.structure_analysis ?? detail.structureAnalysis ?? detail.structure
  if (Array.isArray(sa)) structureAnalysis.push(...sa.map(String))
  else if (typeof sa === 'string' && sa) structureAnalysis.push(sa)
  const aiInsight = String(detail.ai_insight ?? detail.aiInsight ?? detail.insight ?? '') || '输入您的灵感，AI 将为您生成策略洞察与仿写建议。'
  const mt = detail.model_type ?? detail.modelType
  return {
    aiInsight,
    outputContent,
    structureAnalysis,
    inputText,
    messages,
    model_type: mt != null ? Number(mt) : undefined,
  }
}

async function loadConversationDetail(id: number | string) {
  try {
    const res = (await getConversation(id)) as unknown as Record<string, unknown>
    const data = res ?? {}
    const parsed = parseConversationToContent(data)
    chatContentMap[id] = parsed
    if (activeChatId.value === id) {
      Object.assign(activeContent.value, parsed)
    }
  } catch (_) {
    chatContentMap[id] = defaultContent()
  }
}

function parseConversationTotalFromResponse(data: Record<string, unknown>): number {
  const v = data.total ?? data.totalCount ?? data.total_count ?? data.totalElements
  const n = Number(v)
  return Number.isFinite(n) && n >= 0 ? n : 0
}

/** 仅从服务器刷新对话列表，不切换当前对话、不重新加载详情（用于生成成功后更新列表） */
async function refreshConversationList() {
  const pid = projectId.value
  if (!pid) return
  const pageSize = 10
  try {
    const res = (await listConversations({
      project_id: pid,
      pageNum: 1,
      pageSize,
      status: 'active',
    })) as unknown
    const list = parseConversationList(res)
    const data = res as Record<string, unknown>
    const t = parseConversationTotalFromResponse(data)
    conversationTotal.value = t
    chatHistory.value = list
    conversationPageNum.value = 2
    conversationListExhausted.value =
      list.length < pageSize || (t > 0 && list.length >= t)
  } catch (_) {
    // 刷新失败时保留当前列表
  }
}

function parseConversationList(res: unknown): {
  id: number | string
  title: string
  date: string
  agent_id?: number
  agent_name?: string
  model_type?: number
  time_hint?: string
}[] {
  const data = (res as Record<string, unknown>) ?? {}
  const rawList = (Array.isArray(res) ? res : null)
    ?? (data.list as unknown[])
    ?? (data.records as unknown[])
    ?? (data.data as unknown[])
    ?? (data.entries as unknown[])
    ?? (data.items as unknown[])
    ?? []
  const arr = Array.isArray(rawList) ? rawList : []
  return arr.map((c: unknown) => {
    const item = c as Record<string, unknown>
    const createdAt = item.created_at ?? item.createdAt ?? item.create_time ?? item.createTime
    const agentId = item.agent_id ?? item.agentId
    const agentName = item.agent_name ?? item.agentName ?? (item.agent as Record<string, unknown>)?.name
    const modelType = item.model_type ?? item.modelType
    const ca = createdAt as string | undefined
    return {
      id: (item.id ?? item.conversation_id) as number | string,
      title: (item.title as string) || '新对话',
      date: formatConversationDate(ca),
      agent_id: agentId != null ? Number(agentId) : undefined,
      agent_name: agentName != null ? String(agentName) : undefined,
      model_type: modelType != null ? Number(modelType) : undefined,
      time_hint: formatConversationTimeHint(ca) || undefined,
    }
  })
}

async function loadConversations(append = false) {
  const pid = projectId.value
  if (!pid) return
  if (append) {
    if (!hasMoreConversations.value || conversationsLoadingMore.value) return
    conversationsLoadingMore.value = true
  } else {
    conversationsLoading.value = true
    conversationListExhausted.value = false
  }
  try {
    const page = append ? conversationPageNum.value : 1
    const pageSize = 10
    const res = (await listConversations({
      project_id: pid,
      pageNum: page,
      pageSize,
      status: 'active',
    })) as unknown
    const list = parseConversationList(res)
    const data = res as Record<string, unknown>
    const totalFromApi = parseConversationTotalFromResponse(data)
    if (totalFromApi > 0) conversationTotal.value = totalFromApi
    else if (!append) conversationTotal.value = 0

    const seen = new Set<string | number>()
    const deduped = list.filter((c) => {
      if (seen.has(c.id)) return false
      seen.add(c.id)
      return true
    })
    if (append) {
      const existingIds = new Set(chatHistory.value.map((c) => c.id))
      const newItems = deduped.filter((c) => !existingIds.has(c.id))
      chatHistory.value = [...chatHistory.value, ...newItems]
      conversationPageNum.value = page + 1
      const len = chatHistory.value.length
      const t = conversationTotal.value
      if (newItems.length === 0) conversationListExhausted.value = true
      else if (deduped.length < pageSize) conversationListExhausted.value = true
      else if (t > 0 && len >= t) conversationListExhausted.value = true
    } else {
      chatHistory.value = deduped.map(({ id, title, date, agent_name, agent_id, time_hint }) => ({
        id,
        title,
        date,
        agent_name,
        agent_id,
        time_hint,
      }))
      conversationPageNum.value = 2
      const t = conversationTotal.value
      conversationListExhausted.value =
        deduped.length < pageSize || (t > 0 && deduped.length >= t)
      if (deduped.length > 0) {
        /* 不自动选中第一条，保持操盘大屏展示，等用户点击对话或矩阵卡片 */
        activeChatId.value = 1
        chatContentMap[1] = defaultContent()
      } else {
        currentConversationModelType.value = undefined
        chatHistory.value = []
        activeChatId.value = 1
        chatContentMap[1] = defaultContent()
      }
    }
  } catch (_) {
    if (!append) {
      currentConversationModelType.value = undefined
      chatHistory.value = []
      chatContentMap[1] = defaultContent()
      activeChatId.value = 1
    }
  } finally {
    conversationsLoading.value = false
    conversationsLoadingMore.value = false
  }
}

async function loadInspirations(append = false) {
  try {
    const pid = projectId.value
    const page = append ? inspirationPageNum.value : 1
    const params = pid
      ? { project_id: pid, pageNum: page, pageSize: 10 }
      : { pageNum: page, pageSize: 10 }
    if (append) inspirationsLoadingMore.value = true
    const res = (await listInspirations(params)) as unknown
    const data = (res as Record<string, unknown>) ?? {}
    const rawList = (data.list ?? data.records ?? data.data ?? res) as unknown[]
    const arr = Array.isArray(rawList) ? rawList : []
    const mapped = arr.map((i: unknown) => {
      const item = i as Record<string, unknown>
      const createdAt = item.created_at ?? item.createdAt ?? item.publish_time ?? item.publishTime
      return {
        id: (item.id as number | string) ?? 0,
        text: String(item.content ?? item.text ?? ''),
        date: formatInspirationDateTime(createdAt as string | number | Date | null | undefined),
        tag: ((item.tags as string[])?.[0] ?? item.tag ?? '灵感') as string,
      }
    })
    inspirationTotal.value = Number(data.total ?? data.totalCount ?? data.total_count ?? 0)
    if (append) {
      inspirations.value = [...inspirations.value, ...mapped]
      inspirationPageNum.value = page + 1
    } else {
      inspirations.value = mapped
      inspirationPageNum.value = 2
    }
  } catch (_) {
    if (!append) inspirations.value = []
  } finally {
    inspirationsLoadingMore.value = false
  }
}

async function loadMoreInspirations() {
  if (!hasMoreInspirations.value || inspirationsLoadingMore.value) return
  await loadInspirations(true)
}

async function loadCoinBalance() {
  try {
    const res = (await getCoinBalance()) as unknown as Record<string, unknown>
    coinBalance.value = Number(res.balance ?? res.remaining ?? res.amount ?? 0) || null
  } catch (_) {
    coinBalance.value = null
  }
}

/** 点击「创建新会话」：显示工作流选择页（黄色区域），重置 AI 任务提示；等用户选择模式并发送后再创建对话 */
function onNewChat() {
  workflowMatrixUserDismissed.value = false
  hasUserSelectedFromHistory.value = false
  selectedAgent.value = null
  agentGreetingSubtitle.value = ''
  outputPanelHasContent.value = false
  outputPanelContent.value = ''
  outputPanelReferencedMessageIndex.value = null
  activeContent.value = reactive({ ...defaultContent() })
  inputText.value = ''
}

/** 顶部「弹出/收回工作流」：从对话区展开内嵌矩阵；若矩阵已展开则收起矩阵回到对话区 */
function onReturnToWorkflow() {
  if (isSidebarHistoryEmpty.value) return
  if (generateLoading.value) {
    streamAbortController.value?.abort()
  }
  generatingUserInput.value = ''
  streamingContent.value = ''

  if (showMatrixInline.value) {
    workflowMatrixUserDismissed.value = true
    return
  }
  onNewChat()
}

function onDeleteFromMenu() {
  const chat = chatHistory.value.find((c) => c.id === historyOpenMenuId.value)
  if (chat) onDeleteChat(chat)
}

function onDeleteChat(chat: { id: number | string; title: string }) {
  closeHistoryMenu()
  deleteTargetChat.value = { id: chat.id, title: chat.title }
  deleteConfirmOpen.value = true
}

function closeDeleteConfirm() {
  deleteConfirmOpen.value = false
  deleteTargetChat.value = null
}

async function confirmDeleteChat() {
  const chat = deleteTargetChat.value
  if (!chat) return
  try {
    await deleteConversation(chat.id)
  } catch (e) {
    ElMessage.error((e as Error)?.message || '删除失败，请稍后重试')
    return
  }
  const idx = chatHistory.value.findIndex((c) => c.id === chat.id)
  if (idx >= 0) {
    chatHistory.value.splice(idx, 1)
    if (activeChatId.value === chat.id) {
      const next = chatHistory.value[0]
      activeChatId.value = next?.id ?? 1
      if (!next) hasUserSelectedFromHistory.value = false
    }
    delete chatContentMap[chat.id]
    ElMessage.success('删除成功')
  }
  closeDeleteConfirm()
}


onMounted(async () => {
  try {
    const pid = projectId.value
    if (pid) {
      try {
        let payload: unknown = await getActiveProject()
        const ctx = extractProjectWorkspaceContext(payload)
        const activeId = ctx.id != null ? String(ctx.id) : null
        if (activeId !== String(pid)) {
          payload = await switchProject(pid)
        }
        applyWorkspaceProjectFromApi(payload)
      } catch (_) {
        try {
          const switched = await switchProject(pid)
          applyWorkspaceProjectFromApi(switched as unknown)
        } catch (__) {
          resetWorkspaceProjectContext()
        }
      }
    } else {
      await loadActiveProjectKeywords()
    }
    applyHubProjectSnapshot(pid || null)
    loadLoginUserInfo()
    await initSelectedAgentFromStorage()
    await Promise.all([loadConversations(), loadMatrixData()])
  } finally {
    workspaceInitialLoading.value = false
    try {
      sessionStorage.removeItem(WORKSPACE_HUB_ENTRY_LOADING_KEY)
    } catch {
      /* ignore */
    }
  }
  loadInspirations()
  loadCoinBalance()
  document.fonts.ready.then(() => {
    const faLoaded = document.fonts.check('900 16px "Font Awesome 6 Free"')
    if (!faLoaded) {
      document.documentElement.classList.add('icon-fallback')
    }
  })
})
</script>

<template>
  <div class="workspace-page workspace-fullscreen">
    <Teleport to="body">
      <Transition name="workspace-boot-fade">
        <div
          v-if="workspaceInitialLoading"
          class="workspace-initial-load-overlay"
          aria-busy="true"
          aria-live="polite"
          role="status"
        >
          <div class="workspace-initial-load-card">
            <div class="workspace-initial-load-ring" aria-hidden="true">
              <el-icon :size="40" class="workspace-initial-load-icon is-loading"><Loading /></el-icon>
            </div>
            <p class="workspace-initial-load-title">正在加载工作台</p>
            <p class="workspace-initial-load-sub">同步项目会话与指令矩阵…</p>
          </div>
        </div>
      </Transition>
    </Teleport>
    <div class="workspace-layout workspace-three-col">
      <!-- 左侧：对话历史 -->
      <aside class="panel-left panel-left-chat" :style="{ width: leftPanelWidth + 'px' }">
        <div class="left-back-wrap">
          <button type="button" class="left-back-btn left-back-btn--premium" title="返回项目矩阵列表" @click="goBack">
            <span class="left-back-glass">
              <el-icon :size="20"><ArrowLeft /></el-icon>
            </span>
            <div class="left-back-text-stack">
              <span class="left-back-title-zh">返回项目矩阵列表</span>
              <!-- <span class="left-back-title-en">Switch Project</span> -->
            </div>
          </button>
        </div>
        <div class="left-ip-card">
          <div class="ip-card-inner group">
            <div class="ip-card-header">
              <div class="ip-card-avatar-wrap">
                <div
                  class="ip-card-avatar"
                  :style="projectDisplayAvatarColor ? { background: projectDisplayAvatarColor, color: '#fff' } : undefined"
                >
                  {{ projectDisplayAvatar }}
                </div>
                <div class="ip-card-active-dot"></div>
              </div>
              <div class="ip-card-meta">
                <span class="ip-card-name">{{ projectDisplayName }}</span>
                <div
                  v-if="activeProjectIndustry.trim() || activeProjectStyleTones.trim()"
                  class="ip-card-meta-pills"
                >
                  <span v-if="activeProjectIndustry.trim()" class="ip-card-pill ip-card-pill--track">
                    {{ activeProjectIndustry.trim() }}
                  </span>
                  <span v-if="activeProjectStyleTones.trim()" class="ip-card-pill ip-card-pill--style">
                    {{ activeProjectStyleTones.trim() }}
                  </span>
                </div>
              </div>
            </div>
            <div class="ip-card-tags">
              <div class="ip-card-tags-list">
                <span
                  v-for="(tag, idx) in activeProjectKeywords"
                  :key="idx"
                  class="ip-tag"
                  :class="'ip-tag--slot-' + (idx % 4)"
                ># {{ tag }}</span>
              </div>
            </div>
          </div>
        </div>

        <div class="left-new-chat-wrap">
          <button type="button" class="btn-new-chat" @click="onNewChat">
            <el-icon :size="16"><CirclePlus /></el-icon>
            <span>创建新会话</span>
          </button>
        </div>

        <div class="chat-history">
          <div class="chat-history-title">历史对话</div>
          <div
            ref="chatHistoryScrollRef"
            class="chat-history-scroll"
            @scroll.passive="onChatHistoryScroll"
          >
            <template v-if="Object.keys(groupedHistory).length > 0">
              <div v-for="(chats, date) in groupedHistory" :key="date" class="history-group">
                <!-- 分组日期：左对齐，无两侧线 -->
                <div class="history-date-sticky">
                  <span class="history-date-text">{{ date }}</span>
                </div>
                <TransitionGroup name="list" tag="div" class="history-list">
                  <div
                    v-for="chat in chats"
                    :key="chat.id"
                    :class="['history-item-wrap', 'group', { 'history-item-active': String(activeChatId) === String(chat.id) || (pendingSidebarHighlightId != null && String(pendingSidebarHighlightId) === String(chat.id)) }]"
                    @click="selectConversation(chat)"
                  >
                    <div class="history-item-row-bottom">
                      <span class="history-item-title">{{ chat.title }}</span>
                    </div>
                    <div class="history-item-row-top">
                      <div class="history-item-tag-group">
                        <el-icon :size="12" class="history-item-tag-lead-icon"><ChatRound /></el-icon>
                        <span
                          v-if="chat.agent_name"
                          class="history-item-agent-tag"
                          :style="{ background: getAgentTagColor(chat.agent_name) + '20', color: getAgentTagColor(chat.agent_name) }"
                        >{{ chat.agent_name }}</span>
                      </div>
                      <div class="history-item-meta-right">
                        <span v-if="chat.time_hint" class="history-item-time">{{ chat.time_hint }}</span>
                        <button type="button" class="history-item-more" @click.stop="toggleHistoryMenu(chat.id, $event)">
                          <el-icon :size="14" class="history-item-more-icon"><MoreFilled /></el-icon>
                        </button>
                      </div>
                    </div>
                  </div>
                </TransitionGroup>
              </div>
              <div
                v-if="hasMoreConversations && !conversationsLoading"
                class="chat-history-load-more"
              >
                <button
                  type="button"
                  class="btn-load-more-history"
                  :disabled="conversationsLoadingMore"
                  @click="loadConversations(true)"
                >
                  <el-icon v-if="conversationsLoadingMore" class="is-loading"><Loading /></el-icon>
                  <template v-else>加载更多</template>
                </button>
              </div>
            </template>
            <div v-else class="chat-history-empty">
              <template v-if="conversationsLoading">
                <el-icon :size="40" class="chat-history-empty-icon is-loading"><Loading /></el-icon>
                <p class="chat-history-empty-text">加载中...</p>
              </template>
              <template v-else>
                <el-icon :size="40" class="chat-history-empty-icon"><Folder /></el-icon>
                <p class="chat-history-empty-text">暂无历史记录</p>
              </template>
            </div>
          </div>
        </div>
        <Teleport to="body">
          <div
            v-if="historyOpenMenuId"
            class="history-delete-menu-overlay"
            @click="closeHistoryMenu"
          />
          <div
            v-if="historyOpenMenuId"
            class="history-delete-menu history-delete-menu-teleported"
            :style="{ top: historyDeleteMenuPosition.top + 'px', right: historyDeleteMenuPosition.right + 'px' }"
          >
            <button
              type="button"
              class="history-delete-btn"
              @click.stop="onDeleteFromMenu"
            >
              <el-icon :size="14"><Delete /></el-icon>
              删除记录
            </button>
          </div>
          <transition name="delete-confirm-fade">
            <div
              v-if="deleteConfirmOpen"
              class="delete-confirm-overlay"
              @click.self="closeDeleteConfirm"
            >
              <transition name="delete-confirm-pop" appear>
                <div class="delete-confirm-modal">
                  <button
                    type="button"
                    class="delete-confirm-close"
                    @click="closeDeleteConfirm"
                  >
                    <el-icon :size="20"><Close /></el-icon>
                  </button>
                  <div class="delete-confirm-icon-wrap">
                    <el-icon :size="34"><Delete /></el-icon>
                  </div>
                  <h3 class="delete-confirm-title">确定要彻底删除吗？</h3>
                  <p class="delete-confirm-desc">
                    您正在尝试移除 <b>「{{ deleteTargetChat?.title || '未命名对话存档' }}」</b>。<br>
                    此操作将同步销毁当前记录下的历史产出，不可撤销。
                  </p>
                  <div class="delete-confirm-actions">
                    <button type="button" class="delete-confirm-btn cancel" @click="closeDeleteConfirm">
                      我再想想
                    </button>
                    <button type="button" class="delete-confirm-btn danger" @click="confirmDeleteChat">
                      确认删除
                    </button>
                  </div>
                </div>
              </transition>
            </div>
          </transition>
        </Teleport>

        <div class="left-footer">
          <div class="compute-card">
            <div class="compute-profile">
              <div class="compute-profile-left">
                <div class="compute-avatar-wrap">
                  <img
                    v-if="loginUserInfo?.avatar"
                    :src="loginUserInfo.avatar"
                    alt=""
                    class="compute-avatar-img"
                  />
                  <div
                    v-else
                    class="compute-avatar"
                  >
                    {{ (loginUserInfo?.nickname || '用').slice(0, 1) }}
                  </div>
                  <span v-if="levelBadgeClass" class="compute-avatar-level" :class="levelBadgeClass">
                    <el-icon :size="12"><GoldMedal /></el-icon>
                  </span>
                </div>
                <div class="compute-profile-info">
                  <span class="compute-name">{{ loginUserInfo?.nickname || '体验用户' }}</span>
                  <div class="compute-profile-badges">
                    <button
                      v-if="isVipExpiredState"
                      type="button"
                      class="compute-badge compute-badge-expired"
                      @click="router.push('/asset-center')"
                    >
                      {{ levelBadgeText }}
                    </button>
                    <span v-else class="compute-badge" :class="levelBadgeClass">{{ levelBadgeText }}</span>
                  </div>
                </div>
              </div>
              <button
                type="button"
                class="compute-balance-inline"
                title="查看算力明细"
                @click="openComputeDetailModal"
              >
                <span class="compute-balance-inline-label">算力余额</span>
                <span class="compute-balance-inline-num">{{
                  displayCoinBalance != null ? displayCoinBalance.toLocaleString() : '—'
                }}</span>
              </button>
            </div>
          </div>
        </div>
      </aside>

      <!-- 中间：主创作区 -->
      <main class="panel-main panel-main-new">
        <header class="main-chat-header main-chat-header--premium">
          <!-- 左侧：收回/弹出工作流 + 当前任务胶囊 -->
          <div class="header-left-cluster">
            <button
              type="button"
              class="header-tool-chip header-tool-chip--return-workflow"
              :class="{ 'is-active': showMatrixInline }"
              :disabled="isSidebarHistoryEmpty"
              :title="
                isSidebarHistoryEmpty
                  ? '暂无历史对话'
                  : showMatrixInline
                    ? '点击收回工作流，回到对话区'
                    : '点击弹出工作流矩阵'
              "
              @click="onReturnToWorkflow"
            >
              <ChevronUp
                v-if="showMatrixInline"
                :size="16"
                :stroke-width="2"
                class="header-tool-chip-lucide"
                aria-hidden="true"
              />
              <ChevronDown
                v-else
                :size="16"
                :stroke-width="2"
                class="header-tool-chip-lucide"
                aria-hidden="true"
              />
              <span>{{ showMatrixInline ? '收回工作流' : '弹出工作流' }}</span>
            </button>
            <div class="header-task-pill header-task-pill--workspace" title="当前智能体">
              <el-icon :size="16" class="header-task-pill__icon"><MagicStick /></el-icon>
              <span class="header-task-pill__label">当前AI任务</span>
              <span class="header-task-pill__divider" aria-hidden="true" />
              <span class="header-task-pill__title">{{ displayAgentName || '请选择智能体' }}</span>
            </div>
          </div>
          <div class="header-center-rail" role="toolbar" aria-label="侧栏能力">
            <button
              type="button"
              class="header-tool-chip header-tool-chip--monitor"
              title="对标账号监控"
              :class="{ 'is-active': workspaceDrawerVisible && workspaceDrawerTab === 'monitor' }"
              @click="openWorkspaceDrawer('monitor')"
            >
              <Radar :size="16" :stroke-width="2" class="header-tool-chip-lucide" aria-hidden="true" />
              <span>对标账号监控</span>
            </button>
            <button
              type="button"
              class="header-tool-chip header-tool-chip--extract"
              @click="openQuickToolModal('extractor')"
            >
              <el-icon :size="16"><Link /></el-icon>
              <span>提取文案</span>
            </button>
            <button
              type="button"
              class="header-tool-chip header-tool-chip--refine"
              :class="{ 'is-active': workspaceDrawerVisible && workspaceDrawerTab === 'refine' }"
              @click="openWorkspaceDrawer('refine')"
            >
              <el-icon :size="16"><EditPen /></el-icon>
              <span>文案精炼</span>
            </button>
            <button
              type="button"
              class="header-tool-chip header-tool-chip--inspiration"
              :class="{ 'is-active': workspaceDrawerVisible && workspaceDrawerTab === 'inspiration' }"
              @click="openWorkspaceDrawer('inspiration')"
            >
              <Lightbulb :size="16" :stroke-width="2" class="header-tool-chip-lucide" aria-hidden="true" />
              <span>灵感碎片</span>
            </button>
            <button
              type="button"
              class="header-tool-chip header-tool-chip--trends"
              :class="{ 'is-active': workspaceDrawerVisible && workspaceDrawerTab === 'trends' }"
              @click="openWorkspaceDrawer('trends')"
            >
              <el-icon :size="16"><TrendCharts /></el-icon>
              <span>蹭热点</span>
            </button>
            <button
              type="button"
              class="header-tool-chip header-tool-chip--production"
              title="排产看板"
              :class="{ 'is-active': workspaceDrawerVisible && workspaceDrawerTab === 'pipeline' }"
              @click="openProductionBoard"
            >
              <LayoutDashboard :size="16" :stroke-width="2" class="header-tool-chip-lucide" aria-hidden="true" />
              <span>排产看板</span>
            </button>
          </div>
          <!-- <div class="header-right-solo"> -->
            <!-- <div class="engine-status-premium" title="引擎状态">
              <span class="status-light-core" aria-hidden="true"></span>
              <span class="engine-status-premium-text">AI引擎已准备就绪</span>
            </div> -->
          <!-- </div> -->
        </header>
        <div
          ref="mainScrollRef"
          class="main-scroll"
          :class="{ 'main-scroll-matrix': showMatrixInline }"
          @scroll.passive="onMainScroll"
        >
          <div class="main-inner" :class="{ 'main-inner-matrix': showMatrixInline }">
            <!-- 有对话内容、或用户已选中创作记录时显示对话区（选中后隐藏自研核心工作流） -->
            <div
              v-if="
                displayMessages.length ||
                  (generateLoading && generatingUserInput) ||
                  hasUserSelectedFromHistory ||
                  workflowMatrixUserDismissed
              "
              class="chat-switch-pane"
              :class="{ 'is-switching': isSwitchingConversation }"
            >
              <!-- 空对话页：从工作流点击进入且尚无消息时显示 -->
              <div
                v-if="!displayMessages.length && !(generateLoading && generatingUserInput)"
                class="greeting-section greeting-section-brand greeting-empty-chat"
                :class="{ 'greeting-launchpad-centered': !!displayAgentName }"
              >
                <!-- logo 区 -->
                <div class="greeting-brand-icon" :class="{ 'greeting-brand-icon-launchpad': !!displayAgentName }">
                  <component
                    v-if="displayAgentName"
                    :is="displayAgentIcon"
                    :size="56"
                    :stroke-width="1.75"
                    class="greeting-launchpad-icon-inner matrix-lucide-icon matrix-lucide-icon--greeting"
                    aria-hidden="true"
                  />
                  <img v-else :src="brandLogoUrl" alt="" class="greeting-brand-img" />
                </div>
                <template v-if="!displayAgentName">
                  <h1 class="greeting-brand-title">SOURCE-FIRE</h1>
                  <p class="greeting-empty-slogan">火 源 A I 引 擎 全 力 驱 动</p>
                  <p class="greeting-empty-slogan">助 您 生 成 爆 款 内 容</p>
                </template>
                <!-- 图2：已连接状态区 -->
                <div v-if="displayAgentName" class="greeting-connected-block">
                  <h2 class="greeting-connected-title">
                    已连接：<span class="greeting-connected-agent-name">{{ displayAgentName }}</span>
                  </h2>
                  <div class="greeting-connected-subtitle-wrap">
                    <p v-if="agentGreetingSubtitle" class="greeting-connected-subtitle-text">{{ agentGreetingSubtitle }}</p>
                    <p v-else class="greeting-connected-status">CONNECTING TO SOURCEFIRE AI CORE ENGINE...</p>
                  </div>
                </div>
              </div>
              <template v-for="(msg, idx) in displayMessages" :key="idx">
                <div v-if="msg.role === 'user'" class="chat-message chat-message-user">
                  <div class="chat-message-header">
                    <span class="chat-message-label">You</span>
                    <div
                      class="chat-message-avatar chat-avatar-ip"
                      :style="projectDisplayAvatarColor ? { background: projectDisplayAvatarColor, color: '#fff' } : undefined"
                    >
                      {{ projectDisplayAvatar }}
                    </div>
                  </div>
                  <div class="chat-message-bubble">{{ msg.content }}</div>
                </div>
                <div v-else class="chat-message chat-message-assistant">
                  <div class="chat-message-header">
                    <div
                      v-if="projectDisplayAvatarColor"
                      class="chat-message-avatar chat-avatar-ai chat-avatar-ai-tint"
                      :style="{ background: projectDisplayAvatarColor, color: '#fff' }"
                    >
                      {{ projectDisplayAvatar }}
                    </div>
                    <div v-else class="chat-message-avatar chat-avatar-ai">
                      <el-icon :size="14"><Cpu /></el-icon>
                    </div>
                    <span class="chat-message-label chat-message-label-ai">{{ displayAgentName || projectDisplayName }}</span>
                  </div>
                  <div class="chat-message-bubble-wrap">
                    <div class="chat-message-bubble ai-content-rich" :style="aiContentRichThemeStyle">
                      <div class="ai-markdown-body" v-html="renderMarkdown(msg.content)"></div>
                      <span
                        v-if="isLiveStreamingAssistant(idx)"
                        class="stream-typewriter-cursor"
                        aria-hidden="true"
                      />
                    </div>
                    <button
                      type="button"
                      class="chat-message-edit-btn"
                      :class="{ 'is-referenced': outputPanelReferencedMessageIndex === idx }"
                      @click.stop="toggleOutputPanelFromAssistantMessage(idx)"
                    >
                      <el-icon :size="14"><Edit /></el-icon>
                      {{ outputPanelReferencedMessageIndex === idx && outputPanelHasContent ? '取消引用' : '编辑' }}
                    </button>
                  </div>
                </div>
              </template>
            </div>
            <!-- 无内容时显示操盘大屏（图1 样式） -->
            <div v-else class="matrix-inline-wrap">
              <div v-if="matrixLoading" class="matrix-skeleton-wrap" aria-hidden="true">
                <div class="matrix-section-bento">
                  <div class="matrix-section-head-bento matrix-section-head-core-ref">
                    <div class="matrix-skeleton-pill-orange"></div>
                    <div class="matrix-skeleton-head-line matrix-skeleton-head-line-core"></div>
                  </div>
                  <div class="matrix-workflow-grid-bento-scroll">
                    <div class="matrix-workflow-grid-bento">
                      <div v-for="i in 5" :key="`workflow-skeleton-${i}`" class="matrix-workflow-skeleton-card">
                        <div class="matrix-workflow-skeleton-num" aria-hidden="true">{{ String(i).padStart(2, '0') }}</div>
                        <div class="matrix-workflow-skeleton-header-row">
                          <div class="matrix-workflow-skeleton-icon"></div>
                          <div class="matrix-workflow-skeleton-cat"></div>
                        </div>
                        <div class="matrix-workflow-skeleton-title"></div>
                        <div class="matrix-workflow-skeleton-desc"></div>
                      </div>
                    </div>
                  </div>
                </div>
                <div class="matrix-section-others-bento">
                  <div class="matrix-section-top-divider"></div>
                  <div class="matrix-ext-tab-bar matrix-ext-tab-bar-skeleton" aria-hidden="true">
                    <div v-for="n in 5" :key="`sk-tab-${n}`" class="matrix-ext-tab-skeleton"></div>
                  </div>
                  <div class="matrix-others-grid-bento">
                    <div v-for="i in 6" :key="`others-skeleton-${i}`" class="matrix-ext-skeleton-card">
                      <div class="matrix-ext-skeleton-head">
                        <div class="matrix-ext-skeleton-icon"></div>
                        <div class="matrix-ext-skeleton-title"></div>
                      </div>
                      <div class="matrix-ext-skeleton-tags">
                        <span></span><span></span><span></span>
                      </div>
                      <div class="matrix-ext-skeleton-desc"></div>
                    </div>
                  </div>
                </div>
              </div>
              <template v-else>
                <!-- 区域 A：核心自研生产流（参考 HTML 1:1） -->
                <div class="matrix-section-bento">
                  <div class="matrix-section-head-bento matrix-section-head-core-ref">
                    <span class="matrix-section-pill-orange" aria-hidden="true" />
                    <h2 class="matrix-section-title-core-ref">SOURCEFIRE AI 核心生产流</h2>
                  </div>
                  <div class="matrix-workflow-grid-bento-scroll">
                    <div class="matrix-workflow-grid-bento">
                      <div
                        v-for="(w, idx) in matrixWorkflows"
                        :key="w.id"
                        class="matrix-workflow-bento-card"
                        :class="{ 'is-active': selectedAgent?.name === w.title }"
                        @click="onMatrixCardClick(w)"
                      >
                        <div class="matrix-workflow-bento-num" aria-hidden="true">{{ String(idx + 1).padStart(2, '0') }}</div>
                        <div class="matrix-workflow-bento-stack">
                          <div class="matrix-workflow-bento-header-row">
                            <div
                              class="matrix-workflow-bento-icon"
                              :style="{
                                backgroundColor: workflowCardLightBg(w.color),
                                color: w.color || '#f97316',
                                borderColor: 'rgba(0,0,0,0.03)',
                              }"
                            >
                              <component :is="w.icon" :size="20" :stroke-width="2" class="matrix-lucide-icon" aria-hidden="true" />
                            </div>
                            <span
                              v-if="w.agent_type_name"
                              class="matrix-workflow-category-name"
                              :style="{ color: w.color || '#f97316' }"
                            >{{ w.agent_type_name }}</span>
                          </div>
                          <div class="matrix-workflow-bento-body">
                            <div class="matrix-workflow-bento-title">{{ w.title }}</div>
                            <div class="matrix-workflow-bento-desc">{{ w.desc }}</div>
                          </div>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
                <!-- 区域 B：指令分类 Tab + 扩展卡片 -->
                <div class="matrix-section-others-bento">
                  <!-- <div class="matrix-section-top-divider"></div> -->
                  <div class="matrix-ext-tab-bar" role="tablist" aria-label="指令分类">
                    <button
                      v-for="tab in matrixExtensionTabs"
                      :key="tab"
                      type="button"
                      role="tab"
                      class="matrix-ext-tab"
                      :class="{ active: matrixExtensionActiveTab === tab }"
                      :aria-selected="matrixExtensionActiveTab === tab"
                      @click="matrixExtensionActiveTab = tab"
                    >
                      {{ tab }}
                    </button>
                  </div>
                  <div class="matrix-others-scroll-wrap">
                    <div v-if="filteredMatrixOthers.length === 0" class="matrix-ext-empty">
                      该分类下暂无指令
                    </div>
                    <div v-else class="matrix-others-grid-bento">
                      <div
                        v-for="(t, i) in filteredMatrixOthers"
                        :key="t.id"
                        class="matrix-ext-card"
                        :class="{ 'is-active': selectedAgent?.name === t.title }"
                        @click="onMatrixCardClick(t)"
                      >
                        <div class="matrix-ext-tool-header">
                          <div class="matrix-ext-icon-circle" :style="{ color: t.color }">
                            <component :is="t.icon" :size="22" :stroke-width="2" class="matrix-lucide-icon" aria-hidden="true" />
                          </div>
                          <h3 class="matrix-ext-tool-title">{{ t.title }}</h3>
                        </div>
                        <div class="matrix-ext-tag-stack">
                          <span
                            v-for="(tag, idx) in t.tags"
                            :key="`${t.id}-${idx}-${tag}`"
                            class="matrix-ext-tag"
                            :style="matrixTagStyle(idx, i)"
                          >{{ tag }}</span>
                        </div>
                        <p class="matrix-ext-desc">{{ t.desc }}</p>
                      </div>
                    </div>
                  </div>
                </div>
              </template>
            </div>
          </div>
        </div>

        <!-- 底部输入框（操盘大屏时隐藏，其他页面显示） -->
        <div v-if="!showMatrixInline" class="input-section input-section-bottom">
          <div class="workspace-quick-tools-stack">
            <div
              v-if="generateLoading"
              class="input-engine-chip"
              role="status"
              aria-live="polite"
              aria-busy="true"
            >
              <div class="input-engine-chip__body">
                <el-icon :size="16" class="input-engine-chip__cpu"><Cpu /></el-icon>
                <span class="input-engine-chip__main">{{ inputEngineChipMain }}</span>
                <div class="input-engine-chip__mini-track" aria-hidden="true">
                  <div
                    class="input-engine-chip__mini-fill"
                    :class="streamingContent ? 'is-streaming' : 'is-pending'"
                  />
                </div>
                <span class="input-engine-chip__caps">{{ inputEngineChipCaps }}</span>
              </div>
            </div>
            <div class="input-bar">
              <textarea
                ref="inputFieldRef"
                v-model="inputText"
                class="input-field"
                placeholder="输入创作需求，或先使用上方工具准备素材..."
                rows="1"
                :disabled="generateLoading"
                @keydown.enter.exact.prevent="onReconstruct"
              />
              <button
                type="button"
                class="input-send-btn"
                :disabled="generateLoading"
                @click="onReconstruct"
              >
                <el-icon v-if="generateLoading" :size="16" class="is-loading"><Loading /></el-icon>
                <template v-else>
                  <span>立即生成</span>
                  <el-icon :size="16"><Promotion /></el-icon>
                </template>
              </button>
            </div>
          </div>
          <p class="input-hint">致敬每一位疯狂到相信自己可以改变世界的人</p>
        </div>
        <!-- 快捷工具弹层须始终挂载：矩阵大屏时输入区 v-if 为 false，否则首次点击「提取文案」无 Teleport 不显示 -->
        <Teleport to="body">
          <div
            v-if="quickToolModal"
            class="quick-tool-modal-overlay"
            @click.self="closeQuickToolModal"
          >
            <div class="quick-tool-modal-card" @click.stop>
              <div class="quick-tool-modal-header">
                <div class="quick-tool-header-main">
                  <span class="quick-tool-modal-title">{{ quickToolTitles[quickToolModal] }}</span>
                  <span
                    class="quick-tool-status-badge"
                    :class="{ 'is-loading-blink': quickToolLoading }"
                  >
                    {{ quickToolLoading ? '数据解析中' : '接口已就绪' }}
                  </span>
                </div>
                <button type="button" class="quick-tool-close-btn" aria-label="关闭" @click="closeQuickToolModal">
                  <el-icon :size="18"><Close /></el-icon>
                </button>
              </div>
              <div class="quick-tool-modal-body">
                <template v-if="quickToolModal === 'extractor'">
                  <div class="quick-tool-url-stack">
                    <div class="quick-tool-input-relative quick-tool-input-relative-clip">
                      <input
                        v-model="extractTargetUrl"
                        type="text"
                        class="quick-tool-url-field"
                        placeholder="请粘贴短视频分享链接..."
                        autocomplete="off"
                        :disabled="quickToolLoading"
                      />
                      <div v-if="quickToolLoading" class="quick-tool-scanner-line" aria-hidden="true" />
                    </div>
                    <button
                      type="button"
                      class="quick-tool-execute-btn"
                      :class="{ 'quick-tool-btn-shimmer': quickToolLoading }"
                      :disabled="quickToolLoading"
                      @click="runQuickToolAction"
                    >
                      <template v-if="!quickToolLoading">解析并提取</template>
                      <span v-else class="quick-tool-btn-loading-inner">
                        <el-icon :size="18" class="quick-tool-spin-icon"><Loading /></el-icon>
                        正在解析文案
                        <span class="quick-tool-dot-loading" aria-hidden="true">
                          <span>.</span><span>.</span><span>.</span>
                        </span>
                      </span>
                    </button>
                    <div v-if="quickToolLoading" class="quick-tool-processing-feedback">
                      <div class="quick-tool-progress-track">
                        <div class="quick-tool-progress-fill" />
                      </div>
                      <p class="quick-tool-status-hint">
                        正在抓取云端视频流进行多模态文本转译...
                      </p>
                    </div>
                  </div>
                  <div v-if="extractResultContent" class="quick-tool-result quick-tool-result-success">
                    <div class="quick-tool-preview-header">文本提取成功</div>
                    <div class="quick-tool-preview-text">{{ extractResultContent }}</div>
                    <button type="button" class="quick-tool-use-btn" @click="adoptExtractedCaptionToInput">
                      采纳并填入创作框
                    </button>
                  </div>
                </template>
                <template v-else-if="quickToolModal === 'violation'">
                  <p class="quick-tool-modal-hint">基于最新平台敏感词库进行语义扫描（演示）</p>
                  <div class="quick-tool-input-relative">
                    <textarea
                      v-model="violationCheckText"
                      class="quick-tool-url-field quick-tool-textarea"
                      placeholder="请在此粘贴需要检测的视频文案草稿..."
                      :disabled="quickToolLoading"
                    />
                    <div
                      v-if="quickToolLoading"
                      class="quick-tool-scanner-line quick-tool-scanner-full-h"
                      aria-hidden="true"
                    />
                  </div>
                  <button
                    type="button"
                    class="quick-tool-execute-btn quick-tool-execute-dark"
                    :class="{ 'quick-tool-btn-shimmer': quickToolLoading }"
                    :disabled="quickToolLoading"
                    @click="runQuickToolAction"
                  >
                    {{ quickToolLoading ? '正在对比专业词库...' : '深度扫描' }}
                  </button>
                  <div v-if="violationCheckResult" class="quick-tool-result quick-tool-result-warning">
                    <div class="quick-tool-preview-header">扫描报告 (发现 {{ violationFoundCount }} 个风险点)</div>
                    <div class="quick-tool-violation-html" v-html="violationHighlightedHtml" />
                    <div class="quick-tool-diag-tags">
                      <span class="quick-tool-d-tag">高风险: 广告法违规</span>
                      <span class="quick-tool-d-tag">中风险: 平台诱导</span>
                    </div>
                  </div>
                </template>
                <template v-else-if="quickToolModal === 'bgm'">
                  <div class="quick-tool-url-stack">
                    <div class="quick-tool-input-relative quick-tool-input-relative-clip">
                      <input
                        v-model="bgmTargetUrl"
                        type="text"
                        class="quick-tool-url-field"
                        placeholder="粘贴链接，系统将自动提取音轨并识别BGM..."
                        autocomplete="off"
                        :disabled="quickToolLoading"
                      />
                      <div v-if="quickToolLoading" class="quick-tool-scanner-line" aria-hidden="true" />
                    </div>
                    <button
                      type="button"
                      class="quick-tool-execute-btn quick-tool-execute-purple"
                      :class="{ 'quick-tool-btn-shimmer': quickToolLoading }"
                      :disabled="quickToolLoading"
                      @click="runQuickToolAction"
                    >
                      {{ quickToolLoading ? '正在提取音轨指纹...' : '解析背景音乐' }}
                    </button>
                  </div>
                  <div v-if="bgmResult" class="quick-tool-result quick-tool-result-bgm">
                    <div class="quick-tool-preview-header">音乐指纹识别结果</div>
                    <div class="quick-tool-bgm-info">
                      <div class="quick-tool-bgm-disk-wrap">
                        <div class="quick-tool-bgm-disk">
                          <el-icon :size="22" class="quick-tool-bgm-spin"><Odometer /></el-icon>
                        </div>
                      </div>
                      <div>
                        <p class="quick-tool-bgm-title">{{ bgmResult.name }}</p>
                        <p class="quick-tool-bgm-author">{{ bgmResult.author }}</p>
                      </div>
                    </div>
                    <button type="button" class="quick-tool-use-btn" @click="copyBgmToInput">引用音乐名到脚本</button>
                  </div>
                </template>
              </div>
            </div>
          </div>
        </Teleport>
      </main>

      <!-- 右侧固定栏已改为抽屉，避免小屏挤压中间对话区 -->
      <el-drawer
        v-model="workspaceDrawerVisible"
        :title="workspaceDrawerAriaTitle"
        direction="rtl"
        :size="workspaceDrawerWidth"
        class="workspace-side-drawer"
        :class="{
          'workspace-side-drawer--trends': workspaceDrawerTab === 'trends',
          'workspace-side-drawer--inspiration': workspaceDrawerTab === 'inspiration',
          'workspace-side-drawer--refine': workspaceDrawerTab === 'refine',
          'workspace-side-drawer--monitor': workspaceDrawerTab === 'monitor',
          'workspace-side-drawer--pipeline': workspaceDrawerTab === 'pipeline',
        }"
        :show-close="false"
        append-to-body
      >
        <template #header="{ titleId, titleClass, close }">
          <div
            class="workspace-drawer-header-row"
            :class="{ 'workspace-drawer-header-row--monitor': workspaceDrawerTab === 'monitor' }"
          >
            <div
              class="workspace-drawer-header-row__main"
              :class="{ 'workspace-drawer-header-row__main--monitor': workspaceDrawerTab === 'monitor' }"
            >
              <div v-if="workspaceDrawerTab === 'trends'" class="workspace-drawer-trends-head">
                <TrendingUp
                  :size="24"
                  :stroke-width="2.25"
                  class="workspace-drawer-trends-head-icon"
                  aria-hidden="true"
                />
                <div class="workspace-drawer-trends-head-main">
                  <h2 :id="titleId" :class="[titleClass, 'workspace-drawer-trends-heading']">全网实时热点榜</h2>
                  <div class="hot-trends-live-pill">
                    <span class="hot-trends-live-dot" aria-hidden="true" />
                    <span class="hot-trends-live-text">Live Data</span>
                  </div>
                </div>
              </div>
              <div
                v-else-if="workspaceDrawerTab === 'inspiration'"
                class="workspace-drawer-trends-head workspace-drawer-trends-head--inspiration"
              >
                <button
                  v-if="inspirationCaptureMode"
                  type="button"
                  class="insp-drawer-back-btn"
                  aria-label="返回灵感列表"
                  @click="inspirationCaptureMode = false"
                >
                  <LucideArrowLeft :size="20" :stroke-width="2.25" aria-hidden="true" />
                </button>
                <Sparkles
                  v-if="inspirationCaptureMode"
                  :size="24"
                  :stroke-width="2.25"
                  class="workspace-drawer-trends-head-icon"
                  aria-hidden="true"
                />
                <Lightbulb
                  v-else
                  :size="24"
                  :stroke-width="2.25"
                  class="workspace-drawer-trends-head-icon"
                  aria-hidden="true"
                />
                <div class="workspace-drawer-trends-head-main">
                  <h2 :id="titleId" :class="[titleClass, 'workspace-drawer-trends-heading']">
                    <template v-if="inspirationCaptureMode">灵感捕捉舱</template>
                    <template v-else>
                      灵感库管理<span class="workspace-drawer-insp-count">({{ inspirationTotal || inspirations.length }})</span>
                    </template>
                  </h2>
                  <div class="hot-trends-live-pill">
                    <span class="hot-trends-live-dot" aria-hidden="true" />
                    <span class="hot-trends-live-text">{{
                      inspirationCaptureMode ? 'Live Capture' : 'Live Inspo'
                    }}</span>
                  </div>
                </div>
              </div>
              <div v-else-if="workspaceDrawerTab === 'refine'" class="workspace-drawer-trends-head">
                <PenLine
                  :size="24"
                  :stroke-width="2.25"
                  class="workspace-drawer-trends-head-icon"
                  aria-hidden="true"
                />
                <div class="workspace-drawer-trends-head-main">
                  <h2 :id="titleId" :class="[titleClass, 'workspace-drawer-trends-heading']">文案精炼</h2>
                  <div class="hot-trends-live-pill">
                    <span class="hot-trends-live-dot" aria-hidden="true" />
                    <span class="hot-trends-live-text">Live Refine</span>
                  </div>
                </div>
              </div>
              <div
                v-else-if="workspaceDrawerTab === 'monitor'"
                class="workspace-drawer-monitor-header-bar"
              >
                <div class="workspace-drawer-monitor-head">
                  <div class="workspace-drawer-monitor-icon-box" aria-hidden="true">
                    <Monitor :size="16" :stroke-width="2.25" />
                  </div>
                  <h2 :id="titleId" :class="[titleClass, 'workspace-drawer-monitor-heading']">
                    同行对标情报中心
                  </h2>
                </div>
                <div class="monitor-header-search-row">
                  <input
                    v-model="newMonitorLink"
                    type="text"
                    class="monitor-header-search-input"
                    placeholder="在这里填写账号链接，然后点击关注"
                    autocomplete="off"
                    :disabled="monitorAddSubmitting"
                    @keyup.enter="confirmMonitorAdd"
                  />
                  <button
                    type="button"
                    class="monitor-header-follow-btn"
                    :disabled="monitorAddSubmitting"
                    @click="confirmMonitorAdd"
                  >
                    {{ monitorAddSubmitting ? '提交中…' : '关注' }}
                  </button>
                </div>
              </div>
              <div v-else-if="workspaceDrawerTab === 'pipeline'" class="workspace-drawer-trends-head">
                <LucideList
                  :size="24"
                  :stroke-width="2.25"
                  class="workspace-drawer-trends-head-icon"
                  aria-hidden="true"
                />
                <div class="workspace-drawer-trends-head-main">
                  <h2 :id="titleId" :class="[titleClass, 'workspace-drawer-trends-heading']">
                    排产中枢 (Production Control)
                  </h2>
                  <div class="hot-trends-live-pill">
                    <span class="hot-trends-live-dot" aria-hidden="true" />
                    <span class="hot-trends-live-text">Live Pipeline</span>
                  </div>
                  <div class="pipeline-scope-switch" role="group" aria-label="任务范围">
                    <button
                      type="button"
                      class="pipeline-scope-switch-btn"
                      :class="{ 'is-active': pipelineScope === 'all' }"
                      @click="setPipelineScope('all')"
                    >
                      全部
                    </button>
                    <button
                      type="button"
                      class="pipeline-scope-switch-btn"
                      :class="{ 'is-active': pipelineScope === 'mine' }"
                      @click="setPipelineScope('mine')"
                    >
                      仅我的
                    </button>
                    <button
                      type="button"
                      class="pipeline-scope-switch-btn"
                      @click="pipelineInviteOpen = !pipelineInviteOpen"
                    >
                      协作
                    </button>
                  </div>
                  <div v-if="pipelineInviteOpen" class="pipeline-invite-bar">
                    <input
                      v-model="pipelineInvitePhone"
                      type="tel"
                      class="pipeline-invite-input"
                      placeholder="成员手机号"
                      autocomplete="off"
                    />
                    <select v-model="pipelineInviteRole" class="pipeline-invite-select">
                      <option value="editor">剪辑</option>
                      <option value="operator">运营</option>
                    </select>
                    <button
                      type="button"
                      class="pipeline-invite-submit"
                      :disabled="pipelineInviteSubmitting"
                      @click="submitPipelineMemberInvite"
                    >
                      邀请
                    </button>
                  </div>
                </div>
              </div>
              <span v-else :id="titleId" :class="titleClass" class="workspace-drawer-header-title-fallback">{{
                workspaceDrawerTitle
              }}</span>
            </div>
            <button
              v-if="workspaceDrawerTab === 'refine' && outputPanelHasContent"
              type="button"
              class="workspace-drawer-refine-dismiss-btn"
              aria-label="清空精炼内容"
              title="清空内容"
              @click="clearRefineOutputPanel"
            >
              <X :size="18" :stroke-width="2.25" class="workspace-drawer-refine-dismiss-icon" aria-hidden="true" />
            </button>
            <button
              type="button"
              class="workspace-drawer-retract-btn"
              aria-label="收起抽屉"
              title="收起"
              @click="closeWorkspaceDrawer(close)"
            >
              <ChevronsRight :size="22" :stroke-width="2.25" class="workspace-drawer-retract-btn-icon" aria-hidden="true" />
            </button>
          </div>
        </template>
        <div
          class="workspace-drawer-body"
          :class="{
            'workspace-drawer-body--trends': workspaceDrawerTab === 'trends',
            'workspace-drawer-body--inspiration': workspaceDrawerTab === 'inspiration',
            'workspace-drawer-body--refine': workspaceDrawerTab === 'refine',
            'workspace-drawer-body--monitor': workspaceDrawerTab === 'monitor',
            'workspace-drawer-body--pipeline': workspaceDrawerTab === 'pipeline',
          }"
        >
          <!-- 同行对标情报中心 -->
          <div v-show="workspaceDrawerTab === 'monitor'" class="workspace-drawer-pane workspace-drawer-pane--monitor">
            <div class="monitor-drawer-body">
              <aside class="monitor-list-side">
                <div class="monitor-follow-scroll">
                  <div class="monitor-follow-section-label">我的关注 ({{ monitorAccountRows.length }})</div>
                  <div v-if="monitorListLoading" class="monitor-list-loading">加载中...</div>
                  <p v-else-if="!monitorAccountRows.length" class="monitor-list-empty">
                    暂无对标账号，请在顶部搜索框填写链接并点击「关注」。
                  </p>
                  <template v-else>
                    <div
                      v-for="c in monitorAccountRows"
                      :key="c.id"
                      class="comp-card"
                      role="button"
                      tabindex="0"
                      :class="{ active: activeMonitorAccountId === c.id }"
                      @click="selectMonitorAccount(c.id)"
                      @keydown.enter.prevent="selectMonitorAccount(c.id)"
                    >
                      <div class="comp-avatar-mini">
                        <img v-if="c.avatar" :src="c.avatar" :alt="c.name" class="comp-avatar-img" />
                        <span v-else class="comp-avatar-fallback" aria-hidden="true">{{ c.name.slice(0, 1) }}</span>
                      </div>
                      <div class="comp-card-text">
                        <div class="comp-card-name">{{ c.name }}</div>
                      </div>
                      <span v-if="activeMonitorAccountId === c.id" class="comp-card-active-dot" aria-hidden="true" />
                    </div>
                  </template>
                </div>
              </aside>
              <div class="monitor-main-column">
                <main class="monitor-main-scroll">
                  <!-- 未选中或提交关注中：雷达空状态 / 提交态 -->
                  <div
                    v-if="!monitorMainDetailReady || monitorAddSubmitting"
                    class="monitor-default-page"
                  >
                    <div class="monitor-default-empty">
                      <div class="monitor-default-radar-container" aria-hidden="true">
                        <div class="monitor-default-radar-circle" />
                        <div class="monitor-default-radar-circle monitor-default-radar-circle--delay" />
                        <div class="monitor-default-radar-beam" />
                        <Crosshair :size="44" :stroke-width="1.35" class="monitor-default-radar-center-icon" />
                      </div>
                      <h4 class="monitor-default-empty-title">
                        {{ monitorAddSubmitting ? '正在提取博主全貌' : '等待情报注入' }}
                      </h4>
                      <p v-if="!monitorAddSubmitting" class="monitor-default-empty-desc">
                        请在顶部输入您要观测的对标账号链接
                        <span class="monitor-default-empty-warn">
                          ⚠️务必输入抖音主页的账号链接，不是单独的视频链接。
                        </span>
                      </p>
                      <p v-else class="monitor-default-empty-desc monitor-default-empty-desc--submitting">
                        <span class="monitor-default-empty-warn">
                          ⚠️ 务必输入抖音主页的账号链接，而不是单独的视频链接。
                        </span>
                        <span class="monitor-default-empty-scanning">
                          正在基于 SourceFire 情报算法为您实时扫描...
                        </span>
                      </p>
                    </div>
                  </div>
                  <!-- 已选账号：资料 + 作品 -->
                  <template v-else>
                    <div class="monitor-profile-row">
                      <div class="monitor-profile-avatar-wrap">
                        <img
                          v-if="activeMonitorProfile?.avatar"
                          :src="activeMonitorProfile.avatar"
                          :alt="activeMonitorProfile.name"
                          class="monitor-profile-avatar"
                        />
                        <span
                          v-else-if="activeMonitorProfile"
                          class="monitor-profile-avatar-fallback"
                          aria-hidden="true"
                          >{{ activeMonitorProfile.name.slice(0, 1) }}</span
                        >
                      </div>
                      <div class="monitor-profile-meta">
                        <h3 class="monitor-profile-name">{{ activeMonitorProfile?.name }}</h3>
                        <div class="monitor-stat-row">
                          <div class="monitor-stat-pill">
                            <span class="monitor-stat-val monitor-stat-val--blue">{{ activeMonitorProfile?.fans }}</span>
                            <span class="monitor-stat-lab">粉丝量</span>
                          </div>
                          <div class="monitor-stat-pill">
                            <span class="monitor-stat-val">{{ activeMonitorProfile?.followingShort }}</span>
                            <span class="monitor-stat-lab">关注量</span>
                          </div>
                          <div class="monitor-stat-pill">
                            <span class="monitor-stat-val">{{ activeMonitorProfile?.favoritedShort }}</span>
                            <span class="monitor-stat-lab">总获赞量</span>
                          </div>
                        </div>
                      </div>
                      <button
                        v-if="activeMonitorProfile"
                        type="button"
                        class="monitor-refresh-profile-btn"
                        :disabled="monitorProfileRefreshing"
                        @click="onRefreshBenchmarkProfile"
                      >
                        <RefreshCw
                          :size="14"
                          :stroke-width="2.25"
                          class="monitor-refresh-profile-icon"
                          :class="{ 'monitor-refresh-profile-icon--spin': monitorProfileRefreshing }"
                          aria-hidden="true"
                        />
                        刷新
                      </button>
                      <div class="monitor-profile-actions">
                        <button
                          v-if="activeMonitorProfile?.douyinOpenUrl"
                          type="button"
                          class="monitor-douyin-btn"
                          @click="openBenchmarkDouyinProfile"
                        >
                          跳转抖音
                        </button>
                        <button type="button" class="monitor-deep-report-btn" @click="showMonitorDeepReport">
                          IP 深度诊断报告
                        </button>
                        <button
                          v-if="activeMonitorProfile"
                          type="button"
                          class="monitor-cancel-watch-btn"
                          @click="onRemoveBenchmarkAccount(activeMonitorProfile)"
                        >
                          取消监控
                        </button>
                      </div>
                    </div>
                    <div class="monitor-section-head-row">
                      <h4 class="monitor-viral-title">
                        <Flame :size="16" :stroke-width="2.25" class="monitor-viral-flame" aria-hidden="true" />
                        最新爆款监控
                      </h4>
                    </div>
                    <div v-if="monitorVideosLoading && !monitorVideos.length" class="monitor-videos-loading">
                      作品加载中...
                    </div>
                    <p
                      v-else-if="!monitorVideos.length && !monitorVideosLoading"
                      class="monitor-videos-empty"
                    >
                      暂无作品或未配置 TikHub Key，请稍后重试。
                    </p>
                    <div v-else class="video-grid-monitor">
                      <div v-for="v in monitorVideos" :key="v.aweme_id" class="video-item-v">
                        <img
                          v-if="v.cover_url"
                          :src="v.cover_url"
                          alt=""
                          class="video-item-v-cover"
                        />
                        <div class="video-item-v-bottom">
                          <div class="video-item-v-caption">
                            {{ v.desc || '（无文案描述）' }}
                          </div>
                          <div class="video-item-v-stats-rail">
                            <div class="video-item-v-stat-row" title="点赞">
                              <Heart :size="12" :stroke-width="2.25" class="video-item-v-stat-icon" />
                              <span class="video-item-v-stat-num">{{
                                formatMonitorVideoCount(Number(v.digg_count) || 0)
                              }}</span>
                            </div>
                            <div class="video-item-v-stat-row" title="评论">
                              <MessageCircle :size="12" :stroke-width="2.25" class="video-item-v-stat-icon" />
                              <span class="video-item-v-stat-num">{{
                                formatMonitorVideoCount(Number(v.comment_count) || 0)
                              }}</span>
                            </div>
                            <div class="video-item-v-stat-row" title="收藏">
                              <Bookmark :size="12" :stroke-width="2.25" class="video-item-v-stat-icon" />
                              <span class="video-item-v-stat-num">{{
                                formatMonitorVideoCount(Number(v.collect_count) || 0)
                              }}</span>
                            </div>
                            <div class="video-item-v-stat-row" title="转发">
                              <Share2 :size="12" :stroke-width="2.25" class="video-item-v-stat-icon" />
                              <span class="video-item-v-stat-num">{{
                                formatMonitorVideoCount(Number(v.share_count) || 0)
                              }}</span>
                            </div>
                          </div>
                        </div>
                        <div class="video-item-v-overlay">
                          <div class="video-item-v-actions">
                            <button type="button" class="video-item-v-copy-btn" @click.stop="copyMonitorVideoDesc(v)">
                              复制文案
                            </button>
                            <button type="button" class="video-item-v-extract-btn" @click.stop="extractMonitorToRefine(v)">
                              拆解文案
                            </button>
                          </div>
                        </div>
                      </div>
                    </div>
                    <button
                      v-if="monitorVideosHasMore && monitorVideos.length"
                      type="button"
                      class="monitor-videos-more"
                      :disabled="monitorVideosLoading"
                      @click="loadMonitorVideos(false)"
                    >
                      {{ monitorVideosLoading ? '加载中...' : '加载更多' }}
                    </button>
                  </template>
                </main>
              </div>
            </div>
          </div>
          <!-- 排产看板 -->
          <div
            v-show="workspaceDrawerTab === 'pipeline'"
            class="workspace-drawer-pane workspace-drawer-pane--pipeline"
          >
            <div class="pipeline-drawer-scroll">
              <table class="pipeline-table">
                <thead>
                  <tr>
                    <th class="pipeline-th-index">#</th>
                    <th style="width: 92px">创建日期</th>
                    <th style="width: 200px">发布标题</th>
                    <th style="width: 148px">发布话题</th>
                    <th>脚本文案 (预览)</th>
                    <th style="width: 112px">发布时间</th>
                    <th style="width: 112px">负责人组</th>
                    <th style="width: 128px">状态</th>
                    <th class="pipeline-th-action">操作</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="(task, pIdx) in pipelineTasks" :key="task.id" class="pipeline-row">
                    <td class="pipeline-index-cell">{{ String(pIdx + 1).padStart(2, '0') }}</td>
                    <td>
                      <div class="pipeline-time-stack">
                        <span class="pipeline-time-stack-top">{{ task.createDate }}</span>
                        <span class="pipeline-time-stack-bottom">{{ task.createTime }}</span>
                      </div>
                    </td>
                    <td>
                      <div class="pipeline-title-cell">{{ task.publishTitle }}</div>
                    </td>
                    <td>
                      <div class="pipeline-topics-wrap">
                        <span v-for="tag in task.topics" :key="tag" class="pipeline-topic-pill">#{{ tag }}</span>
                      </div>
                    </td>
                    <td>
                      <div class="pipeline-script-preview">{{ task.scriptContent }}</div>
                    </td>
                    <td>
                      <div class="pipeline-time-stack">
                        <span class="pipeline-time-stack-top pipeline-time-stack-top--publish">{{
                          pipelinePublishTableParts(task.publishAt).dateSlash
                        }}</span>
                        <span class="pipeline-time-stack-bottom">{{
                          pipelinePublishTableParts(task.publishAt).hour
                        }}</span>
                      </div>
                    </td>
                    <td>
                      <div class="pipeline-avatar-stack">
                        <div
                          v-for="(p, pi) in pipelineMembersByIds(task.executorIds)"
                          :key="p.id"
                          class="pipeline-avatar-item"
                          :style="{ backgroundColor: p.color, zIndex: 10 - pi }"
                        >
                          {{ p.name.slice(0, 1) }}
                        </div>
                      </div>
                    </td>
                    <td>
                      <div class="pipeline-status-pill" :data-status="task.status">{{ task.status }}</div>
                    </td>
                    <td>
                      <div class="pipeline-action-text-stack">
                        <button
                          type="button"
                          class="pipeline-text-action pipeline-text-action--edit"
                          @click="openPipelineTaskDetail(task)"
                        >
                          编辑
                        </button>
                        <button
                          type="button"
                          class="pipeline-text-action pipeline-text-action--delete"
                          @click="deletePipelineTaskRow(task.id)"
                        >
                          删除
                        </button>
                      </div>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
          <!-- 文案精炼 -->
          <div v-show="workspaceDrawerTab === 'refine'" class="workspace-drawer-pane workspace-drawer-pane--refine">
            <div class="refine-drawer-inner">
              <div class="refine-drawer-scroll">
                <transition name="output-panel-fade" mode="out-in">
                  
                  <div v-if="!outputPanelHasContent" key="empty" class="refine-empty-state">
                    <div class="refine-empty-icon-wrap">
                      <PenLine :size="44" :stroke-width="2" class="refine-empty-pencil" aria-hidden="true" />
                      <Sparkles :size="20" :stroke-width="2" class="refine-empty-sparkle" aria-hidden="true" />
                    </div>
                    <h2 class="refine-empty-title">等待内容载入</h2>
                    <p class="refine-empty-desc">
                      在中间对话区域，点击<span class="refine-empty-highlight">「编辑」</span>引用该条内容后，即可在此对文案进行深度定制与结构化分析。
                    </p>
                  </div>
                  <div v-else key="content" class="refine-active-container">
                    <div class="refine-card">
                      <!-- <div class="refine-card-header">
                        <span class="refine-card-label">【手术刀级深度加工】</span>
                        <button type="button" class="refine-btn-copy" @click="copyOutputContent">复制文案</button>
                      </div> -->
                      <div class="refine-card-body">
                        <textarea
                          v-model="outputPanelContent"
                          class="refine-textarea"
                          placeholder="在此编辑文案..."
                          rows="8"
                        />
                      </div>
                    </div>
                  </div>
                </transition>
              </div>
              <footer v-if="outputPanelHasContent" class="refine-drawer-footer">
                <div class="refine-stats-row">
                  <span class="refine-stat-col refine-stat-col--start">
                    字符数：<span class="refine-stat-value">{{ outputWordCount }}</span>
                  </span>
                  <span class="refine-stat-col refine-stat-col--center">
                    预计时长：<span class="refine-stat-value">{{ outputDuration }}</span>
                  </span>
                  <div class="refine-stat-col refine-stat-col--pipeline">
                    <button type="button" class="refine-btn-pipeline--bar" @click="addRefineContentToPipeline">
                      加入任务生产
                    </button>
                  </div>
                  <div class="refine-stat-col refine-stat-col--end">
                    <button type="button" class="refine-btn-copy refine-btn-copy--bar" @click="copyOutputContent">
                      复制文案
                    </button>
                  </div>
                </div>
              </footer>
            </div>
          </div>
          <!-- 灵感碎片：灵感库管理 / 灵感捕捉舱 -->
          <div v-show="workspaceDrawerTab === 'inspiration'" class="workspace-drawer-pane workspace-drawer-pane--inspiration">
            <div class="insp-drawer-inner workspace-drawer-inspiration">
              <div class="insp-drawer-scroll">
                <template v-if="!inspirationCaptureMode">
                  <template v-if="inspirations.length">
                    <div
                      v-for="(item, insIdx) in inspirations"
                      :key="item.id"
                      :class="[
                        'ins-list-item',
                        { 'ins-list-item--active': lastClickedInspirationId === item.id },
                      ]"
                      @click.stop="onInspirationItemClick(item)"
                    >
                      <div class="ins-list-item__top">
                        <div class="ins-list-item__left">
                          <span class="ins-index">{{ String(insIdx + 1).padStart(2, '0') }}</span>
                          <span class="ins-card-tag">{{ item.tag }}</span>
                        </div>
                        <div class="ins-meta-group" @click.stop>
                          <span class="ins-card-time">{{ item.date }}</span>
                          <div class="ins-action-icons">
                            <el-icon
                              :size="16"
                              class="inspiration-item-use ins-icon-btn"
                              aria-label="发送到想法碎片落地"
                              @click.stop="onInspirationSendToIdeaTool(item)"
                            >
                              <Promotion />
                            </el-icon>
                            <button
                              type="button"
                              class="inspiration-item-delete ins-icon-btn"
                              title="删除"
                              @click.stop="onDeleteInspiration($event, item)"
                            >
                              <el-icon :size="16"><Delete /></el-icon>
                            </button>
                          </div>
                        </div>
                      </div>
                      <p class="ins-card-content">{{ item.text }}</p>
                    </div>
                    <button
                      v-if="hasMoreInspirations"
                      type="button"
                      class="inspiration-load-more"
                      :disabled="inspirationsLoadingMore"
                      @click="loadMoreInspirations"
                    >
                      {{ inspirationsLoadingMore ? '加载中...' : '加载更多' }}
                    </button>
                  </template>
                  <div v-else class="insp-drawer-empty">
                    <Ghost :size="56" :stroke-width="1.25" class="insp-drawer-empty-icon" aria-hidden="true" />
                    <p class="insp-drawer-empty-text">暂无灵感记录</p>
                  </div>
                </template>
                <div v-else class="insp-drawer-capture">
                  <p class="insp-capture-subtitle">此刻的闪念，也许就是明天的爆款</p>
                  <div class="insp-textarea-shell">
                    <textarea
                      v-model="newInspirationText"
                      class="insp-main-textarea"
                      maxlength="500"
                      placeholder="描述那个瞬间或想法..."
                      rows="14"
                    />
                    <div class="insp-textarea-count">{{ newInspirationText.length }}/500</div>
                  </div>
                </div>
              </div>
              <div v-if="inspirationCaptureMode" class="insp-drawer-capture-bottom">
                <span class="insp-prop-label">灵感属性</span>
                <div class="insp-prop-row">
                  <button
                    v-for="cat in INSPIRATION_CAPTURE_TAGS"
                    :key="cat"
                    type="button"
                    class="insp-prop-chip"
                    :class="{ 'is-active': inspirationSelectedTag === cat }"
                    @click="inspirationSelectedTag = cat"
                  >
                    {{ cat }}
                  </button>
                </div>
              </div>
              <footer
                class="insp-drawer-footer"
                :class="{ 'insp-drawer-footer--after-capture-chips': inspirationCaptureMode }"
              >
                <button
                  v-if="!inspirationCaptureMode"
                  type="button"
                  class="insp-footer-btn insp-footer-btn--primary"
                  @click="inspirationCaptureMode = true"
                >
                  <PlusCircle :size="18" :stroke-width="2.25" aria-hidden="true" />
                  记录新的闪念
                </button>
                <button
                  v-else
                  type="button"
                  class="insp-footer-btn"
                  :class="newInspirationText.trim() ? 'insp-footer-btn--primary' : 'insp-footer-btn--muted'"
                  :disabled="!newInspirationText.trim() || inspirationSaving"
                  @click="saveInspirationFromCapture"
                >
                  <Check :size="18" :stroke-width="2.5" aria-hidden="true" />
                  {{ inspirationSaving ? '保存中…' : '存入灵感库' }}
                </button>
              </footer>
            </div>
          </div>
          <!-- 蹭热点 -->
          <div v-show="workspaceDrawerTab === 'trends'" class="workspace-drawer-pane workspace-drawer-pane--trends">
            <div class="right-trends workspace-drawer-trends hot-trends-panel">
              <div v-if="trendsLoading" class="hot-trends-list hot-trends-list--skeleton">
                <div v-for="i in 6" :key="i" class="hot-trends-skeleton-card">
                  <div class="hot-trends-skeleton-rank" />
                  <div class="hot-trends-skeleton-main">
                    <div class="hot-trends-skeleton-line hot-trends-skeleton-line--lg" />
                    <div class="hot-trends-skeleton-line hot-trends-skeleton-line--sm" />
                  </div>
                  <div class="hot-trends-skeleton-btn" />
                </div>
              </div>
              <div v-else class="hot-trends-list">
                <div
                  v-for="item in trendsList"
                  :key="item.id"
                  class="hot-trend-item"
                >
                  <div
                    class="hot-trend-rank"
                    :class="`hot-trend-rank--${Math.min(Math.max(item.rank, 1), 4)}`"
                  >
                    {{ item.rank }}
                  </div>
                  <div class="hot-trend-body">
                    <a
                      v-if="item.url"
                      :href="item.url"
                      target="_blank"
                      rel="noopener noreferrer"
                      class="hot-trend-title hot-trend-title-link"
                      @click.stop
                    >{{ item.title }}</a>
                    <h4 v-else class="hot-trend-title">{{ item.title }}</h4>
                    <div class="hot-trend-meta">
                      <span class="hot-trend-now">趋势</span>
                      <span class="hot-trend-heat">
                        <Flame :size="12" :stroke-width="2.25" class="hot-trend-flame" aria-hidden="true" />
                        {{ item.heat }}
                      </span>
                      
                    </div>
                  </div>
                  <button
                    type="button"
                    class="hot-trend-btn-ceng"
                    @click.stop="onHotTrendRideClick(item)"
                  >
                    <Zap :size="12" :stroke-width="2.5" aria-hidden="true" />
                    蹭热点
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>
      </el-drawer>

      <Teleport to="body">
        <Transition name="pipeline-detail-fade">
          <div
            v-if="pipelineEditingTask"
            class="pipeline-detail-overlay"
            role="dialog"
            aria-modal="true"
            aria-labelledby="pipeline-detail-title"
            @click.self="closePipelineTaskDetail"
          >
            <div
              class="pipeline-detail-card"
              :class="{ 'pipeline-detail-card--schedule-popover-open': pipelineSchedulePickerOpen }"
              @click.stop
            >
              <header class="pipeline-detail-header pipeline-detail-header--production">
                <div class="pipeline-detail-header-main">
                  <div class="pipeline-detail-header-icon" aria-hidden="true">
                    <FileText :size="28" :stroke-width="2.25" />
                  </div>
                  <div class="pipeline-detail-header-text">
                    <h3 id="pipeline-detail-title" class="pipeline-detail-title">任务生产详情</h3>
                    <p class="pipeline-detail-subtitle">Surgical Modification Mode</p>
                  </div>
                </div>
                <button
                  type="button"
                  class="pipeline-detail-close pipeline-detail-close--production"
                  aria-label="关闭"
                  @click="closePipelineTaskDetail"
                >
                  <X :size="32" :stroke-width="2.25" aria-hidden="true" />
                </button>
              </header>
              <div
                class="pipeline-detail-body pipeline-detail-body--production"
                :class="{ 'is-schedule-popover-open': pipelineSchedulePickerOpen }"
              >
                <main class="pipeline-surgical-main">
                  <div class="pipeline-surgical-field">
                    <label class="pipeline-surgical-field-label">发布标题</label>
                    <div class="pipeline-surgical-field-value">{{ pipelineEditingTask.publishTitle }}</div>
                  </div>
                  <div class="pipeline-surgical-field">
                    <label class="pipeline-surgical-field-label">发布话题</label>
                    <div class="pipeline-surgical-topics">
                      <span v-for="tag in pipelineEditingTask.topics" :key="tag" class="pipeline-surgical-topic"
                        >#{{ tag }}</span
                      >
                    </div>
                  </div>
                  <div class="pipeline-surgical-field">
                    <label class="pipeline-surgical-field-label">发布文案</label>
                    <textarea
                      v-model="pipelineEditingTask.scriptContent"
                      class="pipeline-surgical-script-textarea"
                      rows="14"
                      spellcheck="false"
                    />
                  </div>
                </main>
                <aside
                  class="pipeline-detail-side pipeline-detail-side--production"
                  :class="{ 'is-schedule-popover-open': pipelineSchedulePickerOpen }"
                >
                  <section>
                    <label class="pipeline-detail-field-label pipeline-config-label">任务状态</label>
                    <div class="pipeline-surgical-select-wrap">
                      <select v-model="pipelineEditingTask.status" class="pipeline-surgical-input-box">
                        <option v-for="s in PIPELINE_STATUSES" :key="s" :value="s">{{ s }}</option>
                      </select>
                      <ChevronDown
                        :size="18"
                        :stroke-width="2.25"
                        class="pipeline-surgical-select-chevron"
                        aria-hidden="true"
                      />
                    </div>
                  </section>
                  <section class="pipeline-assignee-section">
                    <label class="pipeline-detail-field-label pipeline-config-label">执行人 (多选)</label>
                    <div class="pipeline-surgical-input-box pipeline-surgical-input-box--assignees">
                      <div class="pipeline-assignee-pills">
                        <div
                          v-for="eid in pipelineSortedExecutorIds(pipelineEditingTask.executorIds)"
                          :key="eid"
                          class="pipeline-assignee-pill"
                        >
                          <span>{{ pipelineTeamMembers.find((m) => m.id === eid)?.name }}</span>
                          <button
                            type="button"
                            class="pipeline-assignee-pill-remove"
                            aria-label="移除"
                            @click.stop="togglePipelineExecutor(eid)"
                          >
                            <X :size="12" :stroke-width="2.5" aria-hidden="true" />
                          </button>
                        </div>
                        <button
                          type="button"
                          class="pipeline-assignee-add"
                          aria-label="添加执行人"
                          @click="pipelineShowAssigneeDropdown = !pipelineShowAssigneeDropdown"
                        >
                          <Plus :size="16" :stroke-width="2.5" aria-hidden="true" />
                        </button>
                      </div>
                    </div>
                    <div v-if="pipelineShowAssigneeDropdown" class="pipeline-assignee-dropdown">
                      <button
                        v-for="m in pipelineTeamMembers"
                        :key="m.id"
                        type="button"
                        class="pipeline-assignee-dropdown-row"
                        @click="togglePipelineExecutor(m.id)"
                      >
                        <span
                          class="pipeline-assignee-dropdown-name"
                          :class="{ 'is-selected': isPipelineExecutorSelected(m.id) }"
                          >{{ m.name }}</span
                        >
                        <Check
                          v-if="isPipelineExecutorSelected(m.id)"
                          :size="14"
                          :stroke-width="2.5"
                          class="pipeline-assignee-dropdown-check"
                          aria-hidden="true"
                        />
                      </button>
                    </div>
                  </section>
                  <section
                    class="pipeline-schedule-wrap"
                    :class="{ 'is-schedule-anchor-open': pipelineSchedulePickerOpen }"
                  >
                    <label class="pipeline-detail-field-label pipeline-config-label">预计发布档期</label>
                    <div
                      class="pipeline-surgical-input-box pipeline-unified-schedule"
                      :class="{ 'is-schedule-picker-open': pipelineSchedulePickerOpen }"
                    >
                      <input
                        v-model="pipelineModalDateSlash"
                        type="text"
                        class="pipeline-schedule-inner"
                        placeholder="YYYY/MM/DD"
                        autocomplete="off"
                        :readonly="pipelineSchedulePickerOpen"
                        @focus="openPipelineSchedulePicker"
                      />
                      <div class="pipeline-schedule-divider" aria-hidden="true" />
                      <input
                        v-model="pipelineModalTime"
                        type="text"
                        class="pipeline-schedule-inner pipeline-schedule-inner--time"
                        placeholder="HH:mm"
                        autocomplete="off"
                        :readonly="pipelineSchedulePickerOpen"
                        @focus="openPipelineSchedulePicker"
                      />
                      <button
                        type="button"
                        class="pipeline-schedule-calendar-btn"
                        aria-label="打开日期时间选择"
                        title="选择日期时间"
                        @click.stop="openPipelineSchedulePicker"
                      >
                        <Calendar :size="18" :stroke-width="2.25" aria-hidden="true" />
                      </button>
                    </div>
                    <div
                      v-show="pipelineSchedulePickerOpen"
                      class="pipeline-inline-datetime-panel pipeline-inline-datetime-panel--popover"
                      @click.stop
                    >
                      <div class="pipeline-inline-dt-main">
                        <div class="pipeline-inline-cal">
                          <div class="pipeline-inline-cal-toolbar">
                            <button
                              type="button"
                              class="pipeline-inline-cal-nav"
                              aria-label="上月"
                              @click="pipelineCalPrevMonth"
                            >
                              <ChevronLeft :size="18" :stroke-width="2.25" aria-hidden="true" />
                            </button>
                            <span class="pipeline-inline-cal-title"
                              >{{ pipelineCalYear }} 年 {{ pipelineCalMonth + 1 }} 月</span
                            >
                            <button
                              type="button"
                              class="pipeline-inline-cal-nav"
                              aria-label="下月"
                              @click="pipelineCalNextMonth"
                            >
                              <ChevronRight :size="18" :stroke-width="2.25" aria-hidden="true" />
                            </button>
                          </div>
                          <div class="pipeline-inline-cal-weekdays">
                            <span v-for="w in PIPELINE_CAL_WEEKDAYS" :key="w" class="pipeline-inline-cal-wd">{{
                              w
                            }}</span>
                          </div>
                          <div class="pipeline-inline-cal-grid">
                            <template v-for="(cell, cIdx) in pipelineCalCells" :key="'pc' + cIdx">
                              <button
                                v-if="cell.type === 'day'"
                                type="button"
                                class="pipeline-inline-cal-day"
                                :class="{ 'is-selected': pipelineCalIsSelectedDay(cell.day) }"
                                @click="pipelineCalPickDay(cell.day)"
                              >
                                {{ cell.day }}
                              </button>
                              <span v-else class="pipeline-inline-cal-cell-placeholder" />
                            </template>
                          </div>
                        </div>
                        <div class="pipeline-inline-time-cols">
                          <div class="pipeline-inline-time-col">
                            <div class="pipeline-inline-time-col-label">时</div>
                            <div class="pipeline-inline-time-scroll">
                              <button
                                v-for="h in pipelineCalHours"
                                :key="'ph' + h"
                                type="button"
                                class="pipeline-inline-time-item"
                                :class="{ 'is-active': pipelineCalHour === h }"
                                @click="pipelineCalSelectHour(h)"
                              >
                                {{ String(h).padStart(2, '0') }}
                              </button>
                            </div>
                          </div>
                          <div class="pipeline-inline-time-col">
                            <div class="pipeline-inline-time-col-label">分</div>
                            <div class="pipeline-inline-time-scroll">
                              <button
                                v-for="m in pipelineCalMinutes"
                                :key="'pm' + m"
                                type="button"
                                class="pipeline-inline-time-item"
                                :class="{ 'is-active': pipelineCalMinute === m }"
                                @click="pipelineCalSelectMinute(m)"
                              >
                                {{ String(m).padStart(2, '0') }}
                              </button>
                            </div>
                          </div>
                        </div>
                      </div>
                      <div class="pipeline-inline-dt-footer">
                        <div class="pipeline-inline-dt-foot-row pipeline-inline-dt-foot-row--secondary">
                          <button type="button" class="pipeline-inline-dt-foot-btn" @click="pipelineCalClear">
                            清除
                          </button>
                          <button type="button" class="pipeline-inline-dt-foot-btn" @click="pipelineCalSetToday">
                            今天
                          </button>
                        </div>
                        <div class="pipeline-inline-dt-foot-row pipeline-inline-dt-foot-row--primary">
                          <button
                            type="button"
                            class="pipeline-inline-dt-foot-btn pipeline-inline-dt-foot-btn--ghost"
                            @click="closePipelineSchedulePickerWithoutCommit"
                          >
                            取消
                          </button>
                          <button
                            type="button"
                            class="pipeline-inline-dt-foot-btn pipeline-inline-dt-foot-btn--confirm"
                            @click="pipelineSchedulePickerConfirm"
                          >
                            确定
                          </button>
                        </div>
                      </div>
                    </div>
                  </section>
                  <div class="pipeline-detail-side-footer">
                    <button type="button" class="pipeline-detail-sync-btn" @click="confirmPipelineTaskSync">
                      完成变更并同步
                    </button>
                  </div>
                </aside>
              </div>
            </div>
          </div>
        </Transition>
      </Teleport>

      <!-- 算力明细弹窗 -->
      <el-dialog
        v-model="computeDetailModalOpen"
        title=""
        width="640px"
        :show-close="false"
        class="compute-detail-dialog compute-detail-dialog-v3"
        align-center
      >
        <template #header>
          <div class="compute-detail-dialog-header-v3">
            <div class="compute-detail-header-left">
              <div class="compute-detail-header-icon-v3">
                <el-icon :size="20"><TrendCharts /></el-icon>
              </div>
              <div>
                <h3 class="compute-detail-dialog-title">最近执行任务</h3>
                <p class="compute-detail-dialog-subtitle">最多展示最近的 5 条明细</p>
              </div>
            </div>
            <button type="button" class="compute-detail-close-btn" @click="computeDetailModalOpen = false">
              <el-icon :size="20"><Close /></el-icon>
            </button>
          </div>
        </template>
        <div class="compute-detail-dialog-body-v3" v-loading="taskLogsLoading">
          <ul class="compute-detail-list-v3">
            <li v-for="log in displayedTasks" :key="log.id" class="compute-detail-item-v3">
              <div class="compute-detail-item-inner-v3">
                <div class="compute-detail-item-icon-v3" :class="{ 'is-recharge': log.amount > 0 }">
                  <el-icon :size="20">
                    <Lightning v-if="log.amount > 0" />
                    <ChatDotSquare v-else />
                  </el-icon>
                </div>
                <div class="compute-detail-item-content-v3">
                  <div class="compute-detail-item-top-v3">
                    <div class="compute-detail-item-title-wrap-v3">
                      <span class="compute-detail-item-action-v3">{{ log.type }}</span>
                      <span class="compute-detail-item-status-v3" :class="{ 'is-failed': log.status === 'failed' }">
                        <el-icon :size="12"><CircleCheck v-if="log.status === 'success'" /><CircleClose v-else /></el-icon>
                        {{ log.status === 'success' ? '成功' : '失败' }}
                      </span>
                    </div>
                    <div class="compute-detail-item-amount-v3" :class="{ 'is-recharge': log.amount > 0 }">{{ log.amount > 0 ? '+' : '' }}{{ formatTaskNumber(Math.abs(log.amount)) }} tokens</div>
                  </div>
                  <div class="compute-detail-item-bottom-v3">
                    <div class="compute-detail-item-detail-v3">
                      <span class="detail-remark">{{ log.remark }}</span>
                      <span class="detail-sep">|</span>
                      <span class="detail-model-pill">
                        <el-icon :size="14"><Cpu /></el-icon>
                        {{ log.model }}
                      </span>
                      <span class="detail-sep">|</span>
                      <span class="detail-balance">
                        变动前 <span class="detail-num">{{ log.beforeBalance != null ? formatTaskNumber(log.beforeBalance) : '—' }}</span>
                        <el-icon :size="12" class="detail-arrow"><ArrowRight /></el-icon>
                        变动后 <span class="detail-num-bold">{{ log.afterBalance != null ? formatTaskNumber(log.afterBalance) : '—' }}</span>
                      </span>
                    </div>
                    <div class="compute-detail-item-time-v3">{{ log.fullDate || log.time }}</div>
                  </div>
                </div>
              </div>
            </li>
          </ul>
          <div v-if="displayedTasks.length === 0 && !taskLogsLoading" class="compute-detail-empty">暂无记录</div>
        </div>
        <template #footer>
          <div class="compute-detail-dialog-footer-v3">
            <button class="compute-detail-detail-btn" @click="router.push('/asset-center'); computeDetailModalOpen = false">
              <el-icon :size="16"><List /></el-icon>
              <span>前往查看明细</span>
            </button>
            <button class="compute-detail-recharge-btn-v3" @click="openRechargeModal(); computeDetailModalOpen = false">
              <el-icon :size="16"><Lightning /></el-icon>
              <span>点击充值</span>
            </button>
          </div>
        </template>
      </el-dialog>

    </div>
  </div>
</template>

<style scoped>
/* 首屏进入：全屏加载（高于快捷工具弹层 z-index:5000） */
.workspace-initial-load-overlay {
  position: fixed;
  inset: 0;
  z-index: 6200;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px;
  background: rgba(248, 250, 252, 0.88);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
}

.workspace-initial-load-card {
  text-align: center;
  max-width: 320px;
  padding: 36px 40px 32px;
  border-radius: 28px;
  background: #fff;
  border: 1px solid #f1f5f9;
  box-shadow:
    0 24px 48px -12px rgba(15, 23, 42, 0.12),
    0 0 0 1px rgba(255, 255, 255, 0.8) inset;
}

.workspace-initial-load-ring {
  width: 88px;
  height: 88px;
  margin: 0 auto 22px;
  border-radius: 50%;
  background: linear-gradient(145deg, #fff7ed 0%, #ffedd5 100%);
  border: 1.5px solid rgba(249, 115, 22, 0.2);
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 12px 28px rgba(249, 115, 22, 0.12);
  animation: workspaceInitialLoadPulse 1.8s ease-in-out infinite;
}

.workspace-initial-load-icon {
  color: #f97316;
}

.workspace-initial-load-title {
  margin: 0 0 8px;
  font-size: 17px;
  font-weight: 950;
  letter-spacing: -0.02em;
  color: #0f172a;
}

.workspace-initial-load-sub {
  margin: 0;
  font-size: 13px;
  font-weight: 600;
  color: #94a3b8;
  line-height: 1.5;
}

@keyframes workspaceInitialLoadPulse {
  0%,
  100% {
    transform: scale(1);
    box-shadow: 0 12px 28px rgba(249, 115, 22, 0.12);
  }
  50% {
    transform: scale(1.04);
    box-shadow: 0 16px 36px rgba(249, 115, 22, 0.18);
  }
}

.workspace-boot-fade-enter-active,
.workspace-boot-fade-leave-active {
  transition: opacity 0.4s ease;
}

.workspace-boot-fade-enter-from,
.workspace-boot-fade-leave-to {
  opacity: 0;
}

/* 全屏三栏布局 */
.workspace-fullscreen {
  height: 100vh;
  width: 100%;
  background: #F8FAFC;
  overflow: hidden;
  position: relative;
}

.workspace-three-col {
  display: flex;
  height: 100%;
  width: 100%;
  overflow: hidden;
}

.resize-handle {
  width: 6px;
  flex-shrink: 0;
  cursor: col-resize;
  display: flex;
  align-items: center;
  justify-content: center;
  background: transparent;
  transition: background 0.15s;
}

.resize-handle:hover,
.resize-handle:active {
  background: rgba(249, 115, 22, 0.15);
}

.resize-handle-bar {
  width: 2px;
  height: 40px;
  border-radius: 1px;
  background: #e2e8f0;
  transition: background 0.15s;
}

.resize-handle:hover .resize-handle-bar,
.resize-handle:active .resize-handle-bar {
  background: #f97316;
}

/* 左侧面板 - 对话历史（宽度由 leftPanelWidth 控制）；仅紫色区域「最近创作记录」可滚动 */
.panel-left {
  /* min-width: 220px; */
  flex-shrink: 0;
  min-height: 0;
  background: #f8f9fb;
  border-right: 1px solid rgba(0, 0, 0, 0.06);
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

/* 左侧顶部：与中间 main-chat-header 同高 + 同底边线，顶栏视觉连成一线 */
.left-back-wrap {
  flex-shrink: 0;
  box-sizing: border-box;
  min-height: 56px;
  height: 56px;
  max-height: 56px;
  padding: 0 16px;
  display: flex;
  align-items: center;
  color: #94a3b8;
  background: #ffffff;
  /* 与 .main-chat-header--premium 底边一致 */
  border-bottom: 1px solid #f1f5f9;
}

.left-back-btn {
  display: flex;
  align-items: center;
  gap: 10px;
  background: none;
  border: none;
  padding: 0;
  cursor: pointer;
  color: inherit;
  font-size: 13px;
  font-weight: 700;
  letter-spacing: 0.05em;
  transition: all 0.2s;
}

.left-back-btn--premium {
  align-items: center;
  gap: 16px;
}

.left-back-glass {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 30px;
  height: 30px;
  border-radius: 14px;
  background: #fff;
  border: 1.5px solid #f1f5f9;
  color: #94a3b8;
  box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.02);
  flex-shrink: 0;
  transition:
    border-color 0.3s cubic-bezier(0.4, 0, 0.2, 1),
    color 0.3s cubic-bezier(0.4, 0, 0.2, 1),
    transform 0.3s cubic-bezier(0.4, 0, 0.2, 1),
    box-shadow 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

.left-back-btn--premium:hover .left-back-glass {
  border-color: #ff6b35;
  color: #ff6b35;
  transform: translateX(-4px);
  box-shadow: 0 10px 15px -3px rgba(255, 107, 53, 0.2);
}

.left-back-btn--premium:active {
  transform: scale(0.98);
}

.left-back-text-stack {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 4px;
  text-align: left;
  min-width: 0;
}

.left-back-title-zh {
  font-size: 13px;
  font-weight: 900;
  color: #94a3b8;
  line-height: 1.15;
  letter-spacing: 0.02em;
  transition: color 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

.left-back-title-en {
  font-size: 10px;
  font-weight: 700;
  color: #cbd5e1;
  text-transform: uppercase;
  letter-spacing: 0.18em;
  line-height: 1;
}

.left-back-btn--premium:hover .left-back-title-zh {
  color: #ff6b35;
}

/* 左侧 IP 资产卡片（灰底 + 头像/行业/标签网格，样式保持历史版本） */
.left-ip-card {
  padding: 6px 16px 16px;
  flex-shrink: 0;
}

.ip-card-inner {
  background: #fff;
  border-radius: 20px;
  padding: 16px;
  border: 1px solid #e4e4e7;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.04);
  position: relative;
  overflow: hidden;
}

.ip-card-header {
  display: flex;
  align-items: center;
  gap: 12px;
  /* margin-bottom: 12px; */
}

.ip-card-avatar-wrap {
  position: relative;
  flex-shrink: 0;
}

.ip-card-avatar {
  width: 40px;
  height: 40px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 16px;
  font-weight: 900;
  background: linear-gradient(135deg, #14b8a6 0%, #0d9488 100%);
  color: #fff;
  box-shadow: 0 8px 20px -6px rgba(13, 148, 136, 0.55);
  border: 1px solid rgba(255, 255, 255, 0.25);
}

.ip-card-active-dot {
  position: absolute;
  bottom: -2px;
  right: -2px;
  width: 12px;
  height: 12px;
  background: #22c55e;
  border-radius: 50%;
  border: 2px solid #f4f4f5;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.12);
  animation: ip-dot-pulse 1.5s ease-in-out infinite;
}

@keyframes ip-dot-pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.7; }
}

.ip-card-meta {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.ip-card-name {
  font-size: 15px;
  font-weight: 900;
  color: #0f172a;
  letter-spacing: -0.02em;
  line-height: 1.2;
}

.ip-card-meta-pills {
  margin-top: 6px;
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  min-width: 0;
}

.ip-card-pill {
  display: inline-flex;
  align-items: center;
  max-width: 100%;
  padding: 3px 8px;
  font-size: 11px;
  font-weight: 800;
  border-radius: 8px;
  line-height: 1.3;
  letter-spacing: 0.02em;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.ip-card-pill--track {
  color: #047857;
  background: #d1fae5;
  border: 1px solid #a7f3d0;
}

.ip-card-pill--style {
  color: #6d28d9;
  background: #ede9fe;
  border: 1px solid #ddd6fe;
}

.ip-card-tags {
  padding-top: 0;
}

.ip-card-tags-head {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 10px;
}

.ip-card-tags-label {
  font-size: 11px;
  font-weight: 800;
  color: #94a3b8;
  text-transform: uppercase;
  letter-spacing: 0.15em;
}

.ip-card-tags-count {
  font-size: 10px;
  font-weight: 700;
  color: #3b82f6;
  background: #eff6ff;
  padding: 2px 6px;
  border-radius: 4px;
}

.ip-card-tags-list {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 6px;
}

.ip-tag {
  min-width: 0;
  padding: 5px 6px;
  font-size: 12px;
  font-weight: 700;
  border: 2px solid;
  border-radius: 6px;
  text-align: center;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  transition: opacity 0.2s;
}

.ip-tag--slot-0 {
  background: #fff7ed;
  border-color: #fed7aa;
  color: #ea580c;
}

.ip-tag--slot-1 {
  background: #eff6ff;
  border-color: #dbeafe;
  color: #2563eb;
}

.ip-tag--slot-2 {
  background: #f5f3ff;
  border-color: #ddd6fe;
  color: #7c3aed;
}

.ip-tag--slot-3 {
  background: #fff1f2;
  border-color: #fecdd3;
  color: #e11d48;
}

.ip-tag:hover {
  opacity: 0.92;
}

.left-new-chat-wrap {
  padding: 0 16px 8px;
  flex-shrink: 0;
}

.btn-new-chat {
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 12px 16px;
  background: #fff;
  border: 1.5px solid #e4e4e7;
  border-radius: 14px;
  font-size: 13px;
  font-weight: 800;
  color: #64748b;
  cursor: pointer;
  transition: all 0.2s;
  box-shadow: none;
}

.btn-new-chat:hover {
  border-color: #ff6b35;
  color: #ff6b35;
  box-shadow: 0 4px 12px rgba(255, 107, 53, 0.1);
}

.btn-new-chat:active {
  transform: scale(0.95);
}

[data-theme='dark'] .btn-new-chat {
  background: rgba(255, 255, 255, 0.06);
  border-color: rgba(255, 255, 255, 0.12);
  color: #94a3b8;
}

[data-theme='dark'] .btn-new-chat:hover {
  border-color: rgba(255, 107, 53, 0.5);
  color: #ff6b35;
  background: rgba(255, 107, 53, 0.12);
}

.agent-dropdown-panel {
  width: 260px;
  min-width: 260px;
  padding: 0;
  background: #fff;
  border-radius: 16px;
  box-shadow: 0 10px 40px -10px rgba(0, 0, 0, 0.12);
  border: 1px solid #f1f5f9;
  overflow: hidden;
}

.agent-dropdown-list {
  max-height: 260px;
  overflow-y: auto;
  padding: 6px;
}

.agent-dropdown-list::-webkit-scrollbar {
  width: 4px;
}

.agent-dropdown-list::-webkit-scrollbar-track {
  background: transparent;
}

.agent-dropdown-list::-webkit-scrollbar-thumb {
  background: #e2e8f0;
  border-radius: 4px;
}

.agent-dropdown-list::-webkit-scrollbar-thumb:hover {
  background: #cbd5e1;
}

.agent-dropdown-empty {
  padding: 24px 16px;
  font-size: 12px;
  color: #94a3b8;
  text-align: center;
}

.agent-dropdown-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding: 10px 12px;
  font-size: 13px;
  color: #475569;
  cursor: pointer;
  transition: all 0.15s;
  border-radius: 12px;
  margin-bottom: 2px;
}

.agent-dropdown-item:hover {
  background: #f8fafc;
}

.agent-dropdown-item.active {
  background: #fff7ed;
  color: #ff6b35;
  font-weight: 700;
}

.agent-item-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #ff6b35;
  flex-shrink: 0;
}

.agent-item-name {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.agent-item-check {
  color: #ff6b35;
  flex-shrink: 0;
}

.profile-pill {
  display: flex;
  align-items: center;
  gap: 8px;
  background: #fff;
  padding: 6px 12px;
  border-radius: 16px;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.05);
  border: 1px solid #f1f5f9;
}

.profile-avatar {
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: #fbbf24;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 8px;
  font-weight: 800;
  color: #1e293b;
}

.profile-name {
  font-size: 12px;
  font-weight: 700;
  color: #64748b;
}

/* 左栏历史区：标题固定，仅列表区域滚动 */
.chat-history {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  padding: 0 16px;
  margin-top: 8px;
  position: relative;
  isolation: isolate;
}

.chat-history-scroll {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  overflow-x: hidden;
  position: relative;
  display: flex;
  flex-direction: column;
  scrollbar-width: none;
  -ms-overflow-style: none;
}

.chat-history-scroll::-webkit-scrollbar {
  display: none;
  width: 0;
  height: 0;
}

.chat-history-load-more {
  flex-shrink: 0;
  padding: 4px 0 14px;
  display: flex;
  justify-content: center;
}

.btn-load-more-history {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  min-height: 36px;
  padding: 0 18px;
  font-size: 13px;
  font-weight: 600;
  color: #64748b;
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 10px;
  cursor: pointer;
  width: 100%;
  max-width: 280px;
  transition: background 0.15s, border-color 0.15s;
}

.btn-load-more-history:hover:not(:disabled) {
  background: #f1f5f9;
  border-color: #cbd5e1;
}

.btn-load-more-history:disabled {
  opacity: 0.75;
  cursor: not-allowed;
}

.chat-history-title {
  flex-shrink: 0;
  position: relative;
  z-index: 5;
  margin: 0;
  padding: 10px 0 12px 0;
  min-height: 40px;
  display: flex;
  align-items: center;
  box-sizing: border-box;
  width: 100%;
  font-size: 14px;
  font-weight: 900;
  color: #64748b;
  text-transform: uppercase;
  letter-spacing: 0.12em;
  background: #f8f9fb;
  box-shadow: 0 1px 0 #f1f5f9;
}

.history-group {
  margin-bottom: 16px;
}

/* 分组日期：在滚动区内 sticky，贴列表区域顶部（标题已移出滚动区） */
.history-date-sticky {
  position: sticky;
  top: 0;
  z-index: 4;
  margin: 0 -16px;
  /* 底部多留空，避免不透明底盖住下方第一条卡片的顶边与圆角 */
  padding: 10px 16px 14px;
  background: #f8f9fb;
  text-align: left;
  box-shadow: 0 1px 0 #f1f5f9;
}

.history-date-text {
  font-size: 12px;
  font-weight: 800;
  color: #475569;
  letter-spacing: 0.03em;
}

.history-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
  position: relative;
  /* 与日期条再拉开一点，防止 sticky 层叠/亚像素与首条顶边框「顶没」 */
  margin-top: 8px;
  padding-top: 2px;
}

/* 列表项动画 */
.list-leave-active {
  transition: all 0.3s ease;
  position: absolute;
  width: 100%;
}
.list-leave-to {
  opacity: 0;
  transform: translateX(-20px);
}
.list-move {
  transition: transform 0.3s ease;
}

/* 历史对话列表项：双行 — 上行标题，下行「图标+智能体标签 | 时间+更多」 */
.history-item-wrap {
  position: relative;
  display: flex;
  flex-direction: column;
  gap: 4px;
  width: 100%;
  padding: 12px;
  border: 1px solid #e8eef3;
  border-radius: 14px;
  background: #ffffff;
  cursor: pointer;
  transition:
    background 0.3s cubic-bezier(0.4, 0, 0.2, 1),
    border-color 0.3s cubic-bezier(0.4, 0, 0.2, 1),
    box-shadow 0.3s cubic-bezier(0.4, 0, 0.2, 1),
    transform 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

/* 悬浮（非选中）：浅灰底 + 右移 */
.history-item-wrap:hover:not(.history-item-active) {
  background: #f8fafc;
  border-color: #e2e8f0;
  transform: translateX(4px);
}

/* 选中：比默认略重一档（暖底 + 描边 + 轻阴影），不用左侧竖条 */
.history-item-wrap.history-item-active {
  background: linear-gradient(160deg, #fff7ed 0%, #ffffff 42%, #fffaf5 100%);
  border: 1px solid rgba(249, 115, 22, 0.32);
  box-shadow:
    0 0 0 1px rgba(255, 255, 255, 0.85) inset,
    0 2px 10px rgba(249, 115, 22, 0.07);
  transform: none;
}

.history-item-row-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  min-width: 0;
}

.history-item-tag-group {
  display: flex;
  align-items: center;
  gap: 4px;
  min-width: 0;
  flex: 1;
}

/* 与标签同视觉量级（9px 标签旁约 11px 图标） */
.history-item-tag-lead-icon {
  flex-shrink: 0;
  color: #94a3b8;
  transition: color 0.2s ease;
}

.history-item-wrap:hover:not(.history-item-active) .history-item-tag-lead-icon {
  color: #64748b;
}

.history-item-wrap.history-item-active .history-item-tag-lead-icon {
  color: #f97316;
}

.history-item-agent-tag {
  flex-shrink: 0;
  padding: 2px 6px;
  font-size: 10px;
  font-weight: 900;
  border-radius: 5px;
  white-space: nowrap;
  line-height: 1.3;
  transition: background 0.3s ease, color 0.3s ease;
}

/* 选中时略强调智能体标签（覆盖行内色） */
.history-item-wrap.history-item-active .history-item-agent-tag {
  background: rgba(254, 215, 170, 0.55) !important;
  color: #c2410c !important;
}

.history-item-row-bottom {
  min-width: 0;
  width: 100%;
}

.history-item-title {
  display: block;
  width: 100%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 12px;
  font-weight: 700;
  color: #475569;
  line-height: 1.4;
  transition: color 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

.history-item-wrap:hover:not(.history-item-active) .history-item-title {
  color: #334155;
}

.history-item-wrap.history-item-active .history-item-title {
  color: #1e293b;
  font-weight: 800;
}

.history-item-wrap.history-item-active .history-item-time {
  color: #64748b;
}

.history-item-meta-right {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 2px;
  flex-shrink: 0;
}

.history-item-time {
  flex-shrink: 0;
  font-size: 10px;
  font-weight: 800;
  color: #475569;
  letter-spacing: 0.02em;
}

.history-item-wrap .history-item-more-icon {
  transform: rotate(90deg);
}

.history-item-wrap .history-item-more {
  padding: 4px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: none;
  border: none;
  border-radius: 6px;
  color: #475569;
  cursor: pointer;
  opacity: 1;
  transition:
    color 0.2s ease,
    background 0.2s ease;
}

.history-item-wrap .history-item-more:hover {
  color: #334155;
  background: rgba(241, 245, 249, 0.9);
}

/* 删除记录菜单（参考 HTML 样式） */
.history-delete-menu {
  position: absolute;
  right: 0;
  top: calc(100% + 4px);
  background: #fff;
  border: 1px solid #e2e8f0;
  border-radius: 12px;
  padding: 6px 0;
  z-index: 50;
  min-width: 100px;
  box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.1), 0 8px 10px -6px rgba(0, 0, 0, 0.1);
}

.history-delete-btn {
  width: 100%;
  padding: 6px 12px;
  font-size: 12px;
  font-weight: 700;
  color: #ef4444;
  background: none;
  border: none;
  cursor: pointer;
  display: flex;
  align-items: center;
  gap: 8px;
  text-align: left;
  transition: background 0.2s;
}

.history-delete-btn:hover {
  background: #fef2f2;
}

.history-delete-menu-overlay {
  position: fixed;
  inset: 0;
  z-index: 49;
  background: transparent;
}

.history-delete-menu-teleported {
  position: fixed;
  z-index: 50;
}

/* 删除确认弹窗（图2风格） */
.delete-confirm-overlay {
  position: fixed;
  inset: 0;
  z-index: 3060;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(15, 23, 42, 0.4);
  backdrop-filter: blur(14px);
}

.delete-confirm-modal {
  width: min(440px, calc(100vw - 32px));
  border-radius: 34px;
  padding: 38px 25px 30px;
  background: rgba(255, 255, 255, 0.96);
  border: 1px solid rgba(255, 255, 255, 0.85);
  box-shadow: 0 40px 90px -20px rgba(0, 0, 0, 0.22);
  text-align: center;
  position: relative;
}

.delete-confirm-close {
  position: absolute;
  top: 22px;
  right: 22px;
  border: none;
  background: transparent;
  color: #cbd5e1;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  transition: color 0.2s;
}

.delete-confirm-close:hover {
  color: #64748b;
}

.delete-confirm-icon-wrap {
  width: 76px;
  height: 76px;
  border-radius: 24px;
  margin: 0 auto 26px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #f43f5e;
  background: #fff1f2;
  box-shadow: inset 0 2px 4px rgba(0, 0, 0, 0.03);
  position: relative;
}

.delete-confirm-icon-wrap::after {
  content: '';
  position: absolute;
  inset: -8px;
  border-radius: 30px;
  border: 2px solid #ffe4e6;
  animation: deleteIconPulse 2s cubic-bezier(0.4, 0, 0.6, 1) infinite;
}

@keyframes deleteIconPulse {
  0% { transform: scale(1); opacity: 0.8; }
  50% { transform: scale(1.12); opacity: 0; }
  100% { transform: scale(1); opacity: 0; }
}

.delete-confirm-title {
  margin: 0 0 12px;
  font-size: 26px;
  line-height: 1.15;
  font-weight: 900;
  color: #0f172a;
}

.delete-confirm-desc {
  margin: 0;
  font-size: 16px;
  line-height: 1.7;
  color: #64748b;
  font-weight: 500;
}

.delete-confirm-desc b {
  color: #1e293b;
  font-weight: 800;
}

.delete-confirm-actions {
  margin-top: 30px;
  display: flex;
  gap: 14px;
}

.delete-confirm-btn {
  border-radius: 16px;
  padding: 14px 16px;
  font-size: 16px;
  font-weight: 800;
  border: 1px solid transparent;
  cursor: pointer;
  transition: transform 0.2s, box-shadow 0.2s, background 0.2s, color 0.2s, border-color 0.2s;
}

.delete-confirm-btn.cancel {
  flex: 1;
  background: #f8fafc;
  border-color: #e2e8f0;
  color: #64748b;
}

.delete-confirm-btn.cancel:hover {
  background: #fff;
  color: #1e293b;
  border-color: #cbd5e1;
  transform: translateY(-1px);
}

.delete-confirm-btn.danger {
  flex: 1.4;
  background: linear-gradient(135deg, #f43f5e 0%, #e11d48 100%);
  color: #fff;
  box-shadow: 0 12px 24px -8px rgba(244, 63, 94, 0.42);
}

.delete-confirm-btn.danger:hover {
  transform: translateY(-2px);
  box-shadow: 0 16px 30px -10px rgba(244, 63, 94, 0.48);
}

.delete-confirm-btn.danger:active {
  transform: scale(0.98);
}

.delete-confirm-fade-enter-active,
.delete-confirm-fade-leave-active {
  transition: opacity 0.22s ease;
}

.delete-confirm-fade-enter-from,
.delete-confirm-fade-leave-to {
  opacity: 0;
}

.delete-confirm-pop-enter-active,
.delete-confirm-pop-leave-active {
  transition: transform 0.34s cubic-bezier(0.175, 0.885, 0.32, 1.18), opacity 0.28s ease;
}

.delete-confirm-pop-enter-from,
.delete-confirm-pop-leave-to {
  opacity: 0;
  transform: scale(0.92) translateY(20px);
}

.chat-history-load-more {
  margin: 8px 0 12px;
  padding: 8px 12px;
  width: 100%;
  font-size: 12px;
  color: #6366f1;
  background: #eef2ff;
  border: 1px solid #c7d2fe;
  border-radius: 10px;
  cursor: pointer;
  transition: all 0.2s;
}

.chat-history-load-more:hover:not(:disabled) {
  background: #e0e7ff;
  border-color: #a5b4fc;
}

.chat-history-load-more:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.chat-history-empty {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  min-height: 0;
  padding: 24px 0;
  opacity: 0.3;
}

.chat-history-empty-icon {
  color: #cbd5e1;
  margin-bottom: 8px;
}

.chat-history-empty-icon.is-loading {
  animation: chat-history-spin 1s linear infinite;
}

@keyframes chat-history-spin {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}

.chat-history-empty-text {
  font-size: 12px;
  font-weight: 700;
  color: #94a3b8;
  margin: 0;
}

.left-footer {
  flex-shrink: 0;
  padding: 16px;
  margin-top: auto;
  border-top: 1px solid #f1f5f9;
}

/* 底部用户卡片：单行头像+昵称/等级 + 右侧算力数字（可点查看明细） */
.compute-card {
  width: 100%;
  background: #f4f4f5;
  border: 1px solid #e4e4e7;
  border-radius: 18px;
  padding: 12px 14px;
  box-shadow: none;
  transition: box-shadow 0.3s;
}

.compute-card:hover {
  box-shadow: 0 4px 16px -4px rgba(0, 0, 0, 0.08);
}

.compute-profile {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  width: 100%;
}

.compute-profile-left {
  display: flex;
  align-items: center;
  gap: 12px;
  flex: 1;
  min-width: 0;
}

/* 原「当前余额」行数字，移至昵称/徽章右侧 */
.compute-balance-inline {
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 2px;
  margin: 0;
  padding: 4px 4px 4px 8px;
  border: none;
  background: transparent;
  cursor: pointer;
  font: inherit;
  border-radius: 8px;
  text-align: right;
  transition:
    background 0.2s ease,
    transform 0.2s ease;
}

.compute-balance-inline-label {
  font-size: 10px;
  font-weight: 800;
  color: #94a3b8;
  letter-spacing: 0.04em;
  line-height: 1;
  white-space: nowrap;
}

.compute-balance-inline:hover {
  background: rgba(241, 245, 249, 0.9);
}

.compute-balance-inline:active {
  transform: scale(0.98);
}

.compute-balance-inline-num {
  font-size: 18px;
  font-weight: 900;
  color: #0f172a;
  font-variant-numeric: tabular-nums;
  line-height: 1.2;
  letter-spacing: -0.02em;
}

.compute-avatar-wrap {
  position: relative;
  width: 40px;
  height: 40px;
  flex-shrink: 0;
  border-radius: 12px;
  overflow: visible;
  border: 1px solid #f1f5f9;
  background: #f8fafc;
}

.compute-avatar-wrap .compute-avatar-img,
.compute-avatar-wrap .compute-avatar {
  border-radius: 12px;
  overflow: hidden;
}

.compute-avatar-level {
  position: absolute;
  bottom: -4px;
  right: -4px;
  width: 22px;
  height: 22px;
  border-radius: 50%;
  border: 2px solid #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.12);
}

.compute-avatar-level.compute-level-svip {
  background: linear-gradient(135deg, #ffd700 0%, #f5a623 100%);
}

.compute-avatar-level.compute-level-vip {
  background: linear-gradient(135deg, #94a3b8 0%, #64748b 100%);
}

.compute-avatar-img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.compute-avatar {
  width: 100%;
  height: 100%;
  border-radius: 14px;
  background: #f8fafc;
  color: #94a3b8;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 14px;
  font-weight: 800;
}

.compute-profile-info {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.compute-profile-badges {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
}

.compute-name {
  font-size: 14px;
  font-weight: 700;
  color: #1e293b;
}

.compute-detail-btn {
  width: 100%;
  padding: 10px 16px;
  background: #0f172a;
  color: #fff;
  border: none;
  border-radius: 12px;
  font-size: 12px;
  font-weight: 700;
  cursor: pointer;
  transition: all 0.2s;
  box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
}

.compute-detail-btn:hover {
  background: #000;
}

.compute-detail-btn:active {
  transform: scale(0.95);
}

.compute-tokens-btn {
  flex-shrink: 0;
  font-size: 12px;
  font-weight: 700;
  color: #1e293b;
  background: none;
  border: none;
  padding: 0;
  cursor: pointer;
  transition: color 0.2s;
  align-self: center;
}

.compute-tokens-btn:hover {
  color: #2563eb;
}

.compute-badge {
  font-size: 9px;
  font-weight: 800;
  line-height: 1;
  padding: 4px 6px;
  border-radius: 4px;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  background: #ffb800;
  color: #593e00;
  width: fit-content;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.06);
}

.compute-badge-expired {
  border: none;
  cursor: pointer;
  background: #94a3b8;
  color: #fff;
  transition: background 0.2s, transform 0.1s;
}

.compute-badge-expired:hover {
  background: #f97316;
  color: #fff;
}

.compute-badge-expired:active {
  transform: scale(0.96);
}

/* 保留旧样式供其他引用 */
.ai-insight-card {
  margin: 0 20px 16px;
  background: rgba(255, 237, 213, 0.5);
  border: 1px solid rgba(254, 215, 170, 0.5);
  border-radius: 16px;
  padding: 20px;
}

.ai-insight-header {
  display: flex;
  align-items: center;
  gap: 8px;
  color: #ea580c;
  font-size: 11px;
  font-weight: 900;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  margin-bottom: 12px;
}

.ai-insight-text {
  font-size: 13px;
  color: rgba(124, 45, 18, 0.8);
  line-height: 1.6;
  font-weight: 500;
  margin: 0;
}

.panel-divider {
  height: 1px;
  background: #f8fafc;
  margin: 0 32px 32px;
}

/* 右侧固定栏已移除，能力区改为 el-drawer（.workspace-side-drawer） */

/* 侧栏能力抽屉 */
.workspace-side-drawer :deep(.el-drawer__header) {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 14px 12px 14px 20px;
  /* 覆盖 Element Plus 默认 margin-bottom: 32px */
  margin-bottom: 0px !important;
}

/* 蹭热点：压缩标题区与列表之间的空白（EP 抽屉根节点常为 flex column + gap） */
:deep(.el-drawer.workspace-side-drawer--trends) {
  gap: 0;
  row-gap: 0;
}

.workspace-side-drawer--trends :deep(.el-drawer__header) {
  padding: 8px 12px 0 18px;
  margin-bottom: 0 !important;
  border-bottom: 1px solid #f1f5f9;
}

.workspace-side-drawer--trends :deep(.el-drawer__body) {
  margin-top: 0 !important;
  padding-top: 0 !important;
}

.workspace-side-drawer :deep(.el-drawer__header > :first-child) {
  flex: 1;
  min-width: 0;
}

.workspace-drawer-header-row {
  display: flex;
  align-items: center;
  gap: 4px;
  width: 100%;
  min-width: 0;
}

.workspace-drawer-header-row__main {
  flex: 1;
  min-width: 0;
  display: flex;
  align-items: center;
}

.workspace-drawer-header-row--monitor {
  align-items: flex-start;
}

.workspace-drawer-header-row__main--monitor {
  flex-wrap: wrap;
  align-items: center;
  gap: 12px 14px;
}

.workspace-drawer-header-title-fallback {
  min-width: 0;
}

/* 右侧抽屉收起：向右箭头，强调「收回」而非关闭弹窗 */
.workspace-drawer-retract-btn {
  flex-shrink: 0;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 36px;
  height: 36px;
  margin: 0;
  padding: 0;
  border: none;
  border-radius: 10px;
  background: transparent;
  color: #64748b;
  cursor: pointer;
  transition:
    background 0.2s ease,
    color 0.2s ease,
    transform 0.15s ease;
}

.workspace-drawer-retract-btn:hover {
  background: #f1f5f9;
  color: #334155;
}

.workspace-drawer-retract-btn:active {
  transform: scale(0.94);
  background: #e2e8f0;
}

.workspace-drawer-retract-btn-icon {
  flex-shrink: 0;
}

.workspace-drawer-trends-head {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
  min-width: 0;
}

.workspace-drawer-trends-head--inspiration {
  gap: 8px;
}

.workspace-drawer-insp-count {
  margin-left: 6px;
  font-weight: 950;
  font-style: italic;
  color: #f97316;
  opacity: 0.95;
}

.workspace-drawer-trends-head-main {
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 0;
  flex: 0 1 auto;
}

.workspace-drawer-trends-head-icon {
  flex-shrink: 0;
  color: #f97316;
}

.workspace-drawer-trends-heading {
  margin: 0;
  flex: 0 1 auto !important;
  min-width: 0;
  font-size: 20px;
  font-weight: 950;
  font-style: italic;
  letter-spacing: -0.02em;
  color: #0f172a;
  line-height: 1.2;
}

.workspace-side-drawer :deep(.el-drawer__body) {
  padding: 0;
  display: flex;
  flex-direction: column;
  /* basis 0 避免子项仅含绝对定位时高度塌为 0，导致精炼/灵感正文区空白 */
  flex: 1 1 0%;
  min-height: 0;
  overflow: hidden;
}

.workspace-drawer-body {
  flex: 1 1 0%;
  min-height: 0;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  background: #f8f9fb;
}

.workspace-drawer-body--trends {
  background: #ffffff;
}

.workspace-drawer-body--inspiration {
  background: #ffffff;
  flex: 1 1 0%;
  min-height: 0;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.workspace-drawer-body--refine {
  background: #fcfdfe;
}

.workspace-drawer-body--monitor {
  padding: 0;
  background: #fcfdfe;
  min-height: 0;
  overflow: hidden;
}

.workspace-drawer-body--pipeline {
  padding: 0;
  background: #fcfdfe;
  min-height: 0;
  overflow: hidden;
}

.workspace-side-drawer--pipeline :deep(.el-drawer) {
  max-width: min(1180px, 100vw);
  box-shadow: -30px 0 80px rgba(15, 23, 42, 0.1);
  display: flex;
  flex-direction: column;
  max-height: 100vh;
  height: 100%;
}

.workspace-side-drawer--pipeline :deep(.el-drawer__header) {
  flex-shrink: 0;
  margin-bottom: 0 !important;
  border-bottom: 1px solid #f1f5f9;
  background: #fff;
}

.workspace-side-drawer--pipeline :deep(.el-drawer__body) {
  flex: 1 1 0%;
  min-height: 0;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.workspace-drawer-pane--pipeline {
  flex: 1 1 0%;
  min-height: 0;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.pipeline-drawer-scroll {
  flex: 1 1 0%;
  min-height: 0;
  overflow-x: auto;
  overflow-y: auto;
  padding: 24px 10px 32px;
  -webkit-overflow-scrolling: touch;
}

.pipeline-table {
  width: 100%;
  border-collapse: separate;
  border-spacing: 0 8px;
}

.pipeline-table th {
  padding: 0 16px 12px 16px;
  font-size: 14px;
  font-weight: 900;
  color: #64748b;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  text-align: left;
}

.pipeline-th-index {
  width: 40px;
}

.pipeline-th-action {
  width: 60px;
}

.pipeline-row {
  background: #fff;
  transition:
    transform 0.25s ease,
    box-shadow 0.25s ease,
    border-color 0.25s ease;
}

.pipeline-row td {
  padding: 12px 16px;
  vertical-align: middle;
  border-top: 1px solid #f1f5f9;
  border-bottom: 1px solid #f1f5f9;
  background: #fff;
}

.pipeline-row td:first-child {
  border-left: 1px solid #f1f5f9;
  border-radius: 16px 0 0 16px;
}

.pipeline-row td:last-child {
  border-right: 1px solid #f1f5f9;
  border-radius: 0 16px 16px 0;
}

.pipeline-row:hover {
  transform: translateY(-1px);
  box-shadow: 0 8px 20px rgba(15, 23, 42, 0.04);
}

.pipeline-row:hover td {
  border-color: rgba(249, 115, 22, 0.45);
}

.pipeline-index-cell {
  font-size: 12px;
  font-weight: 950;
  color: #94a3b8;
  font-family: ui-monospace, SFMono-Regular, 'SF Mono', Menlo, monospace;
}

.pipeline-time-stack {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.pipeline-time-stack-top {
  font-family: ui-monospace, SFMono-Regular, 'SF Mono', Menlo, monospace;
  font-size: 12px;
  font-weight: 900;
  color: #475569;
  line-height: 1.2;
}

.pipeline-time-stack-top--publish {
  color: #2563eb;
}

.pipeline-time-stack-bottom {
  font-family: ui-monospace, SFMono-Regular, 'SF Mono', Menlo, monospace;
  font-size: 11px;
  font-weight: 800;
  color: #94a3b8;
  line-height: 1.2;
}

.pipeline-title-cell {
  font-size: 12px;
  font-weight: 950;
  font-style: italic;
  color: #0f172a;
  letter-spacing: -0.02em;
  line-height: 1.35;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.pipeline-topics-wrap {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
}

.pipeline-topic-pill {
  font-size: 10px;
  font-weight: 800;
  color: #2563eb;
  background: #eff6ff;
  padding: 2px 8px;
  border-radius: 6px;
}

.pipeline-script-preview {
  font-size: 11px;
  font-weight: 500;
  color: #475569;
  line-height: 1.6;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  max-width: 360px;
}

.pipeline-avatar-stack {
  display: flex;
  align-items: center;
}

.pipeline-avatar-item {
  width: 28px;
  height: 28px;
  border-radius: 50%;
  background: #fff;
  border: 2.5px solid #fff;
  box-shadow: 0 2px 4px rgba(15, 23, 42, 0.1);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 10px;
  font-weight: 950;
  color: #fff;
  margin-right: -10px;
  position: relative;
  transition: margin 0.25s ease;
}

.pipeline-avatar-stack:hover .pipeline-avatar-item {
  margin-right: 4px;
}

.pipeline-scope-switch {
  display: inline-flex;
  gap: 4px;
  margin-left: 12px;
  font-size: 12px;
}
.pipeline-scope-switch-btn {
  padding: 2px 8px;
  border-radius: 6px;
  border: 1px solid var(--el-border-color-lighter);
  background: transparent;
  color: var(--el-text-color-secondary);
  cursor: pointer;
}
.pipeline-scope-switch-btn.is-active {
  color: var(--el-color-primary);
  border-color: var(--el-color-primary-light-5);
  background: var(--el-color-primary-light-9);
}

.pipeline-invite-bar {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 10px;
  align-items: center;
}
.pipeline-invite-input {
  width: 140px;
  font-size: 12px;
  padding: 4px 8px;
  border-radius: 6px;
  border: 1px solid var(--el-border-color);
}
.pipeline-invite-select {
  font-size: 12px;
  padding: 4px 8px;
}
.pipeline-invite-submit {
  font-size: 12px;
  padding: 4px 12px;
  border-radius: 6px;
  border: none;
  background: var(--el-color-primary);
  color: #fff;
  cursor: pointer;
}

.pipeline-status-pill {
  padding: 8px 14px;
  border-radius: 10px;
  font-size: 13px;
  font-weight: 950;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  white-space: nowrap;
}

.pipeline-status-pill[data-status='待拍摄'] {
  background: #fee2e2;
  color: #ef4444;
}

.pipeline-status-pill[data-status='待剪辑'] {
  background: #fff7ed;
  color: #f59e0b;
}

.pipeline-status-pill[data-status='待发布'] {
  background: #eff6ff;
  color: #3b82f6;
}

.pipeline-status-pill[data-status='已发布'] {
  background: #ecfdf5;
  color: #10b981;
}

.pipeline-action-text-stack {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  min-width: 44px;
}

.pipeline-text-action {
  font-size: 11px;
  font-weight: 950;
  padding: 2px 6px;
  border-radius: 6px;
  border: none;
  background: transparent;
  cursor: pointer;
  text-align: center;
  transition: background 0.2s ease;
}

.pipeline-text-action--edit {
  color: #f97316;
}

.pipeline-text-action--edit:hover {
  background: #fff7ed;
}

.pipeline-text-action--delete {
  color: #ef4444;
}

.pipeline-text-action--delete:hover {
  background: #fef2f2;
}

.pipeline-detail-fade-enter-active,
.pipeline-detail-fade-leave-active {
  transition: opacity 0.28s ease;
}

.pipeline-detail-fade-enter-active .pipeline-detail-card,
.pipeline-detail-fade-leave-active .pipeline-detail-card {
  transition: transform 0.45s cubic-bezier(0.16, 1, 0.3, 1);
}

.pipeline-detail-fade-enter-from,
.pipeline-detail-fade-leave-to {
  opacity: 0;
}

.pipeline-detail-fade-enter-from .pipeline-detail-card,
.pipeline-detail-fade-leave-to .pipeline-detail-card {
  transform: translateY(36px);
}

.pipeline-detail-overlay {
  position: fixed;
  inset: 0;
  z-index: 5000;
  background: rgba(15, 23, 42, 0.4);
  backdrop-filter: blur(12px);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px;
}

.pipeline-detail-card {
  position: relative;
  width: min(1080px, 100%);
  height: min(85vh, 900px);
  background: #fff;
  border-radius: 48px;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  box-shadow: 0 50px 150px -30px rgba(15, 23, 42, 0.35);
}

.pipeline-detail-card--schedule-popover-open {
  overflow: visible;
}

.pipeline-detail-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  padding: 28px 32px 24px;
  border-bottom: 1px solid #f1f5f9;
  background: #fff;
}

.pipeline-detail-header--production {
  align-items: center;
  padding: 32px 48px 28px;
  border-bottom: 1.5px solid #f1f5f9;
}

.pipeline-detail-header--production .pipeline-detail-title {
  letter-spacing: -0.03em;
  color: #1e293b;
}

.pipeline-detail-header-main {
  display: flex;
  align-items: center;
  gap: 20px;
  min-width: 0;
}

.pipeline-detail-header-icon {
  flex-shrink: 0;
  width: 56px;
  height: 56px;
  border-radius: 16px;
  background: #f97316;
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow:
    0 14px 32px rgba(249, 115, 22, 0.35),
    0 8px 24px rgba(254, 215, 170, 0.45);
}

.pipeline-detail-header-text {
  min-width: 0;
}

.pipeline-detail-title {
  margin: 0;
  font-size: 22px;
  font-weight: 950;
  font-style: italic;
  letter-spacing: -0.02em;
  color: #0f172a;
  line-height: 1.25;
}

.pipeline-detail-subtitle {
  margin: 8px 0 0;
  font-size: 11px;
  font-weight: 800;
  color: #94a3b8;
  letter-spacing: 0.18em;
  text-transform: uppercase;
}

.pipeline-detail-close {
  flex-shrink: 0;
  width: 44px;
  height: 44px;
  border: none;
  border-radius: 999px;
  background: transparent;
  color: #cbd5e1;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition:
    background 0.2s ease,
    color 0.2s ease,
    transform 0.35s ease;
}

.pipeline-detail-close:hover {
  background: #f8fafc;
  color: #64748b;
}

.pipeline-detail-close--production {
  color: #94a3b8;
}

.pipeline-detail-close--production:hover {
  transform: rotate(90deg);
}

.pipeline-detail-body {
  flex: 1 1 0%;
  min-height: 0;
  display: flex;
  overflow: hidden;
}

.pipeline-detail-body--production {
  flex: 1 1 0%;
  min-height: 0;
}

.pipeline-detail-body--production.is-schedule-popover-open {
  overflow: visible;
}

.pipeline-surgical-main {
  flex: 1 1 0%;
  min-width: 0;
  padding: 48px;
  overflow-y: auto;
  background: #fff;
}

.pipeline-surgical-field {
  margin-bottom: 40px;
}

.pipeline-surgical-field:last-child {
  margin-bottom: 0;
}

.pipeline-surgical-field-label {
  display: block;
  font-size: 16px;
  font-weight: 900;
  color: #94a3b8;
  margin-bottom: 12px;
  text-transform: uppercase;
  letter-spacing: 1px;
}

.pipeline-surgical-field-value {
  font-size: 14px;
  font-weight: 950;
  color: #1e293b;
  letter-spacing: -0.5px;
  line-height: 1.3;
  /* font-style: italic; */
}

.pipeline-surgical-topics {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-top: 4px;
}

.pipeline-surgical-topic {
  font-size: 14px;
  font-weight: 800;
  color: #2563eb;
}

.pipeline-surgical-script-textarea {
  width: 100%;
  margin-top: 12px;
  min-height: 280px;
  resize: vertical;
  border: none;
  padding: 0;
  font-size: 14px;
  font-weight: 500;
  line-height: 1.9;
  color: #334155;
  font-family: inherit;
  outline: none;
  background: transparent;
}

.pipeline-detail-side--production {
  width: 400px;
  padding: 48px 40px 36px;
  gap: 32px;
  border-left: 1.5px solid #f1f5f9;
}

.pipeline-detail-side--production.is-schedule-popover-open {
  overflow: visible;
  z-index: 2;
}

.pipeline-config-label {
  letter-spacing: 1px;
  margin-bottom: 12px;
}

.pipeline-surgical-select-wrap {
  position: relative;
}

.pipeline-surgical-input-box {
  width: 100%;
  box-sizing: border-box;
  min-height: 56px;
  padding: 16px 44px 16px 20px;
  background: #fff;
  border: 1.5px solid #e2e8f0;
  border-radius: 20px;
  font-size: 14px;
  font-weight: 900;
  color: #1e293b;
  outline: none;
  transition: border-color 0.2s ease;
  appearance: none;
  cursor: pointer;
}

.pipeline-surgical-input-box:focus,
.pipeline-surgical-input-box:focus-within {
  border-color: #f97316;
}

.pipeline-surgical-select-wrap .pipeline-surgical-input-box {
  cursor: pointer;
}

.pipeline-surgical-select-chevron {
  position: absolute;
  right: 20px;
  top: 50%;
  transform: translateY(-50%);
  color: #cbd5e1;
  pointer-events: none;
}

.pipeline-surgical-input-box--assignees {
  display: flex;
  align-items: center;
  padding: 12px 16px;
  min-height: 56px;
  cursor: default;
}

.pipeline-assignee-pills {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  flex: 1;
}

.pipeline-assignee-pill {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 4px 10px;
  border-radius: 10px;
  background: #eff6ff;
  color: #2563eb;
  font-size: 12px;
  font-weight: 800;
}

.pipeline-assignee-pill-remove {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 0;
  border: none;
  background: transparent;
  color: inherit;
  cursor: pointer;
  opacity: 0.75;
  border-radius: 4px;
}

.pipeline-assignee-pill-remove:hover {
  opacity: 1;
}

.pipeline-assignee-add {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 4px;
  border: none;
  background: transparent;
  color: #cbd5e1;
  cursor: pointer;
  border-radius: 8px;
  transition:
    color 0.2s ease,
    background 0.2s ease;
}

.pipeline-assignee-add:hover {
  color: #2563eb;
  background: #f1f5f9;
}

.pipeline-assignee-section {
  position: relative;
}

.pipeline-assignee-dropdown {
  margin-top: 10px;
  padding: 12px;
  background: #fff;
  border: 1px solid #f1f5f9;
  border-radius: 18px;
  box-shadow: 0 16px 40px rgba(15, 23, 42, 0.1);
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.pipeline-assignee-dropdown-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  width: 100%;
  padding: 10px 12px;
  border: none;
  border-radius: 12px;
  background: transparent;
  cursor: pointer;
  text-align: left;
  transition: background 0.2s ease;
}

.pipeline-assignee-dropdown-row:hover {
  background: #f8fafc;
}

.pipeline-assignee-dropdown-name {
  font-size: 12px;
  font-weight: 700;
  color: #64748b;
}

.pipeline-assignee-dropdown-name.is-selected {
  color: #2563eb;
}

.pipeline-assignee-dropdown-check {
  flex-shrink: 0;
  color: #3b82f6;
}

.pipeline-unified-schedule {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 14px 18px;
  cursor: text;
  transition: border-color 0.2s ease, box-shadow 0.2s ease;
}

.pipeline-unified-schedule.is-schedule-picker-open {
  border-color: #f97316 !important;
  box-shadow: 0 0 0 3px rgba(249, 115, 22, 0.18);
}

.pipeline-schedule-inner {
  flex: 1;
  min-width: 0;
  border: none;
  outline: none;
  background: transparent;
  font-family: ui-monospace, SFMono-Regular, 'SF Mono', Menlo, monospace;
  font-size: 14px;
  font-weight: 900;
  color: #1e293b;
}

.pipeline-schedule-inner--time {
  flex: 0 0 72px;
  max-width: 88px;
}

.pipeline-schedule-wrap {
  position: relative;
  z-index: 1;
}

.pipeline-schedule-wrap.is-schedule-anchor-open {
  z-index: 30;
}

.pipeline-schedule-divider {
  width: 1px;
  height: 20px;
  flex-shrink: 0;
  background: #e2e8f0;
}

.pipeline-schedule-calendar-btn {
  flex-shrink: 0;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 4px;
  border: none;
  background: transparent;
  color: #cbd5e1;
  cursor: pointer;
  border-radius: 8px;
  transition:
    color 0.2s ease,
    background 0.2s ease;
}

.pipeline-schedule-calendar-btn:hover {
  color: #f97316;
  background: #fff7ed;
}

/* 预计发布档期：弹层内日历 + 时分（黄底区域，默认不展示） */
.pipeline-inline-datetime-panel--popover {
  position: absolute;
  left: 0;
  right: 0;
  top: calc(100% + 10px);
  z-index: 5100;
  margin-top: 0;
  padding: 16px 14px 14px;
  border-radius: 20px;
  background: linear-gradient(180deg, #fffbeb 0%, #fefce8 100%);
  border: 1px solid #fde68a;
  box-shadow:
    inset 0 1px 0 rgba(255, 255, 255, 0.8),
    0 24px 48px rgba(15, 23, 42, 0.12);
}

.pipeline-inline-dt-main {
  display: flex;
  align-items: stretch;
  gap: 16px;
}

.pipeline-inline-cal {
  flex: 1;
  min-width: 0;
}

.pipeline-inline-cal-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 10px;
}

.pipeline-inline-cal-nav {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 32px;
  height: 32px;
  padding: 0;
  border: none;
  border-radius: 10px;
  background: #fff;
  color: #64748b;
  cursor: pointer;
  box-shadow: 0 1px 3px rgba(15, 23, 42, 0.08);
  transition:
    background 0.2s ease,
    color 0.2s ease;
}

.pipeline-inline-cal-nav:hover {
  background: #f8fafc;
  color: #0f172a;
}

.pipeline-inline-cal-title {
  font-size: 14px;
  font-weight: 900;
  color: #1e293b;
  letter-spacing: 0.02em;
}

.pipeline-inline-cal-weekdays {
  display: grid;
  grid-template-columns: repeat(7, 1fr);
  gap: 4px;
  margin-bottom: 6px;
}

.pipeline-inline-cal-wd {
  text-align: center;
  font-size: 11px;
  font-weight: 800;
  color: #94a3b8;
}

.pipeline-inline-cal-grid {
  display: grid;
  grid-template-columns: repeat(7, 1fr);
  gap: 4px;
}

.pipeline-inline-cal-cell-placeholder {
  min-height: 34px;
}

.pipeline-inline-cal-day {
  min-height: 34px;
  border: none;
  border-radius: 10px;
  background: rgba(255, 255, 255, 0.65);
  font-size: 13px;
  font-weight: 800;
  color: #334155;
  cursor: pointer;
  transition:
    background 0.2s ease,
    color 0.2s ease,
    box-shadow 0.2s ease;
}

.pipeline-inline-cal-day:hover {
  background: #fff;
  color: #2563eb;
}

.pipeline-inline-cal-day.is-selected {
  background: #2563eb;
  color: #fff;
  box-shadow: 0 4px 12px rgba(37, 99, 235, 0.35);
}

.pipeline-inline-time-cols {
  display: flex;
  gap: 10px;
  flex-shrink: 0;
}

.pipeline-inline-time-col {
  display: flex;
  flex-direction: column;
  align-items: center;
  width: 52px;
}

.pipeline-inline-time-col-label {
  font-size: 10px;
  font-weight: 900;
  color: #94a3b8;
  margin-bottom: 6px;
  letter-spacing: 0.08em;
}

.pipeline-inline-time-scroll {
  width: 100%;
  max-height: 220px;
  overflow-y: auto;
  overflow-x: hidden;
  padding: 4px;
  border-radius: 14px;
  background: rgba(255, 255, 255, 0.85);
  border: 1px solid #fde68a;
  display: flex;
  flex-direction: column;
  gap: 2px;
  -webkit-overflow-scrolling: touch;
}

.pipeline-inline-time-scroll::-webkit-scrollbar {
  width: 4px;
}

.pipeline-inline-time-scroll::-webkit-scrollbar-thumb {
  background: #fcd34d;
  border-radius: 4px;
}

.pipeline-inline-time-item {
  flex-shrink: 0;
  width: 100%;
  padding: 6px 4px;
  border: none;
  border-radius: 8px;
  background: transparent;
  font-family: ui-monospace, SFMono-Regular, 'SF Mono', Menlo, monospace;
  font-size: 12px;
  font-weight: 800;
  color: #64748b;
  cursor: pointer;
  transition:
    background 0.15s ease,
    color 0.15s ease;
}

.pipeline-inline-time-item:hover {
  background: #eff6ff;
  color: #2563eb;
}

.pipeline-inline-time-item.is-active {
  background: #2563eb;
  color: #fff;
}

.pipeline-inline-dt-footer {
  display: flex;
  flex-direction: column;
  gap: 10px;
  margin-top: 14px;
  padding-top: 12px;
  border-top: 1px solid rgba(251, 191, 36, 0.35);
}

.pipeline-inline-dt-foot-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: flex-end;
  gap: 8px;
}

.pipeline-inline-dt-foot-row--secondary {
  justify-content: flex-end;
}

.pipeline-inline-dt-foot-row--primary {
  justify-content: flex-end;
}

.pipeline-inline-dt-foot-btn {
  padding: 8px 16px;
  border-radius: 12px;
  border: 1px solid #e2e8f0;
  background: #fff;
  font-size: 12px;
  font-weight: 800;
  color: #64748b;
  cursor: pointer;
  transition:
    border-color 0.2s ease,
    color 0.2s ease,
    background 0.2s ease;
}

.pipeline-inline-dt-foot-btn:hover {
  border-color: #cbd5e1;
  color: #0f172a;
  background: #f8fafc;
}

.pipeline-inline-dt-foot-btn--ghost {
  min-width: 72px;
}

.pipeline-inline-dt-foot-btn--confirm {
  min-width: 88px;
  border-color: #0f172a;
  background: #0f172a;
  color: #fff;
  font-weight: 950;
}

.pipeline-inline-dt-foot-btn--confirm:hover {
  border-color: #020617;
  background: #020617;
  color: #fff;
}

.pipeline-schedule-inner:read-only {
  cursor: pointer;
  color: #334155;
}

.pipeline-detail-side {
  width: 340px;
  flex-shrink: 0;
  padding: 36px 32px 28px;
  background: #fcfdfe;
  border-left: 1px solid #f1f5f9;
  display: flex;
  flex-direction: column;
  gap: 28px;
}

.pipeline-detail-field-label {
  display: block;
  font-size: 10px;
  font-weight: 950;
  color: #94a3b8;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  margin-bottom: 12px;
}

.pipeline-detail-side-footer {
  margin-top: auto;
  padding-top: 8px;
  display: flex;
  align-items: stretch;
  gap: 12px;
}

.pipeline-detail-delete-btn {
  flex: 1;
  min-width: 0;
  border: 1.5px solid #fecaca;
  border-radius: 24px;
  padding: 20px 16px;
  background: #fff;
  color: #dc2626;
  font-size: 15px;
  font-weight: 900;
  letter-spacing: 0.04em;
  cursor: pointer;
  transition:
    transform 0.25s ease,
    background 0.25s ease,
    border-color 0.25s ease;
}

.pipeline-detail-delete-btn:hover {
  transform: scale(1.02);
  background: #fef2f2;
  border-color: #f87171;
}

.pipeline-detail-delete-btn:active {
  transform: scale(0.99);
}

.pipeline-detail-sync-btn {
  flex: 1;
  min-width: 0;
  border: none;
  border-radius: 24px;
  padding: 20px 16px;
  background: #0f172a;
  color: #fff;
  font-size: 15px;
  font-weight: 900;
  letter-spacing: 0.04em;
  cursor: pointer;
  box-shadow: 0 10px 30px rgba(15, 23, 42, 0.15);
  transition:
    transform 0.25s ease,
    background 0.25s ease;
}

.pipeline-detail-sync-btn:hover {
  transform: scale(1.02);
  background: #020617;
}

.pipeline-detail-sync-btn:active {
  transform: scale(0.99);
}

.workspace-side-drawer--monitor :deep(.el-drawer) {
  max-width: min(1120px, 100vw);
  box-shadow: -20px 0 60px rgba(15, 23, 42, 0.08);
  display: flex;
  flex-direction: column;
  max-height: 100vh;
}

.workspace-side-drawer--monitor :deep(.el-drawer__header) {
  padding: 16px 16px 14px 20px;
  margin-bottom: 0 !important;
  border-bottom: 1px solid #f1f5f9;
  background: #fff;
}

.workspace-drawer-monitor-header-bar {
  display: contents;
}

.workspace-drawer-monitor-head {
  display: flex;
  align-items: center;
  gap: 12px;
  min-width: 0;
  flex: 0 0 auto;
}

.monitor-header-search-row {
  flex: 1 1 260px;
  min-width: 0;
  display: flex;
  align-items: center;
  gap: 10px;
}

.monitor-header-search-input {
  flex: 1;
  min-width: 0;
  height: 40px;
  padding: 0 14px;
  border-radius: 12px;
  border: 1px solid #e2e8f0;
  background: #fff;
  font-size: 12px;
  font-weight: 600;
  color: #0f172a;
  outline: none;
  box-shadow: 0 2px 10px rgba(15, 23, 42, 0.05);
  transition:
    border-color 0.2s ease,
    box-shadow 0.2s ease;
}

.monitor-header-search-input::placeholder {
  color: #94a3b8;
  font-weight: 500;
}

.monitor-header-search-input:focus {
  border-color: #93c5fd;
  box-shadow:
    0 2px 10px rgba(15, 23, 42, 0.05),
    0 0 0 3px rgba(37, 99, 235, 0.12);
}

.monitor-header-search-input:disabled {
  opacity: 0.65;
  cursor: not-allowed;
}

.monitor-header-follow-btn {
  flex-shrink: 0;
  height: 40px;
  padding: 0 22px;
  border: none;
  border-radius: 12px;
  background: #2563eb;
  color: #fff;
  font-size: 12px;
  font-weight: 950;
  letter-spacing: 0.04em;
  cursor: pointer;
  box-shadow: 0 8px 20px rgba(37, 99, 235, 0.22);
  transition:
    background 0.2s ease,
    box-shadow 0.2s ease,
    transform 0.15s ease;
}

.monitor-header-follow-btn:hover:not(:disabled) {
  background: #1d4ed8;
  box-shadow: 0 10px 24px rgba(37, 99, 235, 0.28);
}

.monitor-header-follow-btn:active:not(:disabled) {
  transform: scale(0.98);
}

.monitor-header-follow-btn:disabled {
  opacity: 0.65;
  cursor: not-allowed;
}

.workspace-drawer-monitor-icon-box {
  flex-shrink: 0;
  width: 32px;
  height: 32px;
  border-radius: 10px;
  background: #2563eb;
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 8px 20px rgba(37, 99, 235, 0.25);
}

.workspace-drawer-monitor-heading {
  margin: 0;
  font-size: 16px;
  font-weight: 950;
  font-style: italic;
  letter-spacing: -0.02em;
  color: #0f172a;
  line-height: 1.2;
}

.workspace-drawer-pane--monitor {
  flex: 1 1 0%;
  min-height: 0;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.monitor-drawer-body {
  flex: 1 1 0%;
  min-height: 0;
  display: flex;
  overflow: hidden;
  background: #fcfdfe;
}

.monitor-list-side {
  width: 260px;
  flex-shrink: 0;
  border-right: 1px solid #f1f5f9;
  padding: 20px 16px 16px;
  display: flex;
  flex-direction: column;
  background: #fff;
  min-height: 0;
  overflow: hidden;
  align-self: stretch;
}

/* 左侧列表仅在栏内滚动；抽屉整体不与右侧详情共用一个纵向滚动条 */
.monitor-follow-scroll {
  flex: 1 1 0%;
  min-height: 0;
  overflow-x: hidden;
  overflow-y: auto;
  padding-right: 2px;
  -webkit-overflow-scrolling: touch;
}

.monitor-follow-scroll::-webkit-scrollbar {
  width: 4px;
}

.monitor-follow-scroll::-webkit-scrollbar-thumb {
  background: #e2e8f0;
  border-radius: 4px;
}

.monitor-follow-section-label {
  font-size: 10px;
  font-weight: 950;
  color: #cbd5e1;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  margin-bottom: 16px;
  padding: 0 8px;
}

.monitor-list-loading,
.monitor-list-empty {
  font-size: 11px;
  color: #94a3b8;
  line-height: 1.5;
  padding: 8px 8px 16px;
  margin: 0;
}

.comp-card {
  width: 100%;
  padding: 12px 22px 12px 12px;
  border-radius: 14px;
  border: 1.5px solid #f1f5f9;
  margin-bottom: 10px;
  display: flex;
  align-items: center;
  gap: 10px;
  cursor: pointer;
  transition:
    border-color 0.2s ease,
    background 0.2s ease;
  position: relative;
  text-align: left;
  background: #fff;
  box-sizing: border-box;
  outline: none;
}

.comp-card:focus-visible {
  box-shadow: 0 0 0 2px rgba(37, 99, 235, 0.25);
}

.comp-card:hover {
  border-color: #2563eb;
  background: #f0f7ff;
}

.comp-card.active {
  border-color: #2563eb;
  background: #eff6ff;
}

.comp-avatar-mini {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  background: #e2e8f0;
  overflow: hidden;
  flex-shrink: 0;
}

.comp-avatar-img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}

.comp-avatar-fallback {
  width: 100%;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  font-weight: 950;
  color: #64748b;
  background: #e2e8f0;
}

.comp-card-text {
  min-width: 0;
  flex: 1;
}

.comp-card-name {
  font-size: 12px;
  font-weight: 950;
  color: #334155;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.comp-card-active-dot {
  position: absolute;
  right: 12px;
  top: 50%;
  transform: translateY(-50%);
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #3b82f6;
}

/* 右侧：仅中间详情+视频区滚动 */
.monitor-main-column {
  flex: 1 1 0%;
  min-width: 0;
  min-height: 0;
  display: flex;
  flex-direction: column;
  position: relative;
  overflow: hidden;
  background: #fcfdfe;
}

.monitor-main-scroll {
  flex: 1 1 0%;
  min-height: 0;
  overflow-x: hidden;
  overflow-y: auto;
  padding: 32px 32px 48px;
  background: #fcfdfe;
  -webkit-overflow-scrolling: touch;
  display: flex;
  flex-direction: column;
}

.monitor-profile-row {
  display: flex;
  align-items: center;
  gap: 28px;
  margin-bottom: 40px;
}

.monitor-default-page {
  flex: 1 1 auto;
  min-height: min(400px, 60vh);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 24px 24px 40px;
  text-align: center;
}

.monitor-default-empty {
  max-width: 400px;
  display: flex;
  flex-direction: column;
  align-items: center;
}

/* 雷达：双环脉冲 + 锥形光束旋转（对齐参考稿） */
.monitor-default-radar-container {
  width: 140px;
  height: 140px;
  margin-bottom: 32px;
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #fff;
  border-radius: 48px;
  box-shadow: 0 15px 35px rgba(15, 23, 42, 0.06);
  overflow: hidden;
  color: #2563eb;
}

.monitor-default-radar-circle {
  position: absolute;
  inset: 0;
  border: 2px solid rgba(37, 99, 235, 0.12);
  border-radius: 48px;
  pointer-events: none;
  animation: monitor-radar-pulse-ring 2s ease-out infinite;
}

.monitor-default-radar-circle--delay {
  animation-delay: 0.5s;
}

@keyframes monitor-radar-pulse-ring {
  0% {
    transform: scale(1);
    opacity: 0.9;
  }
  100% {
    transform: scale(1.38);
    opacity: 0;
  }
}

.monitor-default-radar-beam {
  position: absolute;
  inset: 10%;
  border-radius: 50%;
  pointer-events: none;
  z-index: 1;
  background: conic-gradient(
    from 0deg,
    rgba(37, 99, 235, 0.28) 0deg,
    rgba(37, 99, 235, 0.12) 52deg,
    transparent 72deg,
    transparent 360deg
  );
  animation: monitor-radar-spin 2.8s linear infinite;
}

@keyframes monitor-radar-spin {
  from {
    transform: rotate(0deg);
  }
  to {
    transform: rotate(360deg);
  }
}

.monitor-default-radar-center-icon {
  position: relative;
  z-index: 2;
  flex-shrink: 0;
  opacity: 0.92;
}

.monitor-default-empty-title {
  margin: 0 0 16px;
  font-size: 24px;
  font-weight: 950;
  font-style: italic;
  color: #1e293b;
  letter-spacing: -0.02em;
  line-height: 1.2;
}

.monitor-default-empty-desc {
  margin: 0;
  font-size: 14px;
  font-weight: 500;
  color: #94a3b8;
  line-height: 1.7;
}

.monitor-default-empty-warn {
  display: block;
  margin-top: 14px;
  font-size: 13px;
  font-weight: 600;
  color: #64748b;
  line-height: 1.6;
}

.monitor-default-empty-desc--submitting .monitor-default-empty-warn {
  margin-top: 0;
}

.monitor-default-empty-scanning {
  display: block;
  margin-top: 12px;
  font-size: 13px;
  font-weight: 500;
  color: #94a3b8;
  opacity: 0.85;
  line-height: 1.6;
}

.monitor-profile-avatar-wrap {
  width: 96px;
  height: 96px;
  border-radius: 36px;
  border: 4px solid #fff;
  overflow: hidden;
  flex-shrink: 0;
  background: #e2e8f0;
  box-shadow: inset 0 2px 8px rgba(15, 23, 42, 0.06);
}

.monitor-profile-avatar {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}

.monitor-profile-avatar-fallback {
  width: 100%;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 36px;
  font-weight: 950;
  color: #64748b;
  background: linear-gradient(145deg, #e2e8f0, #f1f5f9);
}

.monitor-profile-meta {
  flex: 1 1 0%;
  min-width: 0;
}

.monitor-profile-name {
  margin: 0 0 16px;
  font-size: 28px;
  font-weight: 950;
  letter-spacing: -0.03em;
  color: #0f172a;
  line-height: 1.15;
}

.monitor-stat-row {
  display: flex;
  flex-wrap: wrap;
  gap: 28px 40px;
}

.monitor-stat-pill {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 2px;
}

.monitor-stat-val {
  font-size: 15px;
  font-weight: 950;
  color: #0f172a;
  letter-spacing: -0.02em;
}

.monitor-stat-val--blue {
  color: #2563eb;
}

.monitor-stat-lab {
  font-size: 11px;
  font-weight: 600;
  color: #64748b;
}

.monitor-refresh-profile-btn {
  flex-shrink: 0;
  align-self: center;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 10px 14px;
  border-radius: 14px;
  border: 1.5px solid #e2e8f0;
  background: #fff;
  color: #475569;
  font-size: 11px;
  font-weight: 950;
  letter-spacing: 0.06em;
  cursor: pointer;
  transition:
    border-color 0.2s ease,
    background 0.2s ease,
    color 0.2s ease,
    transform 0.15s ease,
    opacity 0.2s ease;
}

.monitor-refresh-profile-btn:hover:not(:disabled) {
  border-color: #cbd5e1;
  background: #f8fafc;
  color: #334155;
}

.monitor-refresh-profile-btn:active:not(:disabled) {
  transform: scale(0.98);
}

.monitor-refresh-profile-btn:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

.monitor-refresh-profile-icon {
  flex-shrink: 0;
  opacity: 0.9;
}

.monitor-refresh-profile-icon--spin {
  animation: monitor-refresh-spin 0.75s linear infinite;
}

@keyframes monitor-refresh-spin {
  to {
    transform: rotate(360deg);
  }
}

.monitor-profile-actions {
  flex-shrink: 0;
  align-self: center;
  margin-left: auto;
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
  justify-content: flex-end;
}

.monitor-douyin-btn {
  padding: 10px 16px;
  border-radius: 14px;
  border: 1.5px solid #2563eb;
  background: #fff;
  color: #1d4ed8;
  font-size: 11px;
  font-weight: 950;
  letter-spacing: 0.08em;
  cursor: pointer;
  transition:
    border-color 0.2s ease,
    background 0.2s ease,
    color 0.2s ease,
    transform 0.15s ease;
}

.monitor-douyin-btn:hover {
  border-color: #1d4ed8;
  color: #1e40af;
  background: #eff6ff;
}

.monitor-douyin-btn:active {
  transform: scale(0.98);
}

.monitor-deep-report-btn {
  flex-shrink: 0;
  padding: 10px 18px;
  border: none;
  border-radius: 14px;
  background: #0f172a;
  color: #fff;
  font-size: 10px;
  font-weight: 950;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  cursor: pointer;
  transition:
    background 0.2s ease,
    transform 0.15s ease;
}

.monitor-deep-report-btn:hover {
  background: #020617;
}

.monitor-deep-report-btn:active {
  transform: scale(0.98);
}

.monitor-cancel-watch-btn {
  flex-shrink: 0;
  padding: 10px 16px;
  border-radius: 14px;
  border: 1.5px solid #fecaca;
  background: #fff;
  color: #b91c1c;
  font-size: 11px;
  font-weight: 950;
  letter-spacing: 0.06em;
  cursor: pointer;
  transition:
    border-color 0.2s ease,
    background 0.2s ease,
    color 0.2s ease,
    transform 0.15s ease;
}

.monitor-cancel-watch-btn:hover {
  border-color: #f87171;
  background: #fef2f2;
  color: #991b1b;
}

.monitor-cancel-watch-btn:active {
  transform: scale(0.98);
}

.monitor-section-head-row {
  margin-bottom: 24px;
}

.monitor-viral-title {
  margin: 0;
  display: inline-flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
  font-weight: 950;
  font-style: italic;
  color: #0f172a;
  letter-spacing: -0.02em;
}

.monitor-viral-flame {
  flex-shrink: 0;
  color: #f97316;
}

/* 竖屏 9:16：每行 3 条均分宽度，在区域内尽量大又不过宽 */
.video-grid-monitor {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 18px 16px;
  padding-bottom: 24px;
}

@media (max-width: 960px) {
  .video-grid-monitor {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 520px) {
  .video-grid-monitor {
    grid-template-columns: 1fr;
  }
}

.monitor-videos-loading,
.monitor-videos-empty {
  font-size: 12px;
  color: #64748b;
  margin: 0 0 20px;
}

.video-item-v {
  aspect-ratio: 12 / 16;
  background: #0f172a;
  border-radius: 18px;
  overflow: hidden;
  position: relative;
  box-shadow: 0 12px 32px rgba(15, 23, 42, 0.2);
  cursor: pointer;
}

.video-item-v-cover {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  object-fit: cover;
  z-index: 0;
}

.video-item-v:hover .video-item-v-overlay {
  opacity: 1;
}

.video-item-v-stats-rail {
  position: relative;
  z-index: 2;
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  align-items: center;
  column-gap: 4px;
  row-gap: 6px;
  margin-top: 8px;
  padding: 8px 8px;
  width: 100%;
  max-width: 100%;
  box-sizing: border-box;
  align-self: stretch;
  border-radius: 12px;
  background: rgba(15, 23, 42, 0.42);
  backdrop-filter: blur(6px);
  pointer-events: none;
}

.video-item-v-stat-row {
  display: flex;
  flex-direction: row;
  align-items: center;
  justify-content: center;
  gap: 5px;
  min-width: 0;
}

.video-item-v-stat-num {
  font-size: 10px;
  font-weight: 800;
  color: rgba(255, 255, 255, 0.96);
  letter-spacing: 0.02em;
  text-shadow: 0 1px 4px rgba(0, 0, 0, 0.55);
  line-height: 1;
  text-align: left;
  flex-shrink: 0;
  min-width: 0;
}

.video-item-v-stat-icon {
  flex-shrink: 0;
  opacity: 0.95;
  color: rgba(255, 255, 255, 0.95);
}

.video-item-v-bottom {
  position: absolute;
  bottom: 0;
  left: 0;
  right: 0;
  z-index: 2;
  display: flex;
  flex-direction: column;
  align-items: stretch;
  padding: 12px 12px 10px;
  background: linear-gradient(180deg, transparent 0%, rgba(15, 23, 42, 0.25) 28%, rgba(15, 23, 42, 0.82) 100%);
  border-radius: 0 0 16px 16px;
}

.video-item-v-caption {
  position: relative;
  margin-bottom: 0;
  font-size: 11px;
  font-weight: 700;
  color: #fff;
  line-height: 1.45;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  text-shadow: 0 1px 8px rgba(0, 0, 0, 0.65);
}

.video-item-v-overlay {
  position: absolute;
  inset: 0;
  z-index: 3;
  background: rgba(37, 99, 235, 0.4);
  backdrop-filter: blur(4px);
  display: flex;
  align-items: center;
  justify-content: center;
  opacity: 0;
  transition: opacity 0.2s ease;
}

.video-item-v-actions {
  display: flex;
  flex-direction: column;
  align-items: stretch;
  gap: 10px;
  width: min(200px, 72%);
}

.video-item-v-copy-btn,
.video-item-v-extract-btn {
  border: none;
  padding: 10px 22px;
  border-radius: 999px;
  background: #fff;
  color: #0f172a;
  font-size: 11px;
  font-weight: 950;
  letter-spacing: 0.04em;
  cursor: pointer;
  box-shadow: 0 12px 32px rgba(0, 0, 0, 0.2);
  transition:
    transform 0.15s ease,
    box-shadow 0.2s ease;
}

.video-item-v-extract-btn {
  color: #ea580c;
}

.video-item-v-copy-btn:hover,
.video-item-v-extract-btn:hover {
  box-shadow: 0 16px 40px rgba(0, 0, 0, 0.22);
}

.video-item-v-copy-btn:active,
.video-item-v-extract-btn:active {
  transform: scale(0.97);
}

.monitor-videos-more {
  display: block;
  width: 100%;
  max-width: 280px;
  margin: 8px auto 24px;
  padding: 10px 16px;
  border-radius: 12px;
  border: 1px solid #e2e8f0;
  background: #fff;
  font-size: 12px;
  font-weight: 700;
  color: #2563eb;
  cursor: pointer;
  transition:
    background 0.2s ease,
    border-color 0.2s ease;
}

.monitor-videos-more:hover:not(:disabled) {
  background: #eff6ff;
  border-color: #93c5fd;
}

.monitor-videos-more:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.workspace-drawer-refine-dismiss-btn {
  flex-shrink: 0;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 36px;
  height: 36px;
  margin: 0 2px 0 0;
  padding: 0;
  border: none;
  border-radius: 10px;
  background: transparent;
  color: #cbd5e1;
  cursor: pointer;
  transition:
    background 0.2s ease,
    color 0.2s ease;
}

.workspace-drawer-refine-dismiss-btn:hover {
  color: #f97316;
  background: #f8fafc;
}

.workspace-drawer-refine-dismiss-icon {
  flex-shrink: 0;
}

.workspace-side-drawer--inspiration :deep(.el-drawer) {
  display: flex;
  flex-direction: column;
  max-height: 100vh;
  height: 100%;
}

.workspace-side-drawer--inspiration :deep(.el-drawer__header) {
  flex-shrink: 0;
  background: #fff;
  margin-bottom: 0 !important;
  border-bottom: 1px solid #f8fafc;
}

.workspace-side-drawer--inspiration :deep(.el-drawer__body) {
  flex: 1 1 0%;
  min-height: 0;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.workspace-side-drawer--refine :deep(.el-drawer) {
  display: flex;
  flex-direction: column;
  max-height: 100vh;
  height: 100%;
}

.workspace-side-drawer--refine :deep(.el-drawer__header) {
  flex-shrink: 0;
  margin-bottom: 0 !important;
  border-bottom: 1px solid #f1f5f9;
  background: #fff;
}

.workspace-side-drawer--refine :deep(.el-drawer__body) {
  flex: 1 1 0%;
  min-height: 0;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.insp-drawer-back-btn {
  flex-shrink: 0;
  width: 36px;
  height: 36px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border: none;
  border-radius: 10px;
  background: transparent;
  color: #cbd5e1;
  cursor: pointer;
  transition:
    background 0.2s ease,
    color 0.2s ease;
}

.insp-drawer-back-btn:hover {
  background: #f8fafc;
  color: #f97316;
}

.workspace-drawer-pane {
  flex: 1;
  min-height: 0;
  overflow: auto;
  padding: 0 4px 20px;
  display: flex;
  flex-direction: column;
}

.workspace-drawer-pane--trends {
  padding: 0;
  overflow: hidden;
  background: #ffffff;
}

.workspace-drawer-pane--inspiration {
  flex: 1 1 0%;
  min-height: 0;
  padding: 0;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  background: #ffffff;
}

.workspace-drawer-pane--refine {
  flex: 1;
  min-height: 0;
  padding: 0;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  background: #fcfdfe;
}

.refine-drawer-inner {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.refine-drawer-scroll {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  overflow-y: auto;
  overflow-x: hidden;
  /* padding: 24px; */
  background: #fcfdfe;
  scrollbar-width: thin;
}

/* 与 transition 子节点一同撑满可滚动区 */
.refine-drawer-scroll > * {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
}

.refine-drawer-scroll::-webkit-scrollbar {
  width: 4px;
}

.refine-drawer-scroll::-webkit-scrollbar-thumb {
  background: #e2e8f0;
  border-radius: 10px;
}

.refine-empty-state {
  min-height: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 40px 24px 48px;
  text-align: center;
  box-sizing: border-box;
}

.refine-empty-icon-wrap {
  position: relative;
  width: 110px;
  height: 110px;
  margin-bottom: 32px;
  background: #fff;
  border-radius: 32px;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 20px 40px rgba(0, 0, 0, 0.03);
}

.refine-empty-pencil {
  color: #f97316;
}

.refine-empty-sparkle {
  position: absolute;
  top: -10px;
  right: -10px;
  color: #fbbf24;
  animation: refineSparkleBounce 2s ease-in-out infinite;
}

@keyframes refineSparkleBounce {
  0%,
  100% {
    transform: translateY(0);
  }
  50% {
    transform: translateY(-4px);
  }
}

.refine-empty-title {
  margin: 0 0 12px;
  font-size: 20px;
  font-weight: 950;
  color: #1e293b;
}

.refine-empty-desc {
  margin: 0;
  font-size: 13px;
  font-weight: 500;
  color: #94a3b8;
  line-height: 1.8;
  max-width: 280px;
}

.refine-empty-highlight {
  font-weight: 800;
  color: #64748b;
}

.refine-active-container {
  min-height: 100%;
  display: flex;
  flex-direction: column;
}

.refine-card {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-height: 0;
  background: #fff;
  border: 1.5px solid #f1f5f9;
  border-radius: 24px;
  overflow: hidden;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.01);
}

.refine-card-header {
  flex-shrink: 0;
  padding: 16px 20px;
  border-bottom: 1px solid #f1f5f9;
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: #fff;
}

.refine-card-label {
  font-size: 12px;
  font-weight: 800;
  color: #94a3b8;
}

.refine-btn-copy {
  padding: 6px 14px;
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  font-size: 12px;
  font-weight: 800;
  color: #64748b;
  cursor: pointer;
  font-family: inherit;
  transition:
    border-color 0.2s ease,
    color 0.2s ease,
    background 0.2s ease;
}

.refine-btn-copy:hover {
  background: #fff;
  border-color: #f97316;
  color: #f97316;
}

.refine-card-body {
  flex: 1;
  min-height: 200px;
  display: flex;
  flex-direction: column;
  background: #fcfdfe;
}

.refine-textarea {
  flex: 1;
  width: 100%;
  min-height: 200px;
  padding: 24px;
  margin: 0;
  border: none;
  border-radius: 0;
  resize: vertical;
  font-size: 14px;
  line-height: 1.8;
  font-weight: 500;
  color: #475569;
  background: #fcfdfe;
  outline: none;
  font-family: inherit;
  box-sizing: border-box;
}

.refine-textarea::placeholder {
  color: #94a3b8;
}

.refine-textarea:focus {
  box-shadow: inset 0 0 0 1px rgba(249, 115, 22, 0.2);
}

.refine-drawer-footer {
  flex-shrink: 0;
  padding: 6px 0px 0px;
  background: #fcfdfe;
  border-top: 1px solid #f1f5f9;
  z-index: 2;
}

.refine-stats-row {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px 10px;
  padding: 12px 16px;
  background: #f8fafc;
  border-radius: 16px;
  border: 1px solid #f1f5f9;
  font-size: 13px;
  font-weight: 800;
  color: #64748b;
}

/* 字符数 / 预计时长 / 加入任务生产 / 复制文案 */
.refine-stat-col {
  flex: 1 1 0;
  min-width: 0;
  display: flex;
  align-items: center;
  white-space: nowrap;
}

.refine-stat-col--start {
  justify-content: flex-start;
}

.refine-stat-col--center {
  justify-content: center;
}

.refine-stat-col--pipeline {
  flex: 1 1 auto;
  min-width: 0;
  display: flex;
  align-items: center;
  justify-content: center;
}

.refine-stat-col--end {
  justify-content: flex-end;
}

.refine-btn-pipeline--bar {
  padding: 8px 14px;
  border-radius: 12px;
  border: 1.5px solid #fdba74;
  background: #fff7ed;
  color: #c2410c;
  font-size: 12px;
  font-weight: 900;
  cursor: pointer;
  white-space: nowrap;
  transition:
    background 0.2s ease,
    border-color 0.2s ease,
    color 0.2s ease;
}

.refine-btn-pipeline--bar:hover {
  background: #ffedd5;
  border-color: #f97316;
  color: #9a3412;
}

.refine-btn-copy--bar {
  color: #1d4ed8;
  border-color: #93c5fd;
  background: #eff6ff;
  font-weight: 900;
  flex-shrink: 0;
}

.refine-btn-copy--bar:hover {
  color: #1e3a8a;
  border-color: #3b82f6;
  background: #dbeafe;
}

.refine-stat-value {
  color: #1e293b;
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  font-size: 15px;
  margin-left: 4px;
}

.workspace-drawer-trends {
  min-height: 200px;
}

/* 灵感内层铺满面板高度，底栏才能贴在抽屉可视区域底部（避免列表短时按钮跟在卡片后） */
.workspace-drawer-inspiration {
  min-height: 0;
}

.workspace-drawer-trends {
  border-top: none;
  padding-top: 0;
}

/* 右侧「文案精炼」顶栏：与中间 .main-chat-header 同高 56px，上下边线 */
.right-title-bar {
  flex-shrink: 0;
  height: 56px;
  min-height: 56px;
  max-height: 56px;
  box-sizing: border-box;
  display: flex;
  align-items: center;
  padding: 0 20px;
  margin: 0 -12px 12px -12px;
  border-top: 1px solid rgba(0, 0, 0, 0.06);
  border-bottom: 1px solid rgba(0, 0, 0, 0.06);
  background: #ffffff;
}

.right-title-bar .right-title {
  margin: 0;
  font-size: 18px;
  font-weight: 700;
  color: #1e293b;
  line-height: 1.2;
}

.inspiration-section {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-height: 0;
  padding: 0 32px;
}

.inspiration-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 24px;
}

.inspiration-title-wrap {
  display: flex;
  align-items: center;
  gap: 8px;
}

.inspiration-title {
  font-size: 14px;
  font-weight: 700;
  color: #64748b;
  margin: 0;
}

.inspiration-list {
  flex: 1;
  overflow-y: auto;
  min-height: 0;
  display: flex;
  flex-direction: column;
  gap: 16px;
  padding-right: 8px;
  /* padding-bottom: 40px; */
}

.inspiration-list::-webkit-scrollbar {
  width: 4px;
}

.inspiration-list::-webkit-scrollbar-thumb {
  background: #e2e8f0;
  border-radius: 8px;
}

.inspiration-item {
  padding: 20px;
  background: #fff;
  border: 1px solid #f1f5f9;
  border-radius: 22px;
  cursor: pointer;
  transition: all 0.2s;
}

.inspiration-item:hover {
  border-color: #fed7aa;
  box-shadow: 0 4px 12px rgba(249, 115, 22, 0.08);
}

.inspiration-item-text {
  font-size: 14px;
  font-weight: 700;
  color: #475569;
  line-height: 1.6;
  margin: 0 0 16px 0;
  transition: color 0.2s;
}

.inspiration-item:hover .inspiration-item-text {
  color: #1e293b;
}

.inspiration-item-meta {
  display: flex;
  align-items: center;
  gap: 10px;
}

.inspiration-item-meta .inspiration-item-delete {
  margin-left: auto;
}

.inspiration-item-date {
  font-size: 10px;
  color: #cbd5e1;
  font-family: ui-monospace, monospace;
}

.inspiration-item-tag {
  padding: 4px 10px;
  background: #f8fafc;
  border-radius: 8px;
  font-size: 10px;
  font-weight: 700;
  color: #94a3b8;
  transition: all 0.2s;
}

.inspiration-item:hover .inspiration-item-tag {
  background: #fff7ed;
  color: #f97316;
}

/* 中间主创作区 */
.panel-main {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  background: #fff;
  position: relative;
  overflow-x: hidden;
}

.main-chat-header {
  min-height: 56px;
  height: auto;
  max-height: 56px;
  border-bottom: 1px solid rgba(0, 0, 0, 0.06);
  display: flex;
  align-items: center;
  justify-content: flex-start;
  gap: 12px;
  padding: 0 20px;
  flex-shrink: 0;
  overflow: visible;
  opacity: 1;
  position: sticky;
  top: 0;
  z-index: 20;
}

.main-chat-header--premium {
  background: #ffffff;
  border-bottom-color: rgba(0, 0, 0, 0.05);
}

/* 左侧：与右侧工具胶囊同节奏间距 */
.header-left-cluster {
  display: flex;
  align-items: center;
  gap: 8px;
  flex: 1 1 auto;
  min-width: 0;
  position: relative;
  z-index: 1;
}

/* 中间：文案精炼 / 灵感碎片 / 蹭热点（原固定右栏入口） */
.header-center-rail {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-shrink: 0;
}

.header-tool-chip {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 12px;
  border-radius: 999px;
  border: 1px solid #e2e8f0;
  background: #f8fafc;
  color: #475569;
  font-size: 12px;
  font-weight: 800;
  cursor: pointer;
  transition:
    border-color 0.2s ease,
    background 0.2s ease,
    color 0.2s ease,
    box-shadow 0.2s ease;
  font-family: inherit;
  line-height: 1.2;
}

/* 对标账号监控：青绿系，与其它胶囊区分 */
.header-tool-chip--monitor {
  background: #ecfdf5;
  border-color: #6ee7b7;
  color: #047857;
}

.header-tool-chip--monitor:hover:not(.is-active) {
  background: #d1fae5;
  border-color: #34d399;
  color: #065f46;
}

/* 提取文案：与输入区原高亮胶囊一致的中性底 */
.header-tool-chip--extract {
  background: #eff6ff;
  border-color: #93c5fd;
  color: #1d4ed8;
}

.header-tool-chip--extract:hover:not(.is-active) {
  border-color: #3b82f6;
  color: #1e40af;
  background: #dbeafe;
}

/* 四色区分：蓝 / 橙 / 紫 / 玫红 */
.header-tool-chip--refine {
  background: #fffbeb;
  border-color: #fcd34d;
  color: #b45309;
}

.header-tool-chip--refine:hover:not(.is-active) {
  background: #fef3c7;
  border-color: #fbbf24;
  color: #92400e;
}

.header-tool-chip--inspiration {
  background: #faf5ff;
  border-color: #d8b4fe;
  color: #6d28d9;
}

.header-tool-chip--inspiration:hover:not(.is-active) {
  background: #f3e8ff;
  border-color: #c084fc;
  color: #5b21b6;
}

.header-tool-chip--trends {
  background: #fff1f2;
  border-color: #fda4af;
  color: #e11d48;
}

.header-tool-chip--trends:hover:not(.is-active) {
  background: #ffe4e6;
  border-color: #fb7185;
  color: #be123c;
}

/* 排产看板：青色系，与监控绿 / 蓝 / 黄 / 紫 / 玫红区分 */
.header-tool-chip--production {
  background: #ecfeff;
  border-color: #67e8f9;
  color: #0e7490;
}

.header-tool-chip--production:hover:not(.is-active) {
  background: #cffafe;
  border-color: #22d3ee;
  color: #155e75;
}

.header-tool-chip.is-active {
  border-color: #f97316;
  background: linear-gradient(135deg, #fff7ed 0%, #ffedd5 100%);
  color: #c2410c;
  box-shadow: 0 0 0 1px rgba(249, 115, 22, 0.25);
}

.header-tool-chip-lucide {
  flex-shrink: 0;
  color: inherit;
}

/* 弹出/收回工作流：与「文案精炼」同系浅琥珀描边，体量与右侧 chip 一致 */
.header-tool-chip--return-workflow {
  background: #fffbeb;
  border-color: #fcd34d;
  color: #b45309;
}

.header-tool-chip--return-workflow:hover:not(:disabled):not(.is-active) {
  background: #fef3c7;
  border-color: #fbbf24;
  color: #92400e;
}

.header-tool-chip--return-workflow:disabled {
  opacity: 0.45;
  cursor: not-allowed;
  pointer-events: none;
}

.header-tool-chip--return-workflow:disabled.is-active {
  opacity: 1;
}

/* 当前 AI 任务：轻量灰底描边胶囊（非 button，避免继承右侧 chip 的 hover/cursor） */
.header-task-pill {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 6px 12px;
  border-radius: 999px;
  border: 1px solid #e2e8f0;
  background: #f8fafc;
  color: #64748b;
  font-size: 12px;
  font-weight: 800;
  line-height: 1.2;
  font-family: inherit;
  box-sizing: border-box;
  flex-shrink: 1;
  min-width: 0;
}

.header-task-pill--workspace {
  max-width: min(340px, 42vw);
}

.header-task-pill__icon {
  flex-shrink: 0;
  color: #f97316;
}

.header-task-pill__label {
  flex-shrink: 0;
  color: #ea580c;
  letter-spacing: 0.02em;
}

.header-task-pill__divider {
  width: 1px;
  height: 12px;
  background: #e2e8f0;
  flex-shrink: 0;
}

.header-task-pill__title {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  color: #475569;
  font-weight: 800;
}

/* 右侧：仅 AI 引擎状态 */
.header-right-solo {
  display: flex;
  align-items: center;
  flex-shrink: 0;
  min-width: 0;
  margin-left: auto;
  z-index: 3;
}

.engine-status-premium {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  /* height: 44px; */
  padding: 8px 18px;
  background: #f0fdf4;
  border: 1px solid #dcfce7;
  border-radius: 16px;
  flex-shrink: 0;
}

.status-light-core {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #10b981;
  position: relative;
  flex-shrink: 0;
}

.status-light-core::after {
  content: '';
  position: absolute;
  inset: -4px;
  border-radius: 50%;
  background: #10b981;
  opacity: 0.4;
  animation: status-light-pulse 2s infinite ease-in-out;
}

@keyframes status-light-pulse {
  0% {
    transform: scale(1);
    opacity: 0.4;
  }
  50% {
    transform: scale(2.5);
    opacity: 0;
  }
  100% {
    transform: scale(1);
    opacity: 0.4;
  }
}

.engine-status-premium-text {
  font-size: 14px;
  font-weight: 900;
  color: #059669;
  letter-spacing: 0.08em;
  white-space: nowrap;
}

@media (max-width: 1100px) {
  .header-task-pill__title {
    max-width: min(200px, 30vw);
  }
}

@media (max-width: 720px) {
  .main-chat-header {
    padding: 0 16px;
    flex-wrap: wrap;
    min-height: auto;
    max-height: none;
    padding-top: 10px;
    padding-bottom: 10px;
    gap: 12px;
  }

  .left-back-wrap {
    min-height: auto;
    height: auto;
    max-height: none;
    padding: 10px 16px;
    align-items: flex-start;
  }

  .header-left-cluster {
    flex-wrap: wrap;
    width: 100%;
  }

  .header-center-rail {
    width: 100%;
    justify-content: flex-start;
    flex-wrap: wrap;
    gap: 6px;
  }

  .header-tool-chip span {
    display: none;
  }

  .header-tool-chip {
    padding: 7px 9px;
  }

  .header-right-solo {
    width: 100%;
    flex-wrap: wrap;
    justify-content: flex-end;
    margin-left: 0;
  }

  .header-task-pill--workspace {
    max-width: min(280px, 88vw);
  }
}

.matrix-loading {
  display: flex;
  align-items: center;
  justify-content: center;
  flex: 1;
  min-height: 200px;
  font-size: 14px;
  color: #94a3b8;
}

.matrix-skeleton-wrap {
  width: 100%;
  display: flex;
  flex-direction: column;
  gap: 0;
}

.matrix-workflow-skeleton-card {
  position: relative;
  overflow: hidden;
  background: #fff;
  border-radius: 24px;
  padding: 28px;
  border: 1.5px solid #f1f5f9;
  box-shadow: 0 4px 20px rgba(15, 23, 42, 0.03);
  display: flex;
  flex-direction: column;
  gap: 0;
  min-height: 260px;
}

.matrix-workflow-skeleton-num {
  position: absolute;
  right: -10px;
  top: -10px;
  font-size: 100px;
  font-weight: 950;
  color: #f1f5f9;
  line-height: 1;
  user-select: none;
  opacity: 0.7;
  pointer-events: none;
  z-index: 0;
}

.matrix-workflow-skeleton-header-row {
  position: relative;
  z-index: 1;
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 24px;
}

.matrix-workflow-skeleton-icon,
.matrix-workflow-skeleton-cat,
.matrix-workflow-skeleton-title,
.matrix-workflow-skeleton-desc,
.matrix-skeleton-head-line,
.matrix-skeleton-pill-orange,
.matrix-ext-skeleton-icon,
.matrix-ext-skeleton-title,
.matrix-ext-skeleton-desc,
.matrix-ext-tab-skeleton {
  background: linear-gradient(90deg, #f1f5f9 25%, #e2e8f0 50%, #f1f5f9 75%);
  background-size: 200% 100%;
  animation: outputPanelLoading 1.8s infinite linear;
}

.matrix-workflow-skeleton-icon {
  width: 40px;
  height: 40px;
  border-radius: 12px;
  flex-shrink: 0;
}

.matrix-workflow-skeleton-cat {
  width: 72px;
  height: 14px;
  border-radius: 6px;
}

.matrix-workflow-skeleton-title {
  position: relative;
  z-index: 1;
  width: 48%;
  height: 20px;
  border-radius: 8px;
  margin-bottom: 12px;
}

.matrix-workflow-skeleton-desc {
  position: relative;
  z-index: 1;
  width: 100%;
  height: 12px;
  border-radius: 6px;
}

.matrix-skeleton-pill-orange {
  width: 10px;
  height: 24px;
  border-radius: 999px;
  flex-shrink: 0;
}

.matrix-skeleton-head-line {
  width: 280px;
  max-width: 70%;
  height: 22px;
  border-radius: 8px;
}

.matrix-skeleton-head-line-core {
  width: 220px;
  height: 20px;
}

.matrix-ext-tab-bar-skeleton {
  display: flex;
  flex-wrap: wrap;
  gap: 8px 32px;
  align-items: center;
  border-bottom: 1px solid #e2e8f0;
  padding-bottom: 12px;
  margin-bottom: 32px;
  pointer-events: none;
}

.matrix-ext-tab-skeleton {
  width: 72px;
  height: 18px;
  border-radius: 6px;
  flex-shrink: 0;
}

.matrix-ext-skeleton-card {
  background: #fff;
  border-radius: 24px;
  padding: 28px;
  border: 1.5px solid #f1f5f9;
  box-shadow: 0 4px 12px rgba(15, 23, 42, 0.02);
  display: flex;
  flex-direction: column;
  gap: 16px;
  min-height: 240px;
}

.matrix-ext-skeleton-head {
  display: flex;
  align-items: center;
  gap: 14px;
}

.matrix-ext-skeleton-icon {
  width: 44px;
  height: 44px;
  border-radius: 50%;
  flex-shrink: 0;
}

.matrix-ext-skeleton-title {
  flex: 1;
  height: 17px;
  border-radius: 6px;
  min-width: 0;
}

.matrix-ext-skeleton-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.matrix-ext-skeleton-tags span {
  width: 56px;
  height: 18px;
  border-radius: 6px;
  background: linear-gradient(90deg, #f1f5f9 25%, #e2e8f0 50%, #f1f5f9 75%);
  background-size: 200% 100%;
  animation: outputPanelLoading 1.8s infinite linear;
}

.matrix-ext-skeleton-desc {
  width: 100%;
  height: 40px;
  border-radius: 6px;
}

/* 操盘大屏内嵌到主区域（图1 样式） */
.matrix-inline-wrap {
  width: 100%;
  max-width: 100%;
  flex: 1;
  min-height: 0;
  min-width: 0;
  /* 顶部留白：避免首屏卡片 hover translateY 被本容器 overflow-y 裁切 */
  padding: 0px 24px 10px;
  box-sizing: border-box;
  background: #f8f9fb;
  display: flex;
  flex-direction: column;
  overflow-x: hidden;
  overflow-y: auto;
  animation: matrixPageFadeIn 0.45s cubic-bezier(0.16, 1, 0.3, 1);
  /* 默认隐藏滚动条，仍可滚轮/触控滚动 */
  scrollbar-width: none;
  -ms-overflow-style: none;
}

.matrix-inline-wrap::-webkit-scrollbar {
  display: none;
  width: 0;
  height: 0;
}

@media (max-width: 768px) {
  .matrix-inline-wrap {
    padding: 16px 16px 10px;
  }
}

.matrix-section-bento {
  margin-bottom: 12px;
  flex-shrink: 0;
  animation: matrixSectionFadeIn 0.5s cubic-bezier(0.16, 1, 0.3, 1) both;
}

.matrix-section-head-bento {
  display: flex;
  align-items: center;
  justify-content: space-between;
  /* margin-bottom: 24px; */
  padding: 0 4px;
}

.matrix-section-head-core-ref {
  justify-content: flex-start;
  gap: 12px;
  margin-bottom: 14px;
}

.matrix-section-pill-orange {
  width: 10px;
  height: 24px;
  border-radius: 999px;
  background: #f97316;
  flex-shrink: 0;
}

.matrix-section-title-core-ref {
  margin: 0;
  font-size: 36px;
  font-weight: 900;
  font-style: italic;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: #f97316;
}

.matrix-section-head-left {
  display: flex;
  align-items: center;
  gap: 10px;
}

.matrix-section-icon-box {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 32px;
  height: 32px;
  border-radius: 10px;
  background: linear-gradient(135deg, #f97316, #fb7185);
  flex-shrink: 0;
  box-shadow: 0 4px 14px rgba(249, 115, 22, 0.28);
}
.matrix-section-icon-inner {
  color: #fff;
}

.matrix-section-title-bento {
  font-size: 22px;
  font-weight: 900;
  letter-spacing: -0.02em;
  text-transform: none;
  margin: 0;
  background: linear-gradient(135deg, #f97316, #fb7185);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}

.matrix-section-badge {
  font-size: 9px;
  font-weight: 900;
  color: #94a3b8;
  text-transform: uppercase;
  letter-spacing: 0.15em;
}

/* 核心工作流：严格一排 5 列，窄屏横向滚动 */
.matrix-workflow-grid-bento-scroll {
  width: 100%;
  min-width: 0;
  overflow-x: auto;
  overflow-y: visible;
  /* overflow-x:auto 时多数浏览器会把 overflow-y 当作 auto，需预留上移空间 */
  padding-top: 12px;
  /* padding-bottom: 14px; */
  margin: 0 -2px;
  -webkit-overflow-scrolling: touch;
}

.matrix-workflow-grid-bento-scroll::-webkit-scrollbar {
  height: 5px;
}

.matrix-workflow-grid-bento-scroll::-webkit-scrollbar-thumb {
  background: #e2e8f0;
  border-radius: 999px;
}

.matrix-workflow-grid-bento {
  display: grid;
  grid-template-columns: repeat(5, minmax(132px, 1fr));
  gap: 20px;
  width: 100%;
  max-width: 100%;
  /* min-width: min(100%, 720px); */
  box-sizing: border-box;
}

.matrix-workflow-bento-card {
  background: #fff;
  border-radius: 24px;
  padding: 28px;
  border: 1.5px solid #f1f5f9;
  display: flex;
  flex-direction: column;
  gap: 0;
  transition:
    transform 0.4s cubic-bezier(0.16, 1, 0.3, 1),
    box-shadow 0.4s cubic-bezier(0.16, 1, 0.3, 1),
    border-color 0.35s ease;
  cursor: pointer;
  position: relative;
  overflow: hidden;
  box-shadow: 0 4px 20px rgba(15, 23, 42, 0.03);
  /* 入场只动 opacity，避免 fill-mode 锁死 transform 导致 hover 无法 translateY */
  animation: matrixCardFadeIn 0.5s cubic-bezier(0.16, 1, 0.3, 1) forwards;
  min-width: 0;
  max-width: 100%;
  box-sizing: border-box;
  /* min-height: 260px; */
}

.matrix-workflow-bento-num {
  position: absolute;
  right: -10px;
  top: -10px;
  font-size: 100px;
  font-weight: 950;
  color: #f1f5f9;
  line-height: 1;
  z-index: 1;
  transition: color 0.5s ease, opacity 0.5s ease;
  user-select: none;
  opacity: 0.7;
  pointer-events: none;
}

.matrix-workflow-bento-card:hover,
.matrix-workflow-bento-card.is-active:hover {
  transform: translateY(-8px);
  border-color: #f97316;
  box-shadow: 0 25px 50px -12px rgba(249, 115, 22, 0.15);
  z-index: 4;
}

.matrix-workflow-bento-card:hover .matrix-workflow-bento-num {
  color: rgba(249, 115, 22, 0.05);
  opacity: 1;
}

.matrix-workflow-bento-card.is-active {
  border-width: 3px;
  border-color: #f97316;
  box-shadow:
    0 6px 16px -4px rgba(15, 23, 42, 0.1),
    0 0 0 2px rgba(249, 115, 22, 0.14);
}

.matrix-workflow-bento-stack {
  position: relative;
  z-index: 10;
  flex: 1;
  display: flex;
  flex-direction: column;
  min-height: 0;
}

.matrix-workflow-bento-header-row {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 24px;
  position: relative;
  z-index: 2;
}

.matrix-workflow-bento-icon {
  width: 50px;
  height: 50px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  border: 1px solid rgba(0, 0, 0, 0.03);
  box-sizing: border-box;
}

.matrix-lucide-icon {
  display: block;
  flex-shrink: 0;
  color: inherit;
}

.matrix-lucide-icon--greeting {
  margin: 0 auto;
}

.matrix-workflow-category-name {
  font-size: 13px;
  font-weight: 800;
  letter-spacing: 0.5px;
  opacity: 0.8;
  line-height: 1.2;
  min-width: 0;
}

.matrix-workflow-bento-body {
  min-width: 0;
  position: relative;
  z-index: 2;
}

.matrix-workflow-bento-title {
  font-size: 20px;
  font-weight: 950;
  color: #0f172a;
  letter-spacing: -0.02em;
  margin-bottom: 12px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.matrix-workflow-bento-desc {
  font-size: 14px;
  color: #64748b;
  line-height: 1.7;
  margin-top: 0;
  display: -webkit-box;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 3;
  line-clamp: 3;
  overflow: hidden;
  word-break: break-word;
  overflow-wrap: anywhere;
}

.matrix-section-others-bento {
  flex: 0 1 auto;
  min-height: 0;
  min-width: 0;
  display: flex;
  flex-direction: column;
  overflow: visible;
  animation: matrixSectionFadeIn 0.5s cubic-bezier(0.16, 1, 0.3, 1) 0.08s both;
}

.matrix-section-top-divider {
  width: 100%;
  height: 1px;
  background: #e2e8f0;
  margin-bottom: 16px;
  flex-shrink: 0;
}

.matrix-ext-tab-bar {
  display: flex;
  flex-wrap: wrap;
  gap: 8px 32px;
  border-bottom: 1px solid #e2e8f0;
  /* margin-bottom: 32px; */
  padding: 0 4px;
  flex-shrink: 0;
}

.matrix-ext-tab {
  padding: 16px 4px;
  margin: 0;
  font-size: 15px;
  font-weight: 900;
  color: #94a3b8;
  cursor: pointer;
  position: relative;
  transition: color 0.3s ease;
  background: none;
  border: none;
  font-family: inherit;
  letter-spacing: 0.06em;
  text-transform: uppercase;
}

.matrix-ext-tab:hover {
  color: #64748b;
}

.matrix-ext-tab.active {
  color: #f97316;
}

.matrix-ext-tab.active::after {
  content: "";
  position: absolute;
  bottom: -1px;
  left: 0;
  width: 100%;
  height: 3px;
  background: #f97316;
  border-radius: 10px;
}

.matrix-ext-empty {
  text-align: center;
  padding: 32px 16px;
  font-size: 14px;
  font-weight: 600;
  color: #94a3b8;
}

.matrix-others-scroll-wrap {
  flex: 0 1 auto;
  min-width: 0;
  overflow-x: hidden;
  overflow-y: visible;
  padding-right: 4px;
  /* 首行卡片 hover 上移，避免与 Tab 区域交界处被裁切 */
  padding-top: 12px;
  scrollbar-width: none;
  -ms-overflow-style: none;
}

.matrix-others-scroll-wrap::-webkit-scrollbar {
  display: none;
  width: 0;
  height: 0;
}

.matrix-others-grid-bento {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 20px;
  padding-bottom: 16px;
  min-height: min-content;
  width: 100%;
  max-width: 100%;
  min-width: min(100%, 520px);
  box-sizing: border-box;
}

@media (max-width: 900px) {
  .matrix-others-grid-bento {
    grid-template-columns: repeat(2, minmax(0, 1fr));
    min-width: 0;
  }
}

@media (max-width: 520px) {
  .matrix-others-grid-bento {
    grid-template-columns: minmax(0, 1fr);
  }
}

/* 卡片错峰入场，避免页面切换时“硬切” */
.matrix-workflow-grid-bento .matrix-workflow-bento-card:nth-child(1),
.matrix-others-grid-bento .matrix-ext-card:nth-child(1) { animation-delay: 0.04s; }
.matrix-workflow-grid-bento .matrix-workflow-bento-card:nth-child(2),
.matrix-others-grid-bento .matrix-ext-card:nth-child(2) { animation-delay: 0.08s; }
.matrix-workflow-grid-bento .matrix-workflow-bento-card:nth-child(3),
.matrix-others-grid-bento .matrix-ext-card:nth-child(3) { animation-delay: 0.12s; }
.matrix-workflow-grid-bento .matrix-workflow-bento-card:nth-child(4),
.matrix-others-grid-bento .matrix-ext-card:nth-child(4) { animation-delay: 0.16s; }
.matrix-workflow-grid-bento .matrix-workflow-bento-card:nth-child(5),
.matrix-others-grid-bento .matrix-ext-card:nth-child(5) { animation-delay: 0.2s; }
.matrix-workflow-grid-bento .matrix-workflow-bento-card:nth-child(n + 6),
.matrix-others-grid-bento .matrix-ext-card:nth-child(n + 6) { animation-delay: 0.24s; }

@keyframes matrixPageFadeIn {
  from {
    opacity: 0;
    transform: translateY(10px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

@keyframes matrixSectionFadeIn {
  from {
    opacity: 0;
    transform: translateY(8px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

@keyframes matrixCardFadeIn {
  from {
    opacity: 0;
  }
  to {
    opacity: 1;
  }
}

@media (prefers-reduced-motion: reduce) {
  .matrix-inline-wrap,
  .matrix-section-bento,
  .matrix-section-others-bento,
  .matrix-workflow-bento-card,
  .matrix-ext-card {
    animation: none !important;
  }

  .matrix-workflow-bento-card:hover,
  .matrix-ext-card:hover {
    transform: none !important;
  }

  .matrix-workflow-bento-card:hover .matrix-workflow-bento-num {
    transform: none !important;
  }
}

.matrix-ext-card {
  position: relative;
  background: #fff;
  border-radius: 24px;
  padding: 14px 28px;
  border: 1.5px solid #f1f5f9;
  display: flex;
  flex-direction: column;
  gap: 16px;
  /* min-height: 240px; */
  box-shadow: 0 4px 12px rgba(15, 23, 42, 0.02);
  transition: transform 0.3s ease, border-color 0.3s ease, box-shadow 0.3s ease;
  cursor: pointer;
  animation: matrixCardFadeIn 0.45s cubic-bezier(0.16, 1, 0.3, 1) forwards;
  min-width: 0;
  max-width: 100%;
  box-sizing: border-box;
}

.matrix-ext-card:hover,
.matrix-ext-card.is-active:hover {
  transform: translateY(-4px);
  border-color: #f97316;
  box-shadow: 0 15px 35px rgba(249, 115, 22, 0.1);
  z-index: 4;
}

.matrix-ext-card.is-active {
  border-width: 2px;
  border-color: #f97316;
  background: #fffdfb;
  box-shadow:
    0 4px 12px -4px rgba(15, 23, 42, 0.08),
    0 0 0 2px rgba(249, 115, 22, 0.1);
}

.matrix-ext-tool-header {
  display: flex;
  align-items: center;
  gap: 14px;
  min-width: 0;
}

.matrix-ext-icon-circle {
  width: 50px;
  height: 50px;
  border-radius: 30%;
  background: #f8fafc;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  border: 1px solid #f1f5f9;
  box-sizing: border-box;
}

.matrix-ext-tool-title {
  margin: 0;
  font-size: 17px;
  font-weight: 950;
  color: #0f172a;
  line-height: 1.3;
  min-width: 0;
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  line-clamp: 2;
  -webkit-box-orient: vertical;
}

.matrix-ext-tag-stack {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.matrix-ext-tag {
  font-size: 12px;
  font-weight: 900;
  padding: 4px 10px;
  border-radius: 6px;
  border: 1px solid transparent;
  line-height: 1.2;
}

.matrix-ext-desc {
  margin: 0;
  font-size: 14px;
  color: #64748b;
  line-height: 1.6;
  display: -webkit-box;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 3;
  line-clamp: 3;
  overflow: hidden;
  text-overflow: ellipsis;
  flex: 1;
  min-height: 4.8em;
  word-break: break-word;
  overflow-wrap: anywhere;
}

.scale-enter-active,
.scale-leave-active {
  transition: all 0.5s cubic-bezier(0.16, 1, 0.3, 1);
}

.scale-enter-from,
.scale-leave-to {
  opacity: 0;
  transform: scale(0.97) translateY(20px);
}

.main-chat-greeting {
  font-size: 18px;
  font-weight: 800;
  color: #0f172a;
  letter-spacing: -0.02em;
  margin: 0;
}

.main-chat-name {
  font-weight: 800;
  color: #0f172a;
}

.panel-main-new .main-scroll {
  flex: 1;
  min-height: 0;
  min-width: 0;
  width: 100%;
  overflow-x: hidden;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
}

.panel-main-new .main-scroll.main-scroll-matrix {
  overflow-x: hidden;
  overflow-y: hidden;
  background: #f8f9fb;
}

.panel-main-new .main-inner {
  width: 100%;
  max-width: 768px;
  min-width: 0;
  margin: 0 auto;
  padding: 40px 40px 24px;
  flex: 1;
  display: flex;
  flex-direction: column;
  box-sizing: border-box;
}

.panel-main-new .main-inner.main-inner-matrix {
  max-width: 1400px;
  padding: 24px;
  flex: 1;
  min-height: 0;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  background: #f8f9fb;
}

.insight-card {
  background: #F0F4F9;
  border-radius: 24px;
  padding: 24px;
  margin-bottom: 40px;
  border: 1px solid #eff6ff;
}

.insight-header {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 12px;
}

.insight-icon-wrap {
  width: 32px;
  height: 32px;
  padding: 8px;
  background: #fff;
  border-radius: 12px;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.05);
  display: flex;
  align-items: center;
  justify-content: center;
}

.insight-icon-wrap .el-icon {
  color: #f59e0b;
}

.insight-label {
  font-size: 12px;
  font-weight: 700;
  color: #64748b;
  letter-spacing: 0.05em;
  text-transform: uppercase;
}

.insight-text {
  font-size: 14px;
  line-height: 1.625;
  color: #475569;
  margin: 0;
}

.chat-message {
  width: 100%;
  margin-bottom: 24px;
  display: flex;
  flex-direction: column;
  gap: 8px;
  box-sizing: border-box;
}

.chat-message-user {
  align-items: flex-end;
}

.chat-message-assistant {
  align-items: flex-start;
  /* flex 子项默认 min-width:auto，长 Markdown 行会把气泡撑出视口 */
  min-width: 0;
}

.chat-message-header {
  display: flex;
  align-items: center;
  gap: 8px;
}

.chat-message-user .chat-message-header {
  flex-direction: row-reverse;
}

.chat-message-label {
  font-size: 14px;
  font-weight: 700;
  color: #94a3b8;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

.chat-message-label-ai {
  color: #1e293b;
  text-transform: none;
  letter-spacing: 0.02em;
}

.chat-message-avatar {
  flex-shrink: 0;
  width: 24px;
  height: 24px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 10px;
}

.chat-avatar-ip {
  background: #fbbf24;
  color: #1e293b;
  font-size: 12px;
  font-weight: 700;
}

.chat-avatar-ai {
  background: #e2e8f0;
  color: #64748b;
}

/* 与侧栏 IP 头像同色时：助手行显示同一字与底色 */
.chat-avatar-ai-tint {
  font-size: 12px;
  font-weight: 700;
}

/* 对话框气泡：根据内容自适应宽度，字少则窄、字多则撑满 */
.chat-message-bubble {
  width: fit-content;
  max-width: 100%;
  min-width: min(120px, 100%);
  padding: 14px 20px;
  border-radius: 20px;
  font-size: 14px;
  line-height: 1.65;
  white-space: normal;
  word-break: break-word;
  overflow-wrap: break-word;
  box-sizing: border-box;
}

.chat-message-user .chat-message-bubble {
  background: linear-gradient(135deg, #FF6B35 0%, #F06B30 100%);
  color: #fff;
  border-radius: 20px;
  border-top-right-radius: 4px;
  box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.1), 0 4px 6px -2px rgba(249, 115, 22, 0.2);
  font-weight: 500;
  /* 用户原样换行保留；助手 Markdown 不用 pre-wrap，否则易与列表/长句叠加出横向撑开 */
  white-space: pre-wrap;
}

.chat-message-assistant .chat-message-bubble {
  background: #f8fafc;
  color: #334155;
  border: 1px solid rgba(226, 232, 240, 0.6);
  border-radius: 24px;
  border-top-left-radius: 4px;
  padding: 20px 24px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
  overflow-x: hidden;
  white-space: normal;
}

/*
 * 天蓝色精准版：正文 strong 仅变色；卡片内 strong 为天蓝徽章；变量可由头像 avatarColor 覆盖。
 */
.ai-content-rich {
  --brand-color: #0ea5e9;
  --brand-bg: color-mix(in srgb, var(--brand-color) 14%, white);
  --text-main: #1e293b;
  --text-muted: #64748b;
  padding: 16px 0;
  font-size: 16px;
  line-height: 1.6;
  overflow-wrap: anywhere;
  word-break: break-word;
  min-width: 0;
  max-width: 100%;
  overflow-x: hidden;
}

.ai-content-rich .ai-markdown-body {
  min-width: 0;
  overflow-x: hidden;
}

/* 首块不叠加上边距（v-html 内节点须 :deep，否则 scoped 不生效） */
.ai-content-rich :deep(.ai-markdown-body > :first-child) {
  margin-top: 0 !important;
}

/* isLiveStreamingAssistant：打字机光标 */
.ai-content-rich .stream-typewriter-cursor {
  display: inline-block;
  width: 2px;
  height: 1.1em;
  margin-left: 4px;
  vertical-align: middle;
  background: var(--brand-color);
  border-radius: 1px;
  animation: ai-md-precision-blink 1s infinite;
}

@keyframes ai-md-precision-blink {
  50% {
    opacity: 0;
  }
}

.ai-content-rich :deep(.ai-markdown-body h2) {
  font-size: 20px;
  font-weight: 700;
  color: var(--brand-color);
  margin: 24px 0 12px 0;
  display: flex;
  align-items: center;
}

.ai-content-rich :deep(.ai-markdown-body h2::before) {
  content: '';
  width: 4px;
  height: 18px;
  background: var(--brand-color);
  margin-right: 10px;
  border-radius: 2px;
  flex-shrink: 0;
}

.ai-content-rich :deep(h3) {
  font-size: 17px;
  font-weight: 700;
  color: var(--brand-color);
  margin: 14px 0 8px;
  line-height: 1.45;
  padding-left: 10px;
  border-left: 3px solid color-mix(in srgb, var(--brand-color) 38%, transparent);
}
.ai-content-rich :deep(h4) {
  font-size: 16px;
  font-weight: 700;
  color: var(--text-main);
  margin: 12px 0 6px;
  line-height: 1.45;
}
.ai-content-rich :deep(.ai-markdown-body p) {
  margin-bottom: 0.8em;
  line-height: 1.7;
  color: #334155;
  overflow-wrap: break-word;
  word-break: break-word;
  max-width: 100%;
}
.ai-content-rich :deep(.ai-markdown-body p:last-child) {
  margin-bottom: 0;
}

/* 普通加粗：仅主色字、无徽章（段落/列表/表格等）；卡片内由 blockquote strong 覆盖 */
.ai-content-rich :deep(.ai-markdown-body strong) {
  color: var(--brand-color);
  background: none !important;
  border: none !important;
  padding: 0 !important;
  display: inline;
  font-weight: 700;
  font-size: inherit;
  border-radius: 0;
  margin-right: 0;
  vertical-align: baseline;
}

/* 仅选题卡片内为天蓝标签徽章 */
.ai-content-rich :deep(.ai-markdown-body blockquote strong) {
  display: inline-block !important;
  color: var(--brand-color) !important;
  background: var(--brand-bg) !important;
  padding: 1px 8px !important;
  border-radius: 4px !important;
  font-size: 13px !important;
  font-weight: 700 !important;
  margin-right: 6px !important;
  border: 1px solid color-mix(in srgb, var(--brand-color) 10%, transparent) !important;
  vertical-align: middle !important;
}
.ai-content-rich :deep(code) {
  background: rgba(0, 0, 0, 0.05);
  padding: 2px 6px;
  border-radius: 4px;
  font-size: 0.9em;
}
.ai-content-rich :deep(.ai-markdown-body pre) {
  background: #ffffff !important;
  border: 1px solid color-mix(in srgb, var(--brand-color) 26%, white) !important;
  border-radius: 12px !important;
  padding: 16px 20px !important;
  margin: 0 0 24px 0 !important;
  box-shadow: 0 4px 15px color-mix(in srgb, var(--brand-color) 14%, transparent) !important;
  white-space: pre-wrap !important;
  font-family: inherit !important;
  overflow-x: hidden;
  word-break: break-word;
  overflow-wrap: anywhere;
  max-width: 100%;
}
.ai-content-rich :deep(pre code) {
  background: none;
  padding: 0;
  white-space: pre-wrap;
  word-break: break-word;
  overflow-wrap: anywhere;
}
.ai-content-rich :deep(.ai-markdown-body ul) {
  padding-left: 0 !important;
  margin: 8px 0 !important;
  list-style: none !important;
  min-width: 0;
  max-width: 100%;
  box-sizing: border-box;
}
.ai-content-rich :deep(.ai-markdown-body ol) {
  margin: 8px 0;
  padding-left: 24px;
  min-width: 0;
  max-width: 100%;
  box-sizing: border-box;
}
.ai-content-rich :deep(.ai-markdown-body ul li) {
  position: relative;
  padding-left: 18px;
  margin-bottom: 8px;
  font-size: 14px;
  line-height: 1.65;
  color: var(--text-main);
  list-style: none;
  overflow-wrap: anywhere;
  word-break: break-word;
}
.ai-content-rich :deep(.ai-markdown-body ul li::before) {
  content: '•';
  position: absolute;
  left: 0;
  color: var(--brand-color);
  font-weight: 700;
}
.ai-content-rich :deep(.ai-markdown-body ol li) {
  margin-bottom: 6px;
  line-height: 1.68;
  color: var(--text-main);
  overflow-wrap: anywhere;
  word-break: break-word;
  min-width: 0;
  max-width: 100%;
}

.ai-content-rich :deep(h1),
.ai-content-rich :deep(h2),
.ai-content-rich :deep(h3),
.ai-content-rich :deep(h4) {
  overflow-wrap: break-word;
  word-break: break-word;
  max-width: 100%;
}
.ai-content-rich :deep(table) {
  width: 100%;
  table-layout: fixed;
  border-collapse: collapse;
  margin: 12px 0;
}
.ai-content-rich :deep(th),
.ai-content-rich :deep(td) {
  border: 1px solid #e2e8f0;
  padding: 8px 12px;
  text-align: left;
  word-break: break-word;
  font-size: 16px;
}
.ai-content-rich :deep(th) {
  background: #f8fafc;
  font-weight: 600;
}
/* 核心选题卡片：> 引用块，无左侧竖线 */
.ai-content-rich :deep(.ai-markdown-body blockquote) {
  background: #ffffff !important;
  border: 1px solid color-mix(in srgb, var(--brand-color) 22%, white) !important;
  border-left: none !important;
  border-radius: 12px !important;
  padding: 16px 20px !important;
  margin: 16px 0 24px 0 !important;
  box-shadow: 0 4px 15px color-mix(in srgb, var(--brand-color) 11%, transparent) !important;
  font-style: normal !important;
  font-size: 16px !important;
  color: #334155 !important;
  line-height: 1.65;
  text-align: left !important;
  overflow-wrap: anywhere;
  word-break: break-word;
  max-width: 100%;
  box-sizing: border-box;
}

.ai-content-rich :deep(.ai-markdown-body blockquote p) {
  text-align: left !important;
}

/* 仅含 hr 的「空壳」引用块不展示（与 stripBlockquoteHrOnly 双保险） */
.ai-content-rich :deep(.ai-markdown-body blockquote:has(> hr:only-child)) {
  display: none !important;
}

/* 卡片内 --- 分割线 */
.ai-content-rich :deep(.ai-markdown-body blockquote hr) {
  border: 0 !important;
  border-top: 1px dashed #e2e8f0 !important;
  margin: 16px 0 !important;
  display: block !important;
  height: auto !important;
}

/* 仅「全文」顶级 hr 后的引导语居中；勿用 blockquote 内 hr + p，否则会误伤卡片内段落 */
.ai-content-rich :deep(.ai-markdown-body > hr + p) {
  text-align: center;
  font-size: 14px;
  color: #94a3b8;
  background: #f8fafc;
  padding: 10px;
  border-radius: 30px;
  margin-top: 20px;
}

.ai-content-rich :deep(.ai-markdown-body hr) {
  border: 0 !important;
  border-top: 1px dashed #e2e8f0 !important;
  margin: 12px 0 !important;
}
.ai-content-rich :deep(a) {
  color: var(--brand-color);
  text-decoration: none;
}
.ai-content-rich :deep(a:hover) {
  text-decoration: underline;
}

.chat-message-bubble-wrap {
  position: relative;
  display: flex;
  flex-direction: column;
  align-items: stretch;
  align-self: flex-start;
  width: fit-content;
  max-width: 100%;
  min-width: 0;
}

.chat-message-bubble-wrap .chat-message-bubble {
  width: fit-content;
  max-width: 100%;
}

/* 助手长文：占满中间栏宽度，避免 fit-content 按「一行不换行的最大宽度」溢出 */
.chat-message-assistant .chat-message-bubble-wrap {
  width: 100%;
  max-width: 100%;
  overflow-x: hidden;
}

.chat-message-assistant .chat-message-bubble-wrap .chat-message-bubble {
  width: 100%;
  max-width: 100%;
  min-width: 0;
}

.chat-message-edit-btn {
  position: absolute;
  bottom: 12px;
  right: 12px;
  z-index: 10;
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 8px 16px;
  font-size: 13px;
  font-weight: 700;
  color: #475569;
  background: #fff;
  border: 1px solid #e2e8f0;
  border-radius: 9999px;
  cursor: pointer;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08);
  opacity: 0;
  transform: translateY(6px);
  pointer-events: none;
  transition: opacity 0.22s ease, transform 0.22s ease, box-shadow 0.2s ease, color 0.2s, border-color 0.2s, background 0.2s;
}

/* 鼠标在该条消息区域、或已引用到右侧精炼区时显示 */
.chat-message-bubble-wrap:hover .chat-message-edit-btn,
.chat-message-edit-btn.is-referenced {
  opacity: 1;
  transform: translateY(0);
  pointer-events: auto;
}

.chat-message-bubble-wrap:hover .chat-message-edit-btn {
  box-shadow: 0 6px 16px rgba(0, 0, 0, 0.12);
}

.chat-message-edit-btn:hover {
  color: #ff6b35;
  border-color: rgba(255, 107, 53, 0.4);
  background: #fff7ed;
}

.chat-message-edit-btn.is-referenced {
  color: #ff6b35;
  border-color: rgba(255, 107, 53, 0.5);
  background: #fff7ed;
}

.chat-message-edit-btn.is-referenced:hover {
  color: #e85d2a;
  border-color: rgba(255, 107, 53, 0.6);
  background: #ffedd5;
}

.chat-message-bubble-wrap:hover .chat-message-edit-btn:active {
  transform: translateY(0) scale(0.95);
}

.chat-switch-pane {
  animation: chatPaneSoftEnter 0.24s cubic-bezier(0.16, 1, 0.3, 1);
  will-change: opacity, transform;
  flex: 1;
  min-height: 0;
  min-width: 0;
  display: flex;
  flex-direction: column;
  transition: opacity 0.18s ease, transform 0.18s ease;
}

.chat-switch-pane.is-switching {
  opacity: 0.82;
  transform: translateY(4px);
}

@keyframes chatPaneSoftEnter {
  from {
    opacity: 0;
    transform: translateY(10px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.greeting-section {
  text-align: center;
  margin-bottom: 40px;
}

.greeting-section.greeting-section-new {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  flex: 1;
  padding: 0 32px 120px;
  animation: greetingFadeInUp 0.6s ease-out forwards;
}

.greeting-section.greeting-section-brand {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  flex: 1;
  padding: 0 32px 120px;
}

.greeting-launchpad-centered {
  width: 100%;
  flex: 1;
  margin-bottom: 0;
  padding: 0 24px;
}
.greeting-brand-icon {
  width: 120px;
  height: 120px;
  filter: drop-shadow(0 4px 6px rgba(255, 107, 53, 0.08));
  margin-right: 0;
  border-radius: 32px;
  display: flex;
  align-items: center;
  justify-content: center;
}
.greeting-brand-img {
  width: 150px;
  height: 150px;
  object-fit: contain;
}

.greeting-brand-icon-launchpad {
  width: 112px;
  height: 112px;
  border-radius: 34px;
  background: linear-gradient(135deg, #4f8df2 0%, #3b82f6 100%);
  box-shadow: 0 18px 36px -20px rgba(59, 130, 246, 0.65);
  filter: none;
  margin-bottom: 28px;
}

.greeting-launchpad-icon-inner {
  color: #fff;
  filter: drop-shadow(0 2px 4px rgba(0, 0, 0, 0.12));
}

.greeting-brand-title {
  font-size: 48px;
  font-weight: 900;
  color: #94a3b8;
  font-style: italic;
  margin: 0 0 12px 0;
}
.greeting-brand-subtitle {
  font-size: 14px;
  font-weight: 900;
  text-transform: uppercase;
  letter-spacing: 0.5em;
  color: rgba(31, 59, 98);
  margin: 0;
}

.greeting-empty-slogan {
  font-size: 14px;
  font-weight: 500;
  color: #64748b;
  margin: 4px 0 0;
  letter-spacing: 0.6em;
}

.greeting-empty-chat {
  animation: greetingFadeInUp 0.5s ease-out forwards;
}

/* 图2：已连接状态区 */
.greeting-connected-block {
  margin-top: 8px;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
}

.greeting-connected-title {
  font-size: 32px;
  font-weight: 900;
  color: #0f172a;
  letter-spacing: -0.03em;
  margin: 0;
}

.greeting-connected-agent-name {
  color: #2563eb;
}

.greeting-connected-subtitle-wrap {
  width: 100%;
  max-width: 520px;
  margin-top: 4px;
  min-height: 2.8em;
  display: flex;
  align-items: center;
  justify-content: center;
  text-align: center;
}

.greeting-connected-subtitle-text {
  margin: 0;
  font-size: 14px;
  font-weight: 500;
  line-height: 1.6;
  color: #64748b;
  white-space: pre-wrap;
  word-break: break-word;
}

.greeting-connected-status {
  font-size: 11px;
  font-weight: 700;
  color: #94a3b8;
  letter-spacing: 0.15em;
  text-transform: uppercase;
  margin: 0;
}

@keyframes greetingFadeInUp {
  from {
    opacity: 0;
    transform: translateY(20px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.greeting-engine-badge {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 6px 14px;
  background: #ecfdf5;
  border: 1px solid rgba(16, 185, 129, 0.2);
  border-radius: 9999px;
  margin-bottom: 32px;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.05);
}

.greeting-engine-dot {
  position: relative;
  display: flex;
  height: 8px;
  width: 8px;
}

.greeting-engine-dot-ping {
  position: absolute;
  inset: 0;
  border-radius: 50%;
  background: #34d399;
  opacity: 0.75;
  animation: greetingPing 1.5s cubic-bezier(0, 0, 0.2, 1) infinite;
}

.greeting-engine-dot-core {
  position: relative;
  border-radius: 50%;
  height: 8px;
  width: 8px;
  background: #10b981;
}

@keyframes greetingPing {
  75%, 100% {
    transform: scale(2);
    opacity: 0;
  }
}

.greeting-engine-text {
  font-size: 11px;
  font-weight: 800;
  color: #059669;
  letter-spacing: 0.1em;
  text-transform: uppercase;
}

.greeting-title-new {
  font-size: 40px;
  font-weight: 800;
  color: #0f172a;
  letter-spacing: -0.025em;
  line-height: 1.2;
  margin: 0;
}

.greeting-username {
  background: linear-gradient(to right, #ff6b35, #ffa07a);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}

.greeting-subtitle {
  font-size: 18px;
  color: #64748b;
  font-weight: 500;
  letter-spacing: 0.02em;
  margin: 16px 0 0;
}

.greeting-suggestions {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
  margin-top: 56px;
  max-width: 760px;
  width: 100%;
}

@media (max-width: 640px) {
  .greeting-suggestions {
    grid-template-columns: 1fr;
  }
  .greeting-title-new {
    font-size: 32px;
  }
}

.greeting-suggestion-card {
  display: flex;
  align-items: flex-start;
  gap: 16px;
  padding: 20px;
  background: #fff;
  border: 1px solid rgba(226, 232, 240, 0.8);
  border-radius: 16px;
  text-align: left;
  cursor: pointer;
  transition: all 0.3s;
}

.greeting-suggestion-card:hover {
  background: rgba(248, 250, 252, 0.8);
  border-color: rgba(255, 107, 53, 0.3);
  box-shadow: 0 8px 20px -8px rgba(255, 107, 53, 0.15);
}

.greeting-suggestion-card:hover .greeting-suggestion-icon {
  color: #ff6b35;
  background: #fff7ed;
  border-color: #ffedd5;
}

.greeting-suggestion-icon {
  flex-shrink: 0;
  width: 40px;
  height: 40px;
  border-radius: 12px;
  background: #f8fafc;
  border: 1px solid #f1f5f9;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #64748b;
  transition: all 0.3s;
}

.greeting-suggestion-content {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.greeting-suggestion-title {
  font-size: 15px;
  font-weight: 700;
  color: #1e293b;
  transition: color 0.3s;
}

.greeting-suggestion-card:hover .greeting-suggestion-title {
  color: #ff6b35;
}

.greeting-suggestion-desc {
  font-size: 13px;
  color: #64748b;
  line-height: 1.5;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.greeting-section .greeting-title {
  font-size: 36px;
  font-weight: 500;
  color: #0f172a;
  letter-spacing: -0.025em;
  margin: 0 0 8px 0;
}

.greeting-detail {
  font-size: 15px;
  color: #64748b;
  margin: 0;
  line-height: 1.6;
}

.greeting-detail-1 {
  margin-bottom: 4px;
}

.greeting-detail-2 {
  font-size: 16px;
  color: #475569;
  font-weight: 500;
}

[data-theme='dark'] .greeting-detail {
  color: #94a3b8;
}

[data-theme='dark'] .greeting-detail-2 {
  color: #cbd5e1;
}

.greeting-hint {
  font-size: 14px;
  color: #94a3b8;
  margin: 0;
}

.template-grid-new {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
  margin-bottom: 40px;
}

.template-card-new {
  background: #F8FAFC;
  padding: 24px;
  border-radius: 24px;
  border: 1px solid transparent;
  cursor: pointer;
  transition: all 0.2s;
}

.template-card-new:hover {
  border-color: #e2e8f0;
}

.template-card-icon {
  width: 40px;
  height: 40px;
  background: #fff;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 16px;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.05);
  transition: transform 0.2s;
}

.template-card-new:hover .template-card-icon {
  transform: scale(1.1);
}

.template-card-icon.icon-amber :deep(.el-icon) { color: #f59e0b; }
.template-card-icon.icon-rose :deep(.el-icon) { color: #f43f5e; }

.template-card-title {
  font-size: 16px;
  font-weight: 700;
  color: #0f172a;
  margin: 0 0 4px 0;
}

.template-card-desc {
  font-size: 12px;
  color: #94a3b8;
  line-height: 1.5;
  margin: 0;
}

.input-section {
  padding-top: 16px;
}

.input-section-bottom {
  flex-shrink: 0;
  padding: 12px 40px 16px;
  margin: 0 auto;
  max-width: 768px;
  width: 100%;
  box-sizing: border-box;
}

.input-bar {
  background: rgba(241, 245, 249, 0.6);
  border-radius: 28px;
  padding: 8px 12px 8px 24px;
  border: 1px solid #e2e8f0;
  display: flex;
  align-items: center;
  gap: 8px;
  transition: all 0.2s;
  box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.05);
}

.input-bar:focus-within {
  background: #fff;
  box-shadow: 0 10px 25px -5px rgba(249, 115, 22, 0.1), 0 8px 10px -6px rgba(249, 115, 22, 0.05);
  border-color: rgba(249, 115, 22, 0.4);
}

.input-voice-btn {
  padding: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #94a3b8;
  background: none;
  border: none;
  cursor: pointer;
  border-radius: 8px;
  transition: all 0.2s;
}

.input-voice-btn:hover {
  color: #64748b;
}

.input-field {
  flex: 1;
  border: none;
  outline: none;
  font-size: 14px;
  color: #1e293b;
  background: transparent;
  resize: none;
  min-height: 44px;
  max-height: 120px;
  line-height: 1.5;
  padding: 10px 0;
  font-family: inherit;
}

.input-field::placeholder {
  color: #94a3b8;
}

.input-field:disabled {
  cursor: not-allowed;
  opacity: 0.7;
}

.input-send-btn {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 12px 24px;
  background: #FF6B35;
  color: #fff;
  border: none;
  border-radius: 9999px;
  font-size: 13px;
  font-weight: 800;
  cursor: pointer;
  box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.1), 0 4px 6px -2px rgba(249, 115, 22, 0.3);
  transition: all 0.2s;
}

.input-send-btn:hover:not(:disabled) {
  background: #E85D2A;
}

.input-send-btn:active:not(:disabled) {
  transform: scale(0.95);
}

.input-hint {
  letter-spacing: 0.6em;
  font-size: 10px;
  color: #94a3b8;
  text-align: center;
  margin: 12px 0 0 0;
  text-transform: uppercase;
  font-weight: 500;
}

.workspace-quick-tools-stack {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

/* 生成中：紧凑引擎条，叠在输入框上方（替代对话区内大块「思考」卡片） */
.input-engine-chip {
  width: 100%;
  background: #fff;
  border: 1px solid rgba(249, 115, 22, 0.28);
  border-radius: 999px;
  box-shadow: 0 4px 14px rgba(15, 23, 42, 0.04);
  overflow: hidden;
  box-sizing: border-box;
}

.input-engine-chip__body {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 16px 11px;
  min-width: 0;
}

.input-engine-chip__cpu {
  flex-shrink: 0;
  color: #f97316;
}

.input-engine-chip__main {
  flex: 1 1 0;
  min-width: 0;
  font-size: 12px;
  font-weight: 700;
  color: #64748b;
  letter-spacing: 0.01em;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.input-engine-chip__mini-track {
  display: none;
  flex: 0 0 72px;
  height: 4px;
  border-radius: 999px;
  background: #e2e8f0;
  overflow: hidden;
}

@media (min-width: 520px) {
  .input-engine-chip__mini-track {
    display: block;
  }
}

.input-engine-chip__mini-fill {
  height: 100%;
  border-radius: inherit;
  background: linear-gradient(90deg, #fdba74, #f97316);
}

.input-engine-chip__mini-fill.is-pending {
  width: 40%;
  animation: input-engine-chip-mini-shimmer 1.1s ease-in-out infinite;
}

.input-engine-chip__mini-fill.is-streaming {
  width: 100%;
  transition: width 0.5s ease;
}

@keyframes input-engine-chip-mini-shimmer {
  0%,
  100% {
    transform: translateX(0);
    width: 35%;
  }
  50% {
    transform: translateX(85%);
    width: 45%;
  }
}

.input-engine-chip__caps {
  flex-shrink: 0;
  font-size: 10px;
  font-weight: 800;
  font-style: italic;
  letter-spacing: 0.08em;
  color: #94a3b8;
}

@media (prefers-reduced-motion: reduce) {
  .input-engine-chip__mini-fill.is-pending {
    animation: none;
  }
}

.quick-tool-modal-overlay {
  position: fixed;
  inset: 0;
  z-index: 5000;
  background: rgba(15, 23, 42, 0.45);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px;
  backdrop-filter: blur(8px);
}

.quick-tool-modal-card {
  width: 100%;
  max-width: 480px;
  background: #fff;
  border-radius: 28px;
  padding: 28px 28px 32px;
  border: 1px solid #e5e7eb;
  box-shadow:
    0 4px 6px -1px rgba(15, 23, 42, 0.08),
    0 30px 60px -12px rgba(0, 0, 0, 0.25);
  max-height: min(90vh, 720px);
  overflow-y: auto;
  animation: quickToolModalIn 0.3s cubic-bezier(0.16, 1, 0.3, 1);
}

@keyframes quickToolModalIn {
  from {
    opacity: 0;
    transform: translateY(24px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.quick-tool-modal-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 20px;
}

.quick-tool-header-main {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
}

.quick-tool-modal-title {
  font-weight: 900;
  font-size: 17px;
  color: #0f172a;
  letter-spacing: -0.03em;
}

.quick-tool-status-badge {
  font-size: 10px;
  font-weight: 800;
  color: #10b981;
  background: #f0fdf4;
  padding: 3px 9px;
  border-radius: 6px;
  transition:
    color 0.25s ease,
    background 0.25s ease;
}

.quick-tool-status-badge.is-loading-blink {
  color: #ea580c;
  background: #fff7ed;
  animation: quickToolStatusPulse 1s ease-in-out infinite;
}

@keyframes quickToolStatusPulse {
  0%,
  100% {
    opacity: 1;
  }
  50% {
    opacity: 0.72;
  }
}

.quick-tool-close-btn {
  border: none;
  background: none;
  color: #94a3b8;
  cursor: pointer;
  padding: 4px;
  line-height: 0;
  border-radius: 8px;
  transition: color 0.2s, background 0.2s;
}

.quick-tool-close-btn:hover {
  color: #0f172a;
  background: #f1f5f9;
}

.quick-tool-modal-body {
  font-family: inherit;
}

.quick-tool-url-stack {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.quick-tool-input-relative {
  position: relative;
  width: 100%;
}

.quick-tool-input-relative-clip {
  border-radius: 14px;
  overflow: hidden;
}

.quick-tool-scanner-line {
  position: absolute;
  left: 0;
  width: 100%;
  height: 2px;
  top: 0;
  z-index: 10;
  pointer-events: none;
  background: linear-gradient(to right, transparent, #f97316, transparent);
  box-shadow: 0 0 10px rgba(249, 115, 22, 0.65);
  animation: quickToolScan 1.5s ease-in-out infinite;
}

.quick-tool-scanner-line.quick-tool-scanner-full-h {
  animation: quickToolScanFull 2s ease-in-out infinite;
}

@keyframes quickToolScan {
  0% {
    top: 0;
  }
  50% {
    top: calc(100% - 2px);
  }
  100% {
    top: 0;
  }
}

@keyframes quickToolScanFull {
  0% {
    top: 0;
  }
  50% {
    top: calc(100% - 2px);
  }
  100% {
    top: 0;
  }
}

.quick-tool-url-field {
  width: 100%;
  box-sizing: border-box;
  padding: 13px 14px;
  border-radius: 14px;
  border: 1.5px solid #e5e7eb;
  background: #f8fafc;
  outline: none;
  font-size: 14px;
  color: #1e293b;
  font-weight: 500;
}

.quick-tool-textarea {
  min-height: 132px;
  resize: vertical;
  line-height: 1.6;
}

.quick-tool-url-field:focus {
  border-color: #f97316;
  background: #fff;
}

.quick-tool-url-field:disabled {
  opacity: 0.72;
  cursor: not-allowed;
}

.quick-tool-execute-btn {
  position: relative;
  overflow: hidden;
  padding: 13px 16px;
  background: #f97316;
  color: #fff;
  border: none;
  border-radius: 14px;
  font-weight: 800;
  cursor: pointer;
  font-size: 15px;
  transition: opacity 0.2s, transform 0.15s;
}

.quick-tool-execute-btn:hover:not(:disabled) {
  opacity: 0.95;
}

.quick-tool-execute-btn:disabled {
  opacity: 0.65;
  cursor: not-allowed;
}

.quick-tool-execute-btn.quick-tool-btn-shimmer:disabled {
  opacity: 1;
  cursor: wait;
}

.quick-tool-btn-shimmer::after {
  content: '';
  position: absolute;
  top: 0;
  left: -100%;
  width: 50%;
  height: 100%;
  background: linear-gradient(
    to right,
    transparent,
    rgba(255, 255, 255, 0.32),
    transparent
  );
  transform: skewX(-25deg);
  animation: quickToolShimmer 1.2s ease-in-out infinite;
  pointer-events: none;
}

@keyframes quickToolShimmer {
  100% {
    left: 200%;
  }
}

.quick-tool-btn-loading-inner {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
}

.quick-tool-spin-icon {
  animation: quickToolSpinBtn 0.9s linear infinite;
}

@keyframes quickToolSpinBtn {
  from {
    transform: rotate(0deg);
  }
  to {
    transform: rotate(360deg);
  }
}

.quick-tool-dot-loading span {
  animation: quickToolDotBlink 1.4s infinite both;
}

.quick-tool-dot-loading span:nth-child(2) {
  animation-delay: 0.2s;
}

.quick-tool-dot-loading span:nth-child(3) {
  animation-delay: 0.4s;
}

@keyframes quickToolDotBlink {
  0% {
    opacity: 0;
  }
  35% {
    opacity: 1;
  }
  100% {
    opacity: 0;
  }
}

.quick-tool-processing-feedback {
  margin-top: 4px;
}

.quick-tool-progress-track {
  height: 4px;
  background: #f1f5f9;
  border-radius: 10px;
  overflow: hidden;
  margin-bottom: 8px;
}

.quick-tool-progress-fill {
  width: 42%;
  height: 100%;
  border-radius: 10px;
  background: linear-gradient(90deg, #fb923c, #f97316);
  animation: quickToolProgressIndeterminate 2s ease-in-out infinite;
}

@keyframes quickToolProgressIndeterminate {
  0% {
    transform: translateX(-120%);
  }
  100% {
    transform: translateX(320%);
  }
}

.quick-tool-status-hint {
  margin: 0;
  font-size: 11px;
  color: #94a3b8;
  font-weight: 600;
  text-align: center;
  line-height: 1.45;
}

.quick-tool-execute-dark {
  background: #0f172a;
}

.quick-tool-execute-purple {
  background: #7c3aed;
}

.quick-tool-result {
  margin-top: 18px;
  padding: 18px;
  border-radius: 20px;
}

.quick-tool-result-success {
  background: #f0fdf4;
  border: 1px solid #dcfce7;
}

.quick-tool-result-warning {
  background: #fff7ed;
  border: 1px solid #ffedd5;
}

.quick-tool-result-bgm {
  background: #f5f3ff;
  border: 1px solid #ede9fe;
}

.quick-tool-preview-header {
  font-size: 11px;
  font-weight: 900;
  color: #94a3b8;
  text-transform: uppercase;
  margin-bottom: 10px;
  letter-spacing: 0.06em;
}

.quick-tool-preview-text {
  font-size: 13px;
  line-height: 1.7;
  color: #334155;
  margin-bottom: 14px;
  max-height: 180px;
  overflow-y: auto;
  white-space: pre-wrap;
  word-break: break-word;
}

.quick-tool-use-btn {
  width: 100%;
  padding: 12px;
  background: #0f172a;
  color: #fff;
  border: none;
  border-radius: 12px;
  font-weight: 800;
  cursor: pointer;
  font-size: 13px;
  transition: background 0.2s;
}

.quick-tool-use-btn:hover {
  background: #1e293b;
}

.quick-tool-modal-hint {
  font-size: 12px;
  color: #94a3b8;
  margin-bottom: 12px;
  font-weight: 500;
}

.quick-tool-violation-html {
  font-size: 14px;
  line-height: 1.8;
  color: #4b5563;
  margin-bottom: 14px;
  font-weight: 500;
}

.quick-tool-diag-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.quick-tool-d-tag {
  font-size: 10px;
  font-weight: 800;
  padding: 4px 10px;
  border-radius: 6px;
  background: #fff;
  color: #ea580c;
  border: 1px solid #ffedd5;
}

.quick-tool-bgm-info {
  display: flex;
  align-items: center;
  gap: 18px;
  margin-bottom: 16px;
}

.quick-tool-bgm-disk-wrap {
  flex-shrink: 0;
}

.quick-tool-bgm-disk {
  width: 56px;
  height: 56px;
  background: #1e293b;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  box-shadow: 0 10px 20px rgba(0, 0, 0, 0.2);
  position: relative;
}

.quick-tool-bgm-disk :deep(.el-icon) {
  color: #fff;
}

.quick-tool-bgm-spin {
  animation: quickToolSpin 4s linear infinite;
}

@keyframes quickToolSpin {
  from {
    transform: rotate(0deg);
  }
  to {
    transform: rotate(360deg);
  }
}

.quick-tool-bgm-title {
  font-weight: 900;
  font-size: 16px;
  color: #0f172a;
  margin: 0 0 4px;
}

.quick-tool-bgm-author {
  font-size: 12px;
  color: #7c3aed;
  font-weight: 700;
  margin: 0;
}

@media (prefers-reduced-motion: reduce) {
  .quick-tool-status-badge.is-loading-blink,
  .quick-tool-scanner-line,
  .quick-tool-btn-shimmer::after,
  .quick-tool-spin-icon,
  .quick-tool-dot-loading span,
  .quick-tool-progress-fill {
    animation: none !important;
  }

  .quick-tool-progress-fill {
    transform: none;
    width: 55%;
  }
}

/* 保留旧样式供其他引用 */
.main-content {
  flex: 1;
  overflow-y: auto;
}

.content-inner {
  max-width: 960px;
  margin: 0 auto;
  padding: 32px 24px 176px;
}

.greeting-card {
  display: flex;
  gap: 32px;
  margin-bottom: 48px;
}

.greeting-icon-wrap {
  width: 64px;
  height: 64px;
  border-radius: 24px;
  background: #1e293b;
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  box-shadow: 0 8px 24px rgba(30, 41, 59, 0.2);
  transition: transform 0.2s;
}

.greeting-body {
  flex: 1;
  padding-top: 8px;
}

.greeting-title {
  font-size: 30px;
  font-weight: 900;
  color: #1e293b;
  letter-spacing: -0.02em;
  margin: 0 0 20px 0;
}

.guide-card {
  background: #fff;
  padding: 32px;
  border-radius: 32px;
  border: 1px solid #f1f5f9;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.05);
  font-size: 16px;
  font-weight: 500;
  color: #64748b;
  line-height: 1.6;
}

.guide-highlight {
  color: #f97316;
  font-weight: 700;
  text-decoration: underline;
  text-underline-offset: 4px;
  text-decoration-color: #fed7aa;
}

.template-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
  margin-top: 24px;
}

.template-item {
  padding: 16px;
  border: 1px solid #f1f5f9;
  border-radius: 16px;
  cursor: pointer;
  transition: all 0.2s;
}

.template-item:hover {
  border-color: rgba(249, 115, 22, 0.3);
  background: rgba(255, 237, 213, 0.3);
}

.template-name {
  display: block;
  font-weight: 700;
  color: #1e293b;
  margin-bottom: 4px;
}

.template-desc {
  font-size: 11px;
  color: #94a3b8;
}

.ai-draft-card {
  background: #fff;
  padding: 48px;
  border-radius: 48px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.05);
  border: 1px solid #f1f5f9;
}

.ai-draft-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 32px;
}

.ai-draft-status {
  display: flex;
  align-items: center;
  gap: 12px;
  font-size: 11px;
  font-weight: 900;
  color: #94a3b8;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

.pulse-dot {
  width: 12px;
  height: 12px;
  background: #f97316;
  border-radius: 50%;
  animation: pulse 1.5s ease-in-out infinite;
}

@keyframes pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.5; }
}

.ai-draft-title {
  font-size: 24px;
  font-weight: 700;
  color: #1e293b;
  margin: 0 0 24px 0;
}

.ai-draft-divider {
  height: 1px;
  background: #f8fafc;
  margin: 0 0 24px 0;
}

.ai-draft-content {
  font-size: 18px;
  color: #475569;
  line-height: 1.8;
  margin: 0;
}

.floating-input-wrap {
  position: absolute;
  bottom: 40px;
  left: 0;
  right: 0;
  padding: 0 48px;
  display: flex;
  justify-content: center;
  pointer-events: none;
}

.floating-input-wrap > * {
  pointer-events: auto;
}

.floating-input {
  width: 100%;
  max-width: 896px;
  border-radius: 32px;
  padding: 8px;
  display: flex;
  align-items: center;
  box-shadow: 0 8px 32px rgba(30, 41, 59, 0.08);
  transition: box-shadow 0.2s;
}

.floating-input:focus-within {
  box-shadow: 0 0 0 4px rgba(249, 115, 22, 0.1);
}

.glass-input {
  background: rgba(255, 255, 255, 0.7);
  backdrop-filter: blur(20px);
  border: 1px solid rgba(255, 255, 255, 0.3);
}

.floating-add-btn {
  width: 56px;
  height: 56px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #94a3b8;
  background: none;
  border: none;
  cursor: pointer;
  transition: all 0.2s;
}

.floating-add-btn:hover {
  background: #fff;
  color: #f97316;
}

.floating-textarea {
  flex: 1;
  padding: 16px;
  border: none;
  outline: none;
  background: transparent;
  font-size: 16px;
  font-weight: 500;
  resize: none;
  min-height: 40px;
}

.floating-textarea::placeholder {
  color: #cbd5e1;
}

.floating-send-btn {
  height: 56px;
  padding: 0 40px;
  background: #1e293b;
  color: #fff;
  border: none;
  border-radius: 26px;
  font-size: 14px;
  font-weight: 700;
  display: flex;
  align-items: center;
  gap: 12px;
  cursor: pointer;
  box-shadow: 0 4px 12px rgba(249, 115, 22, 0.1);
  transition: background 0.2s;
}

.floating-send-btn:hover {
  background: #f97316;
}

.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.5s ease, transform 0.5s ease;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
  transform: translateY(20px);
}

.right-icon {
  font-size: 18px;
  color: #94a3b8;
}

.right-toolbar {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  padding: 12px 16px;
  border-bottom: 1px solid #f1f5f9;
}

.toolbar-btn {
  width: 32px;
  height: 32px;
  border: 1px solid #e2e8f0;
  background: #fff;
  border-radius: 6px;
  cursor: pointer;
  font-size: 13px;
  font-weight: 600;
  color: #64748b;
  display: flex;
  align-items: center;
  justify-content: center;
  font-family: inherit;
}

.toolbar-btn:hover {
  background: #f1f5f9;
  color: #f97316;
}

.output-panel-fade-enter-active,
.output-panel-fade-leave-active {
  transition: opacity 0.4s ease, transform 0.4s ease;
}
.output-panel-fade-enter-from,
.output-panel-fade-leave-to {
  opacity: 0;
  transform: translateY(10px);
}

/* 灵感库 / 捕捉舱：参与 flex 撑满面板（勿用 absolute，父级高度偶发为 0 会导致整区空白） */
.insp-drawer-inner {
  flex: 1 1 0%;
  min-height: 0;
  width: 100%;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.insp-drawer-scroll {
  flex: 1 1 0%;
  min-height: 0;
  overflow-y: auto;
  overflow-x: hidden;
  /* 顶部留白：避免卡片 hover 上移 translateY 时上边框被 overflow 裁切 */
  padding: 10px 10px 8px;
  background: #fff;
  scrollbar-width: thin;
}

.insp-drawer-scroll::-webkit-scrollbar {
  width: 4px;
}

.insp-drawer-scroll::-webkit-scrollbar-thumb {
  background: #e2e8f0;
  border-radius: 4px;
}

.insp-drawer-footer {
  flex-shrink: 0;
  margin-top: auto;
  padding: 16px 22px calc(22px + env(safe-area-inset-bottom, 0px));
  border-top: 1px solid #f8fafc;
  background: #fff;
  box-shadow: 0 -8px 24px rgba(15, 23, 42, 0.04);
}

.insp-drawer-footer.insp-drawer-footer--after-capture-chips {
  border-top: none;
  padding-top: 8px;
  box-shadow: 0 -8px 24px rgba(15, 23, 42, 0.04);
}

.insp-footer-btn {
  width: 100%;
  padding: 16px 18px;
  border: none;
  border-radius: 20px;
  font-size: 15px;
  font-weight: 950;
  letter-spacing: 0.04em;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
  cursor: pointer;
  transition:
    background 0.25s ease,
    color 0.25s ease,
    box-shadow 0.25s ease,
    transform 0.15s ease;
  font-family: inherit;
}

.insp-footer-btn--primary {
  background: #f97316;
  color: #fff;
  box-shadow: 0 10px 25px rgba(249, 115, 22, 0.2);
}

.insp-footer-btn--primary:hover:not(:disabled) {
  background: #ea580c;
}

.insp-footer-btn--primary:active:not(:disabled) {
  transform: scale(0.99);
}

.insp-footer-btn--muted {
  background: #f1f5f9;
  color: #94a3b8;
  cursor: not-allowed;
}

.insp-footer-btn:disabled {
  opacity: 0.85;
  cursor: not-allowed;
}

/* 灵感列表单条卡片（对齐参考稿 .ins-item-card） */
.ins-list-item {
  position: relative;
  z-index: 0;
  background: #fff;
  border: 1.5px solid #f1f5f9;
  border-radius: 16px;
  padding: 12px 14px;
  margin-bottom: 16px;
  cursor: pointer;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.01);
  transition:
    border-color 0.3s cubic-bezier(0.16, 1, 0.3, 1),
    box-shadow 0.3s cubic-bezier(0.16, 1, 0.3, 1),
    transform 0.3s cubic-bezier(0.16, 1, 0.3, 1);
}

.ins-list-item--active {
  border-color: #f97316;
  box-shadow: 0 4px 16px rgba(249, 115, 22, 0.07);
}

.ins-list-item:hover {
  z-index: 2;
  border-color: #f97316;
  transform: translateY(-4px);
  box-shadow: 0 12px 30px rgba(249, 115, 22, 0.08);
}

.ins-list-item--active:hover {
  box-shadow: 0 12px 30px rgba(249, 115, 22, 0.1);
}

.ins-list-item__top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 16px;
}

.ins-list-item__left {
  display: flex;
  align-items: center;
  min-width: 0;
}

.ins-index {
  flex-shrink: 0;
  font-family: ui-monospace, 'SF Mono', 'Courier New', monospace;
  font-size: 13px;
  font-weight: 950;
  color: #475569;
  background: #f1f5f9;
  padding: 3px 8px;
  border-radius: 8px;
  margin-right: 12px;
}

.ins-card-tag {
  font-size: 10px;
  font-weight: 800;
  color: #f97316;
  background: #fff7ed;
  padding: 4px 12px;
  border-radius: 8px;
}

.ins-meta-group {
  display: flex;
  align-items: center;
  gap: 14px;
  flex-shrink: 0;
}

.ins-card-time {
  font-size: 11px;
  font-weight: 800;
  color: #64748b;
  font-family: ui-monospace, 'SF Mono', 'Courier New', monospace;
  letter-spacing: 0.5px;
}

.ins-action-icons {
  display: flex;
  align-items: center;
  gap: 10px;
}

.ins-card-content {
  margin: 0;
  font-size: 14px;
  font-weight: 500;
  line-height: 1.7;
  color: #334155;
}

.insp-drawer-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 48px 16px 32px;
  text-align: center;
  opacity: 0.35;
}

.insp-drawer-empty-icon {
  color: #94a3b8;
  margin-bottom: 12px;
}

.insp-drawer-empty-text {
  margin: 0;
  font-size: 13px;
  font-weight: 800;
  color: #64748b;
}

.insp-drawer-capture {
  padding-bottom: 4px;
}

/* 捕捉模式：标签行与主按钮同在滚动区外，固定在抽屉底部 */
.insp-drawer-capture-bottom {
  flex-shrink: 0;
  padding: 12px 22px 10px;
  background: #fff;
  border-top: 1px solid #f8fafc;
}

.insp-capture-subtitle {
  margin: 0 0 20px;
  font-size: 13px;
  font-weight: 700;
  color: #94a3b8;
  line-height: 1.5;
}

.insp-textarea-shell {
  position: relative;
  border: 2px solid #ffedd5;
  border-radius: 24px;
  padding: 20px 20px 40px;
  margin-bottom: 0;
  background: #fff;
  transition: border-color 0.25s ease;
}

.insp-textarea-shell:focus-within {
  border-color: #fdba74;
}

.insp-main-textarea {
  width: 100%;
  min-height: 400px;
  border: none;
  outline: none;
  resize: none;
  font-size: 16px;
  line-height: 1.6;
  color: #1e293b;
  font-weight: 500;
  font-family: inherit;
  background: transparent;
  box-sizing: border-box;
}

.insp-main-textarea::placeholder {
  color: #cbd5e1;
}

.insp-textarea-count {
  position: absolute;
  bottom: 14px;
  right: 18px;
  font-size: 11px;
  font-weight: 700;
  color: #cbd5e1;
}

.insp-prop-label {
  display: block;
  font-size: 12px;
  font-weight: 950;
  color: #94a3b8;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  margin-bottom: 12px;
}

.insp-prop-row {
  display: flex;
  align-items: stretch;
  gap: 8px;
  width: 100%;
  flex-wrap: nowrap;
}

.insp-prop-chip {
  flex: 1;
  min-width: 0;
  padding: 8px 6px;
  border-radius: 12px;
  background: #f8fafc;
  border: 1.5px solid #f1f5f9;
  font-size: 11px;
  font-weight: 800;
  color: #64748b;
  cursor: pointer;
  transition:
    background 0.2s ease,
    color 0.2s ease,
    border-color 0.2s ease,
    box-shadow 0.2s ease;
  white-space: nowrap;
  text-align: center;
  font-family: inherit;
}

.insp-prop-chip.is-active {
  background: #f97316;
  color: #fff;
  border-color: #f97316;
  box-shadow: 0 4px 12px rgba(249, 115, 22, 0.2);
}

.inspiration-star {
  color: #1e293b !important;
}

.inspiration-load-more {
  margin-top: 8px;
  padding: 8px 12px;
  width: 100%;
  font-size: 12px;
  color: #f97316;
  background: #fff7ed;
  border: 1px solid #fed7aa;
  border-radius: 12px;
  cursor: pointer;
  transition: all 0.2s;
}

.inspiration-load-more:hover:not(:disabled) {
  background: #ffedd5;
  border-color: #fdba74;
}

.inspiration-load-more:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.ins-list-item .ins-icon-btn {
  color: #94a3b8;
  transition:
    color 0.2s ease,
    transform 0.2s ease;
}

.ins-list-item .inspiration-item-use {
  cursor: pointer;
}

.ins-list-item .inspiration-item-use:hover {
  color: #f97316;
  transform: scale(1.1);
}

.ins-list-item .inspiration-item-delete {
  flex-shrink: 0;
  padding: 0;
  border: none;
  background: transparent;
  color: #94a3b8;
  cursor: pointer;
  border-radius: 6px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  line-height: 0;
}

.ins-list-item .inspiration-item-delete:hover {
  color: #ef4444;
  transform: scale(1.1);
}

.right-input-area {
  display: flex;
  gap: 12px;
  padding: 16px;
  border-top: 1px solid #f1f5f9;
}

.creation-input {
  flex: 1;
  padding: 10px 16px;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  font-size: 13px;
}

.creation-input:focus {
  outline: none;
  border-color: #f97316;
}

.right-input-area .send-btn {
  padding: 10px 20px;
  background: #f97316;
  color: #fff;
  border: none;
  border-radius: 8px;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
}

.right-input-area .send-btn:hover {
  background: #ea580c;
}

.custom-scrollbar::-webkit-scrollbar {
  width: 4px;
}

.custom-scrollbar::-webkit-scrollbar-track {
  background: transparent;
}

.custom-scrollbar::-webkit-scrollbar-thumb {
  background: #e2e8f0;
  border-radius: 10px;
}

.sidebar-footer {
  background: #fff;
  padding: 12px 12px;
}

.footer-header {
  display: flex;
  align-items: center;
  justify-content: flex-start;
  position: relative;
  margin-bottom: 12px;
  padding: 0 4px;
  min-height: 28px;
}

.footer-header .section-title {
  margin: 0;
  align-items: center;
}

.footer-header .add-btn {
  position: absolute;
  right: 0;
  top: 50%;
  transform: translateY(-50%);
}

.add-btn {
  width: 20px;
  height: 20px;
  background: #f1f5f9;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #94a3b8;
  border: none;
  cursor: pointer;
  font-size: 10px;
  transition: all 0.2s;
}

.add-btn:hover {
  background: #f97316;
  color: #fff;
}

.notes-list {
  display: flex;
  flex-direction: column;
  gap: 16px;
  overflow-y: auto;
  padding: 0 2px;
}

.note-card {
  position: relative;
  padding: 16px;
  /* padding-right: 36px; */
  background: #fff;
  border: 1px solid #f1f5f9;
  border-radius: 16px;
  cursor: pointer;
  transition: all 0.2s;
  width: 100%;
  box-sizing: border-box;
}

.note-delete-btn {
  position: absolute;
  right: 12px;
  top: 50%;
  transform: translateY(-50%);
  width: 24px;
  height: 24px;
  border: none;
  background: transparent;
  color: #94a3b8;
  cursor: pointer;
  border-radius: 6px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 11px;
  opacity: 0;
  transition: all 0.2s;
}

.note-card:hover .note-delete-btn {
  opacity: 1;
}

.note-delete-btn:hover {
  background: #fee2e2;
  color: #dc2626;
}

.note-card:hover {
  border-color: #fed7aa;
  box-shadow: 0 4px 12px rgba(249, 115, 22, 0.05);
}

.note-content {
  font-size: 12px;
  color: #475569;
  line-height: 1.6;
  margin: 0 0 5px 0;
  overflow: hidden;
  text-overflow: ellipsis;
  display: -webkit-box;
  -webkit-line-clamp: 3;
  line-clamp: 3;
  -webkit-box-orient: vertical;
}

.note-card:hover .note-content {
  color: #334155;
}

.note-meta {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 10px;
  font-weight: 500;
}

.note-date {
  color: #94a3b8;
}

.note-time {
  color: #f97316;
  background: #fff7ed;
  padding: 2px 8px;
  border-radius: 9999px;
}

/* 主区域 */
.workspace-main {
  flex: 1;
  display: flex;
  flex-direction: column;
  background: #fff;
  position: relative;
}

.main-header {
  height: 56px;
  border-bottom: 1px solid #f1f5f9;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 24px;
  background: #fff;
  z-index: 10;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.toggle-btn {
  background: none;
  border: none;
  color: #cbd5e1;
  cursor: pointer;
  font-size: 14px;
  padding: 4px;
}

.toggle-btn:hover {
  color: #64748b;
}

.header-divider {
  width: 1px;
  height: 16px;
  background: #e2e8f0;
}

.header-label {
  font-size: 12px;
  font-weight: 700;
  color: #94a3b8;
  text-transform: uppercase;
  letter-spacing: 0.1em;
}

.back-btn {
  margin-left: 16px;
  width: 36px;
  height: 36px;
  padding: 0;
  background: #f1f5f9;
  border: none;
  border-radius: 50%;
  font-size: 14px;
  color: #64748b;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
}

.back-btn:hover {
  background: #e2e8f0;
  color: #334155;
}

.message-list {
  flex: 1;
  overflow-y: auto;
  padding: 10px 24px 0px;
}

.message-inner {
  max-width: 672px;
  margin: 0 auto;
  /* padding: 10px 0; */
}

.empty-state {
  text-align: center;
  padding: 80px 0;
}

.empty-icon {
  width: 48px;
  height: 48px;
  background: #fff7ed;
  color: #f97316;
  border-radius: 16px;
  display: flex;
  align-items: center;
  justify-content: center;
  margin: 0 auto 16px;
  font-size: 20px;
}

.empty-title {
  font-size: 18px;
  font-weight: 800;
  color: #1e293b;
  margin: 0 0 8px 0;
}

.empty-desc {
  font-size: 11px;
  color: #94a3b8;
  margin: 0;
}

.message-row {
  display: flex;
  gap: 16px;
  width: 100%;
  margin-bottom: 32px;
}

.message-user {
  justify-content: flex-end;
}

.message-assistant {
  justify-content: flex-start;
}

.msg-avatar {
  width: 32px;
  height: 32px;
  border-radius: 8px;
  background: #f97316;
  display: flex;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  color: #fff;
  font-size: 12px;
}

.msg-bubble {
  max-width: 85%;
  padding: 14px;
  border-radius: 16px;
  font-size: 13px;
  line-height: 1.6;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.06);
}

.bubble-user {
  background: #0f172a;
  color: #fff;
}

.bubble-assistant {
  background: #f8fafc;
  color: #334155;
  border: 1px solid #f1f5f9;
}

/* 洞察卡片 */
.insight-wrapper {
  margin-top: auto;
  padding: 16px 20px 20px;
  flex-shrink: 0;
}

.insight-wrapper.insight-top {
  margin-top: 0;
  padding: 16px 20px 12px;
}

.insight-card {
  background: #0f172a;
  box-shadow: 0 20px 40px -10px rgba(0, 0, 0, 0.3);
  border: 1px solid rgba(255, 255, 255, 0.05);
  padding: 20px;
  border-radius: 16px;
  min-height: 100px;
  color: #fff;
  display: flex;
  gap: 12px;
  align-items: center;
}

.insight-icon {
  width: 32px;
  height: 32px;
  background: #f97316;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  box-shadow: 0 4px 12px rgba(249, 115, 22, 0.3);
  font-size: 14px;
}

.insight-content {
  flex: 1;
  min-width: 0;
}

.insight-meta {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 2px;
}

.insight-label {
  font-size: 9px;
  font-weight: 800;
  color: #f97316;
  text-transform: uppercase;
  letter-spacing: 0.1em;
}

.insight-dot {
  width: 4px;
  height: 4px;
  border-radius: 50%;
  background: #475569;
}

.insight-tag {
  font-size: 9px;
  color: #94a3b8;
  text-transform: uppercase;
}

.insight-text {
  font-size: 11px;
  color: #e2e8f0;
  line-height: 1.5;
  margin: 0;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.insight-highlight {
  color: #fdba74;
  font-weight: 700;
}

/* 输入区 */
.input-area {
  padding: 20px 24px 24px;
  border-top: 1px solid #f1f5f9;
  background: #fff;
  z-index: 20;
}

.input-wrapper {
  max-width: 672px;
  margin: 0 auto;
  position: relative;
}

.mode-pills {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-bottom: 16px;
}

.mode-pill {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 8px 16px;
  border-radius: 16px;
  border: 1px solid;
  font-size: 12px;
  font-weight: 800;
  cursor: pointer;
  transition: all 0.2s;
  flex-shrink: 0;
}

.mode-pill:hover:not(.active) {
  opacity: 0.85;
  transform: scale(1.02);
}

.mode-pill i {
  font-size: 12px;
}

/* 讲故事 */
.mode-pill.tag-story {
  color: #8b5cf6;
  background: #f5f3ff;
  border-color: #ddd6fe;
}

.mode-pill.tag-story.active {
  background: #8b5cf6;
  color: #fff;
  border-color: #8b5cf6;
  box-shadow: 0 4px 12px rgba(139, 92, 246, 0.3);
}

/* 找选题 */
.mode-pill.tag-topic {
  color: #0ea5e9;
  background: #f0f9ff;
  border-color: #bae6fd;
}

.mode-pill.tag-topic.active {
  background: #0ea5e9;
  color: #fff;
  border-color: #0ea5e9;
  box-shadow: 0 4px 12px rgba(14, 165, 233, 0.3);
}

/* 讲观点 */
.mode-pill.tag-view {
  color: #10b981;
  background: #ecfdf5;
  border-color: #a7f3d0;
}

.mode-pill.tag-view.active {
  background: #10b981;
  color: #fff;
  border-color: #10b981;
  box-shadow: 0 4px 12px rgba(16, 185, 129, 0.3);
}

/* 蹭热点 */
.mode-pill.tag-trend {
  color: #f43f5e;
  background: #fff1f2;
  border-color: #fecdd3;
}

.mode-pill.tag-trend.active {
  background: #f43f5e;
  color: #fff;
  border-color: #f43f5e;
  box-shadow: 0 4px 12px rgba(244, 63, 94, 0.3);
}

/* 文案改写 */
.mode-pill.tag-rewrite {
  color: #f59e0b;
  background: #fffbeb;
  border-color: #fde68a;
}

.mode-pill.tag-rewrite.active {
  background: #f59e0b;
  color: #fff;
  border-color: #f59e0b;
  box-shadow: 0 4px 12px rgba(245, 158, 11, 0.3);
}

.input-box {
  background: #fff;
  border: 1px solid #e2e8f0;
  border-radius: 16px;
  padding: 12px 16px;
  display: flex;
  flex-direction: column;
  transition: all 0.2s;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.06);
}

.input-box:focus-within {
  border-color: #e2e8f0;
  box-shadow: 0 0 0 2px rgba(249, 115, 22, 0.1);
}

.input-textarea {
  width: 100%;
  background: transparent;
  padding: 8px 0 12px;
  font-size: 14px;
  border: none;
  outline: none;
  resize: none;
  min-height: 80px;
  font-family: inherit;
}

.input-textarea::placeholder {
  color: #94a3b8;
}

.input-actions {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0 8px 4px;
}

.input-tools {
  display: flex;
  align-items: center;
  gap: 12px;
}

.input-tool-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 32px;
  height: 32px;
  background: none;
  border: none;
  color: #94a3b8;
  cursor: pointer;
  font-size: 16px;
  padding: 0;
  border-radius: 8px;
  transition: color 0.2s, background 0.2s;
}

.input-tool-btn:hover {
  color: #f97316;
  background: #f1f5f9;
}

.input-tool-btn .input-tool-fallback {
  display: none;
  font-size: 12px;
}

.icon-fallback .input-tool-btn i {
  display: none;
}

.icon-fallback .input-tool-btn .input-tool-fallback {
  display: inline;
}

.icon-fallback .input-tool-btn {
  width: auto;
  padding: 0 10px;
}

.send-btn {
  padding: 8px 16px;
  background: #0f172a;
  color: #fff;
  border: none;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  font-size: 13px;
  font-weight: 600;
  transition: all 0.2s;
}

.send-btn:hover {
  background: #ea580c;
}

.send-btn:active {
  transform: scale(0.95);
}

/* 右侧边栏：快速灵感 */
.right-sidebar {
  width: 288px;
  flex-shrink: 0;
  background: #fff;
  border-left: 1px solid #e2e8f0;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.right-sidebar-inspiration .inspiration-section {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-height: 0;
  padding: 16px 20px;
}

.right-sidebar-inspiration .inspiration-header {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 16px;
  flex-shrink: 0;
}

.inspiration-avatar-dropdown {
  flex-shrink: 0;
}

.inspiration-avatar-wrap {
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
}

.inspiration-avatar {
  background: #f1f5f9;
  color: #94a3b8;
}

.inspiration-avatar-wrap:hover .inspiration-avatar {
  background: #e2e8f0;
  color: #64748b;
}

.inspiration-title {
  flex: 1;
  min-width: 0;
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 11px;
  font-weight: 800;
  color: #94a3b8;
  text-transform: uppercase;
  letter-spacing: 0.1em;
  margin: 0;
}

.inspiration-title-icon {
  color: #eab308;
  font-size: 12px;
}

.right-sidebar-inspiration .notes-list-full {
  flex: 1;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 16px;
  min-height: 0;
}

.right-sidebar-inspiration .inspiration-placeholder {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 24px;
  text-align: center;
}

.right-sidebar-inspiration .placeholder-text {
  font-size: 14px;
  color: #94a3b8;
  margin: 0 0 8px 0;
}

.right-sidebar-inspiration .placeholder-hint {
  font-size: 12px;
  color: #cbd5e1;
  margin: 0;
  line-height: 1.5;
}

/* 蹭热点 · 全网实时热点榜（对齐参考 HTML hot-item / hot-rank / btn-ceng） */
.right-trends.hot-trends-panel {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-height: 0;
  overflow: hidden;
  padding: 0;
  border-top: none;
  background: #ffffff;
}

.hot-trends-live-pill {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  flex-shrink: 0;
  padding: 6px 12px;
  background: #ecfdf5;
  border: 1px solid #d1fae5;
  border-radius: 999px;
}

.hot-trends-live-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #10b981;
  flex-shrink: 0;
  animation: hot-trends-live-pulse 1.5s ease-in-out infinite;
}

@keyframes hot-trends-live-pulse {
  0%,
  100% {
    opacity: 1;
  }
  50% {
    opacity: 0.45;
  }
}

.hot-trends-live-text {
  font-size: 9px;
  font-weight: 950;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: #059669;
}

.hot-trends-list {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  overflow-x: hidden;
  display: flex;
  flex-direction: column;
  align-items: stretch;
  gap: 16px;
  /* 顶部尽量贴紧抽屉头；左右略留空；底部为 hover scale 留余量 */
  padding: 0 6px 20px;
  background: #ffffff;
  scrollbar-width: thin;
}

.hot-trends-list::-webkit-scrollbar {
  width: 4px;
}

.hot-trends-list::-webkit-scrollbar-thumb {
  background: #e2e8f0;
  border-radius: 4px;
}

.hot-trend-item {
  position: relative;
  z-index: 0;
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 20px;
  border-radius: 26px;
  background: #ffffff;
  border: 1.5px solid #f1f5f9;
  transition:
    transform 0.3s ease,
    border-color 0.3s ease,
    box-shadow 0.3s ease;
  cursor: default;
}

.hot-trend-item:hover {
  z-index: 2;
  transform: scale(1.02);
  border-color: var(--el-color-primary);
  box-shadow: 0 10px 28px rgba(var(--el-color-primary-rgb), 0.18);
}

.hot-trend-rank {
  width: 36px;
  height: 36px;
  min-width: 36px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 14px;
  font-weight: 950;
  color: #fff;
  flex-shrink: 0;
  line-height: 1;
}

.hot-trend-rank--1 {
  background: #f97316;
}

.hot-trend-rank--2 {
  background: #3b82f6;
}

.hot-trend-rank--3 {
  background: #8b5cf6;
}

.hot-trend-rank--4 {
  background: #94a3b8;
}

.hot-trend-body {
  flex: 1;
  min-width: 0;
}

.hot-trend-title {
  margin: 0 0 8px 0;
  font-size: 14px;
  font-weight: 950;
  color: #0f172a;
  line-height: 1.35;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.hot-trend-title-link {
  text-decoration: none;
  color: inherit;
  transition: color 0.2s;
}

.hot-trend-title-link:hover {
  color: #f97316;
}

.hot-trend-meta {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}

.hot-trend-heat {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 10px;
  font-weight: 800;
  color: #f43f5e;
}

.hot-trend-flame {
  flex-shrink: 0;
  color: #f43f5e;
}

.hot-trend-now {
  font-size: 10px;
  font-weight: 800;
  color: #cbd5e1;
  letter-spacing: 0.14em;
  text-transform: uppercase;
}

.hot-trend-btn-ceng {
  flex-shrink: 0;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 10px 14px;
  border: none;
  border-radius: 12px;
  background: var(--el-color-primary);
  color: #fff;
  font-size: 11px;
  font-weight: 950;
  cursor: pointer;
  transition:
    background 0.2s ease,
    transform 0.2s ease;
  font-family: inherit;
  line-height: 1;
}

.hot-trend-btn-ceng:hover {
  background: var(--el-color-primary-dark-2);
  transform: translateY(-2px);
}

.hot-trend-btn-ceng :deep(svg) {
  flex-shrink: 0;
}

/* 热点榜骨架 */
.hot-trends-skeleton-card {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 20px;
  border-radius: 26px;
  background: #fff;
  border: 1.5px solid #f1f5f9;
}

.hot-trends-skeleton-rank {
  width: 36px;
  height: 36px;
  min-width: 36px;
  border-radius: 50%;
  background: linear-gradient(90deg, #f1f5f9 25%, #e2e8f0 50%, #f1f5f9 75%);
  background-size: 200% 100%;
  animation: outputPanelLoading 2s infinite linear;
}

.hot-trends-skeleton-main {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 10px;
  min-width: 0;
}

.hot-trends-skeleton-line {
  height: 12px;
  border-radius: 8px;
  background: linear-gradient(90deg, #f1f5f9 25%, #e2e8f0 50%, #f1f5f9 75%);
  background-size: 200% 100%;
  animation: outputPanelLoading 2s infinite linear;
}

.hot-trends-skeleton-line--lg {
  width: 88%;
}

.hot-trends-skeleton-line--sm {
  width: 52%;
}

.hot-trends-skeleton-btn {
  width: 88px;
  height: 36px;
  border-radius: 12px;
  flex-shrink: 0;
  background: linear-gradient(90deg, #ffedd5 25%, #fed7aa 50%, #ffedd5 75%);
  background-size: 200% 100%;
  animation: outputPanelLoading 2s infinite linear;
}

/* 算力明细弹窗 - 图2 极致优化版 */
:deep(.compute-detail-dialog-v3 .el-dialog) {
  border-radius: 24px;
  overflow: hidden;
  box-shadow: 0 25px 50px -12px rgba(0, 0, 0, 0.25);
  border: 1px solid rgba(255, 255, 255, 0.4);
}

:deep(.compute-detail-dialog-v3 .el-dialog__header) {
  padding: 0;
  margin: 0;
  border: none;
}

:deep(.compute-detail-dialog-v3 .el-dialog__body) {
  padding: 0;
  max-height: 55vh;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

:deep(.compute-detail-dialog-v3 .el-dialog__footer) {
  padding: 0;
  border: none;
}

.compute-detail-dialog-header-v3 {
  padding: 28px 28px 20px;
  background: #fff;
  display: flex;
  align-items: center;
  justify-content: space-between;
  box-shadow: 0 10px 30px -10px rgba(0, 0, 0, 0.06);
  border-bottom: 1px solid #f8fafc;
  border-radius: 24px 24px 0 0;
}

.compute-detail-close-btn {
  width: 40px;
  height: 40px;
  padding: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #f8fafc;
  border: none;
  border-radius: 50%;
  color: #94a3b8;
  cursor: pointer;
  transition: all 0.2s;
}

.compute-detail-close-btn:hover {
  background: #f1f5f9;
  color: #475569;
}

.compute-detail-close-btn:active {
  transform: scale(0.95);
}

.compute-detail-header-left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.compute-detail-header-icon-v3 {
  width: 40px;
  height: 40px;
  border-radius: 16px;
  background: #fff7ed;
  color: #ff6b35;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.06);
  border: 1px solid rgba(255, 107, 61, 0.2);
}

.compute-detail-dialog-title {
  font-size: 20px;
  font-weight: 800;
  color: #0f172a;
  margin: 0;
  letter-spacing: -0.02em;
  line-height: 1.2;
}

.compute-detail-dialog-subtitle {
  font-size: 12px;
  font-weight: 500;
  color: #94a3b8;
  margin: 4px 0 0 0;
}

.compute-detail-dialog-body-v3 {
  min-height: 80px;
  max-height: 55vh;
  overflow-y: auto;
}

.compute-detail-dialog-body-v3::-webkit-scrollbar {
  display: none;
}

.compute-detail-dialog-body-v3 {
  -ms-overflow-style: none;
  scrollbar-width: none;
}

.compute-detail-list-v3 {
  list-style: none;
  margin: 0;
  padding: 0;
}

.compute-detail-item-v3 {
  border-bottom: 1px solid rgba(241, 245, 249, 0.8);
  transition: all 0.2s;
  border-left: 3px solid transparent;
}

.compute-detail-item-v3:hover {
  background: #f8fafc;
  border-left-color: #ff6b35;
}

.compute-detail-item-inner-v3 {
  display: flex;
  align-items: flex-start;
  gap: 16px;
  padding: 10px 12px;
}

.compute-detail-item-icon-v3 {
  flex-shrink: 0;
  width: 48px;
  height: 48px;
  border-radius: 14px;
  border: 1px solid rgba(241, 245, 249, 0.8);
  background: #fff;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
  display: flex;
  align-items: center;
  justify-content: center;
  color: #94a3b8;
  transition: all 0.2s;
  margin-top: 2px;
}

.compute-detail-item-v3:hover .compute-detail-item-icon-v3:not(.is-recharge) {
  color: #ff6b35;
  border-color: #fed7aa;
  background: #fff7ed;
}

.compute-detail-item-icon-v3.is-recharge {
  color: #10b981;
  border-color: #d1fae5;
}

.compute-detail-item-v3:hover .compute-detail-item-icon-v3.is-recharge {
  border-color: #a7f3d0;
  background: #ecfdf5;
}

.compute-detail-item-content-v3 {
  flex: 1;
  min-width: 0;
  padding-top: 2px;
}

.compute-detail-item-top-v3 {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 8px;
}

.compute-detail-item-title-wrap-v3 {
  display: flex;
  align-items: center;
  gap: 12px;
}

.compute-detail-item-action-v3 {
  font-size: 16px;
  font-weight: 700;
  color: #1e293b;
}

.compute-detail-item-status-v3 {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 11px;
  font-weight: 700;
  padding: 2px 8px;
  border-radius: 6px;
  color: #059669;
  background: #d1fae5;
  border: 1px solid rgba(16, 185, 129, 0.2);
}

.compute-detail-item-status-v3.is-failed {
  color: #dc2626;
  background: #fee2e2;
  border-color: rgba(220, 38, 38, 0.2);
}

.compute-detail-item-amount-v3 {
  font-size: 18px;
  font-weight: 800;
  color: #ff6b35;
  font-variant-numeric: tabular-nums;
  letter-spacing: -0.02em;
}

.compute-detail-item-amount-v3.is-recharge {
  color: #10b981;
}

.compute-detail-item-bottom-v3 {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 12px;
}

.compute-detail-item-detail-v3 {
  font-size: 13px;
  color: #64748b;
  line-height: 1.5;
  max-width: 80%;
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}

.compute-detail-item-detail-v3 .detail-remark {
  color: #475569;
  font-weight: 500;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.compute-detail-item-detail-v3 .detail-sep {
  color: #cbd5e1;
  flex-shrink: 0;
}

.compute-detail-item-detail-v3 .detail-model-pill {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 2px 8px;
  border-radius: 6px;
  background: rgba(241, 245, 249, 0.6);
  color: #64748b;
  font-size: 12px;
}

.compute-detail-item-detail-v3 .detail-model-pill .el-icon {
  color: #94a3b8;
}

.compute-detail-item-detail-v3 .detail-balance {
  color: #94a3b8;
  font-size: 12px;
}

.compute-detail-item-detail-v3 .detail-num {
  font-weight: 500;
  color: #64748b;
}

.compute-detail-item-detail-v3 .detail-num-bold {
  font-weight: 700;
  color: #334155;
}

.compute-detail-item-detail-v3 .detail-arrow {
  margin: 0 4px;
  color: #cbd5e1;
  vertical-align: middle;
}

.compute-detail-item-time-v3 {
  font-size: 12px;
  font-weight: 500;
  color: #94a3b8;
  flex-shrink: 0;
  white-space: nowrap;
}

.compute-detail-empty {
  padding: 24px;
  text-align: center;
  font-size: 14px;
  color: #94a3b8;
}

.compute-detail-dialog-footer-v3 {
  padding: 20px 24px 24px;
  background: #fff;
  box-shadow: 0 -10px 30px -10px rgba(0, 0, 0, 0.06);
  border-top: 1px solid #f8fafc;
  border-radius: 0 0 24px 24px;
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
}

.compute-detail-detail-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 14px 20px;
  font-size: 14px;
  font-weight: 700;
  color: #475569;
  background: #f8fafc;
  border: 1px solid rgba(226, 232, 240, 0.6);
  border-radius: 16px;
  cursor: pointer;
  transition: all 0.2s;
}

.compute-detail-detail-btn:hover {
  background: #f1f5f9;
  color: #1e293b;
}

.compute-detail-recharge-btn-v3 {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 14px 20px;
  font-size: 14px;
  font-weight: 700;
  color: #fff;
  background: linear-gradient(90deg, #ff6b35 0%, #e85d2a 100%);
  border: none;
  border-radius: 16px;
  cursor: pointer;
  box-shadow: 0 10px 15px -3px rgba(255, 107, 61, 0.2);
  transition: all 0.2s;
}

.compute-detail-recharge-btn-v3:hover {
  background: linear-gradient(90deg, #ff7a4b 0%, #f26431 100%);
  transform: translateY(-2px);
}

.compute-detail-recharge-btn-v3:active {
  transform: translateY(0);
}
</style>

<style>
/* append-to-body 的 el-drawer 在 body 下，scoped 带 data-v 的选择器常匹配不到，须全局覆盖 EP 默认 .el-drawer__header { margin-bottom: 32px } */
.el-drawer.workspace-side-drawer .el-drawer__header {
  margin-bottom: 0 !important;
}

/* 灵感库抽屉：限制抽屉高度 + body 参与 flex，顶栏固定、仅中间列表滚动、底栏贴底（与 monitor 抽屉同理） */
.el-drawer.workspace-side-drawer--inspiration {
  display: flex !important;
  flex-direction: column;
  max-height: 100vh;
  height: 100%;
}

.el-drawer.workspace-side-drawer--inspiration .el-drawer__header {
  flex-shrink: 0;
  background: #fff;
}

.el-drawer.workspace-side-drawer--inspiration .el-drawer__body {
  flex: 1 1 0% !important;
  min-height: 0 !important;
  overflow: hidden !important;
  display: flex !important;
  flex-direction: column !important;
}

/* 文案精炼：append-to-body 时须与灵感抽屉同样拉满高度，统计条才能贴在抽屉可视区域底部 */
.el-drawer.workspace-side-drawer--refine {
  display: flex !important;
  flex-direction: column;
  max-height: 100vh;
  height: 100%;
}

.el-drawer.workspace-side-drawer--refine .el-drawer__header {
  flex-shrink: 0;
}

.el-drawer.workspace-side-drawer--refine .el-drawer__body {
  flex: 1 1 0% !important;
  min-height: 0 !important;
  overflow: hidden !important;
  display: flex !important;
  flex-direction: column !important;
}

/* 排产中枢：append-to-body 时与精炼/灵感同结构，顶栏与蹭热点系列一致 */
.el-drawer.workspace-side-drawer--pipeline {
  display: flex !important;
  flex-direction: column;
  max-height: 100vh;
  height: 100%;
}

.el-drawer.workspace-side-drawer--pipeline .el-drawer__header {
  flex-shrink: 0;
  background: #fff;
}

.el-drawer.workspace-side-drawer--pipeline .el-drawer__body {
  flex: 1 1 0% !important;
  min-height: 0 !important;
  overflow: hidden !important;
  display: flex !important;
  flex-direction: column !important;
}

.agent-dropdown-popper.el-popper {
  padding: 0 !important;
}

.quick-tool-danger-word {
  color: #dc2626;
  font-weight: 900;
  background: #fee2e2;
  padding: 0 2px;
  border-radius: 2px;
}
</style>
