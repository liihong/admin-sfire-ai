<script setup lang="ts">
import { reactive, ref, computed, onMounted, onUnmounted } from 'vue'
import { usePageHudHold } from '@/composables/usePageHud'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import {
  ArrowLeft,
  ArrowRight,
  MagicStick,
  CircleCheck,
  Check,
} from '@element-plus/icons-vue'
import { generateIpReport, generateIpReportForEdit, getProjectOptions } from '@/api/projects'
import { buildActivateQuestionnairePayload } from '@/utils/projectInitPayload'

const FORM_STORAGE_KEY = 'ip_form_draft'
const EDIT_PREFILL_KEY = 'ip_edit_prefill'
const REPORT_STORAGE_KEY = 'ip_report_result'
const RESULT_VIEW_ONLY_KEY = 'ip_result_view_only'

const router = useRouter()
const loading = ref(false)
const loadingMessage = ref('')
const loadingStepIndex = ref(0)

const loadingSteps = [
  '正在分析人设定位...',
  '正在构建商业画像...',
  '正在提炼风格特征...',
  '正在生成内容策略...',
  '正在撰写报告...',
]

let loadingStepTimer: ReturnType<typeof setInterval> | null = null

function startLoadingStepRotation() {
  loadingStepIndex.value = 0
  loadingMessage.value = loadingSteps[0] ?? ''
  loadingStepTimer = setInterval(() => {
    loadingStepIndex.value = (loadingStepIndex.value + 1) % loadingSteps.length
    loadingMessage.value = loadingSteps[loadingStepIndex.value] ?? ''
  }, 2500)
}

function stopLoadingStepRotation() {
  if (loadingStepTimer) {
    clearInterval(loadingStepTimer)
    loadingStepTimer = null
  }
}

onUnmounted(() => {
  stopLoadingStepRotation()
})

const currentStep = ref(1)

type StepDef = {
  id: number
  title: string
  heading: string
  lead: string
}

const steps: StepDef[] = [
  {
    id: 1,
    title: '人设定位',
    heading: 'IP 个人定位',
    lead: '请您尽可能详细的填写该问卷，这将帮助AI更好地理解您的IP，从而生成更符合您需求的内容',
  },
  {
    id: 2,
    title: '商业定位',
    heading: 'IP 商业定位',
    lead: '描述产品、人群与优势，帮助 AI 理解您的变现逻辑',
  },
  {
    id: 3,
    title: '风格定位',
    heading: '定义表达的调性',
    lead: '设定IP的语气风格，帮助AI更好地理解您的IP特色',
  },
  {
    id: 4,
    title: '激活大脑',
    heading: '开启操盘之路',
    lead: '正在根据您的设定构建专属 AI 运营官...',
  },
]

const currentStepMeta = computed(() => {
  const i = Math.max(0, Math.min(currentStep.value - 1, steps.length - 1))
  return steps[i] ?? steps[0]!
})

/** 进度条：与 HTML 一致 (currentStep-1)/(n-1)*100% */
const stepperLinePercent = computed(() => ((currentStep.value - 1) / (steps.length - 1)) * 100)

const FALLBACK_INDUSTRY_OPTIONS = [
  { label: '通用', value: '通用' },
  { label: '科技数码', value: '科技数码' },
  { label: '美妆个护', value: '美妆个护' },
  { label: '教育培训', value: '教育培训' },
  { label: '餐饮美食', value: '餐饮美食' },
  { label: '母婴', value: '母婴' },
  { label: '健康', value: '健康' },
  { label: '其他', value: '其他' },
]

/** 与接口 tones 顺序一致，接口失败时兜底 */
const FALLBACK_TONE_OPTIONS = [
  '专业亲和',
  '幽默风趣',
  '严肃正式',
  '温暖治愈',
  '犀利直接',
  '娓娓道来',
  '激情澎湃',
  '冷静理性',
].map((t) => ({ label: t, value: t }))

/** 所属行业、语气风格：均来自 GET /api/v1/client/projects/options */
const industryOptions = ref<{ label: string; value: string }[]>([...FALLBACK_INDUSTRY_OPTIONS])
const toneDictOptions = ref<{ label: string; value: string }[]>([...FALLBACK_TONE_OPTIONS])

function labelValuePairFromItem(item: unknown): { label: string; value: string } | null {
  if (item == null) return null
  if (typeof item === 'string') {
    const s = item.trim()
    return s ? { label: s, value: s } : null
  }
  if (typeof item === 'number' && Number.isFinite(item)) {
    const s = String(item)
    return { label: s, value: s }
  }
  if (typeof item === 'object') {
    const o = item as Record<string, unknown>
    const v = o.value ?? o.dict_value ?? o.code ?? o.id ?? o.key
    const l = o.label ?? o.name ?? o.dict_label ?? o.title ?? v
    const value = String(v ?? l ?? '').trim()
    const label = String(l ?? value).trim()
    if (!value && !label) return null
    return { label: label || value, value: value || label }
  }
  return null
}

function labelValueListFromArray(arr: unknown[]): { label: string; value: string }[] {
  const out: { label: string; value: string }[] = []
  for (const x of arr) {
    const p = labelValuePairFromItem(x)
    if (p) out.push(p)
  }
  return out
}

function pickLabelValueArray(o: Record<string, unknown>, keys: string[]): { label: string; value: string }[] {
  for (const k of keys) {
    const v = o[k]
    if (Array.isArray(v) && v.length) return labelValueListFromArray(v)
  }
  return []
}

/** 解析 /projects/options：industries* + tones */
function parseProjectOptionsPayload(raw: unknown): {
  industries: { label: string; value: string }[]
  tones: { label: string; value: string }[]
} {
  const industryKeys = [
    'industries',
    'industry',
    'industry_options',
    'industryOptions',
    'list',
    'options',
    'items',
    'rows',
  ]
  const toneKeys = ['tones', 'tone_options', 'toneOptions', 'tone']

  const mergeFromObject = (o: Record<string, unknown>) => {
    const industries = pickLabelValueArray(o, industryKeys)
    const tones = pickLabelValueArray(o, toneKeys)
    return { industries, tones }
  }

  if (raw == null) return { industries: [], tones: [] }

  if (Array.isArray(raw)) {
    return { industries: labelValueListFromArray(raw), tones: [] }
  }

  if (typeof raw === 'object') {
    const o = raw as Record<string, unknown>
    let { industries, tones } = mergeFromObject(o)
    const nested = o.data
    if (typeof nested === 'object' && nested != null && !Array.isArray(nested)) {
      const inner = mergeFromObject(nested as Record<string, unknown>)
      if (!industries.length && inner.industries.length) industries = inner.industries
      if (!tones.length && inner.tones.length) tones = inner.tones
    }
    return { industries, tones }
  }

  return { industries: [], tones: [] }
}

async function loadDictOptions() {
  try {
    const raw = await getProjectOptions()
    const { industries: ind, tones: toneList } = parseProjectOptionsPayload(raw)
    if (ind.length) {
      industryOptions.value = ind
      const matchInd = ind.some((o) => o.value === form.industry || o.label === form.industry)
      if (!matchInd) form.industry = ind[0]!.value
    }
    if (toneList.length) {
      toneDictOptions.value = toneList
      const matchTone = toneList.some((o) => o.value === form.toneStyle || o.label === form.toneStyle)
      if (!matchTone) form.toneStyle = toneList[0]!.value
    } else if (!form.toneStyle.trim() && FALLBACK_TONE_OPTIONS.length) {
      form.toneStyle = FALLBACK_TONE_OPTIONS[0]!.value
    }
  } catch (_) {
    /* 接口失败时沿用本地兜底选项 */
  }
  if (!form.toneStyle.trim() && toneDictOptions.value.length) {
    form.toneStyle = toneDictOptions.value[0]!.value
  }
}

type IpInitForm = {
  ipName: string
  ipAge: string
  ipCity: string
  ipIdentity: string
  industry: string
  experienceIntro: string
  mainProducts: string
  audienceTarget: string
  painPoints: string
  advantages: string
  customerFeedback: string
  toneStyle: string
  catchphrase: string
}

const form = reactive<IpInitForm>({
  ipName: '',
  ipAge: '',
  ipCity: '',
  ipIdentity: '',
  industry: '通用',
  experienceIntro: '',
  mainProducts: '',
  audienceTarget: '',
  painPoints: '',
  advantages: '',
  customerFeedback: '',
  toneStyle: '',
  catchphrase: '',
})

/** 从矩阵「编辑」进入时为服务端项目 id；提交时 POST generate-ip-report（body 含 project_id）重新生成报告 */
const editingProjectId = ref<string | number | null>(null)

const isEditingProject = computed(
  () => editingProjectId.value != null && String(editingProjectId.value).trim() !== '',
)

/** 旧版草稿 / 编辑回填：数组年龄段等多字段并入新表单 */
function audienceTextFromLegacy(raw: unknown): string {
  if (typeof raw === 'string' && raw.trim()) return raw.trim()
  if (Array.isArray(raw)) {
    return raw.filter((v): v is string => typeof v === 'string' && !!v.trim()).join('、')
  }
  return ''
}

function applyIpInitPrefillPatch(
  data: Partial<IpInitForm> &
    Record<string, unknown> & {
      name?: string
      project_id?: string | number
      projectId?: string | number
      ip_name?: string
      ip_industry?: string
      ip_identityTag?: string
      ip_experience?: string
      cl_mainProducts?: string
      cl_targetPopulation?: string
      cl_painPoints?: string
      cl_advantages?: string
      cl_feedback?: string
      style_tones?: string
      style_mantra?: string
      persona_settings?: Record<string, unknown>
      ipLocation?: string
      ipConstellation?: string
      ipPersonality?: string
      ipCurrentDoing?: string
      industryUnderstanding?: string
      industryDifferentView?: string
      targetAudience?: unknown
      targetAudiencePain?: string
      ipProfile?: string
    },
) {
  const patch: Record<string, unknown> = { ...data }
  const pid = patch.project_id ?? patch.projectId
  delete patch.project_id
  delete patch.projectId
  if (pid != null && String(pid).trim() !== '') {
    const s = String(pid).trim()
    const n = Number(s)
    editingProjectId.value = /^\d+$/.test(s) && Number.isFinite(n) ? n : s
  }

  const psRaw = patch.persona_settings
  if (psRaw && typeof psRaw === 'object' && !Array.isArray(psRaw)) {
    const ps = psRaw as Record<string, unknown>
    const pick = (k: string) => (ps[k] != null ? String(ps[k]).trim() : '')
    if (!String(patch.ipName ?? '').trim() && pick('ip_name')) patch.ipName = pick('ip_name')
    if (!String(patch.ipAge ?? '').trim() && pick('ip_age')) patch.ipAge = pick('ip_age')
    if (!String(patch.ipCity ?? '').trim() && pick('ip_city')) patch.ipCity = pick('ip_city')
    const indPs = pick('ip_industry')
    if (indPs) patch.industry = indPs
    if (!String(patch.ipIdentity ?? '').trim() && pick('ip_identityTag')) patch.ipIdentity = pick('ip_identityTag')
    if (!String(patch.experienceIntro ?? '').trim() && pick('ip_experience')) patch.experienceIntro = pick('ip_experience')
    if (!String(patch.mainProducts ?? '').trim() && pick('cl_mainProducts')) patch.mainProducts = pick('cl_mainProducts')
    if (!String(patch.audienceTarget ?? '').trim() && pick('cl_targetPopulation')) {
      patch.audienceTarget = pick('cl_targetPopulation')
    }
    if (!String(patch.painPoints ?? '').trim() && pick('cl_painPoints')) patch.painPoints = pick('cl_painPoints')
    if (!String(patch.advantages ?? '').trim() && pick('cl_advantages')) patch.advantages = pick('cl_advantages')
    if (!String(patch.customerFeedback ?? '').trim() && pick('cl_feedback')) patch.customerFeedback = pick('cl_feedback')
    if (!String(patch.toneStyle ?? '').trim() && pick('style_tones')) patch.toneStyle = pick('style_tones')
    if (!String(patch.catchphrase ?? '').trim() && pick('style_mantra')) patch.catchphrase = pick('style_mantra')
  }
  delete patch.persona_settings

  if (!String(patch.ipName ?? '').trim() && patch.ip_name != null && String(patch.ip_name).trim()) {
    patch.ipName = String(patch.ip_name).trim()
  }
  delete patch.ip_name
  if (patch.ip_industry != null && String(patch.ip_industry).trim()) patch.industry = String(patch.ip_industry).trim()
  delete patch.ip_industry
  if (!String(patch.ipIdentity ?? '').trim() && patch.ip_identityTag != null && String(patch.ip_identityTag).trim()) {
    patch.ipIdentity = String(patch.ip_identityTag).trim()
  }
  delete patch.ip_identityTag
  if (!String(patch.experienceIntro ?? '').trim() && patch.ip_experience != null && String(patch.ip_experience).trim()) {
    patch.experienceIntro = String(patch.ip_experience).trim()
  }
  delete patch.ip_experience
  if (!String(patch.mainProducts ?? '').trim() && patch.cl_mainProducts != null && String(patch.cl_mainProducts).trim()) {
    patch.mainProducts = String(patch.cl_mainProducts).trim()
  }
  delete patch.cl_mainProducts
  if (!String(patch.audienceTarget ?? '').trim() && patch.cl_targetPopulation != null && String(patch.cl_targetPopulation).trim()) {
    patch.audienceTarget = String(patch.cl_targetPopulation).trim()
  }
  delete patch.cl_targetPopulation
  if (!String(patch.painPoints ?? '').trim() && patch.cl_painPoints != null && String(patch.cl_painPoints).trim()) {
    patch.painPoints = String(patch.cl_painPoints).trim()
  }
  delete patch.cl_painPoints
  if (!String(patch.advantages ?? '').trim() && patch.cl_advantages != null && String(patch.cl_advantages).trim()) {
    patch.advantages = String(patch.cl_advantages).trim()
  }
  delete patch.cl_advantages
  if (!String(patch.customerFeedback ?? '').trim() && patch.cl_feedback != null && String(patch.cl_feedback).trim()) {
    patch.customerFeedback = String(patch.cl_feedback).trim()
  }
  delete patch.cl_feedback
  if (!String(patch.toneStyle ?? '').trim() && patch.style_tones != null && String(patch.style_tones).trim()) {
    patch.toneStyle = String(patch.style_tones).trim()
  }
  delete patch.style_tones
  if (!String(patch.catchphrase ?? '').trim() && patch.style_mantra != null && String(patch.style_mantra).trim()) {
    patch.catchphrase = String(patch.style_mantra).trim()
  }
  delete patch.style_mantra

  if (typeof patch.name === 'string' && !(String(patch.ipName ?? '').trim())) {
    patch.ipName = patch.name
  }
  delete patch.name

  const legacyCity = patch.ipCity ?? patch.ipLocation
  if (legacyCity != null) patch.ipCity = String(legacyCity).trim()

  if (patch.experienceIntro == null || !String(patch.experienceIntro).trim()) {
    const ex =
      patch.industryUnderstanding ??
      patch.ipProfile ??
      ''
    if (ex != null && String(ex).trim()) patch.experienceIntro = String(ex).trim()
  }
  delete patch.industryUnderstanding
  delete patch.ipProfile
  delete patch.ipLocation
  delete patch.ipConstellation
  delete patch.ipPersonality

  if (patch.mainProducts == null || !String(patch.mainProducts).trim()) {
    const mp = patch.ipCurrentDoing
    if (mp != null && String(mp).trim()) patch.mainProducts = String(mp).trim()
  }
  delete patch.ipCurrentDoing

  if (patch.audienceTarget == null || !String(patch.audienceTarget).trim()) {
    patch.audienceTarget = audienceTextFromLegacy(patch.targetAudience)
  }
  delete patch.targetAudience

  if (patch.painPoints == null || !String(patch.painPoints).trim()) {
    const pp = patch.targetAudiencePain
    if (pp != null && String(pp).trim()) patch.painPoints = String(pp).trim()
  }
  delete patch.targetAudiencePain

  if (patch.advantages == null || !String(patch.advantages).trim()) {
    const adv = patch.industryDifferentView
    if (adv != null && String(adv).trim()) patch.advantages = String(adv).trim()
  }
  delete patch.industryDifferentView

  const allowed: (keyof IpInitForm | 'project_id')[] = [
    'ipName',
    'ipAge',
    'ipCity',
    'ipIdentity',
    'industry',
    'experienceIntro',
    'mainProducts',
    'audienceTarget',
    'painPoints',
    'advantages',
    'customerFeedback',
    'toneStyle',
    'catchphrase',
  ]
  const next: Partial<IpInitForm> = {}
  for (const k of allowed) {
    if (patch[k] !== undefined) {
      ;(next as Record<string, unknown>)[k] = patch[k]
    }
  }
  Object.assign(form, next)
}

const canGoNext = computed(() => {
  if (currentStep.value === 1) return !!form.ipName?.trim()
  if (currentStep.value === 2) {
    return (
      !!form.mainProducts?.trim() &&
      !!form.audienceTarget?.trim() &&
      !!form.painPoints?.trim()
    )
  }
  if (currentStep.value === 3) return !!form.toneStyle?.trim()
  return true
})

function selectToneStyle(value: string) {
  form.toneStyle = form.toneStyle === value ? '' : value
}

const releasePageHud = usePageHudHold()

onMounted(async () => {
  import('./ResultReport.vue')
  editingProjectId.value = null
  const saved = sessionStorage.getItem(FORM_STORAGE_KEY)
  if (saved) {
    try {
      const data = JSON.parse(saved) as Partial<IpInitForm> & { name?: string; project_id?: string | number }
      applyIpInitPrefillPatch(data)
    } catch (_) {}
  }
  const prefill = sessionStorage.getItem(EDIT_PREFILL_KEY)
  if (prefill) {
    try {
      const data = JSON.parse(prefill) as Partial<IpInitForm> & { name?: string; project_id?: string | number }
      applyIpInitPrefillPatch(data)
      sessionStorage.removeItem(EDIT_PREFILL_KEY)
    } catch (_) {}
  }
  try {
    await loadDictOptions()
  } finally {
    releasePageHud()
  }
})

function saveFormToStorage() {
  const blob: Record<string, unknown> = { ...form }
  if (editingProjectId.value != null && String(editingProjectId.value).trim() !== '') {
    blob.project_id = editingProjectId.value
  }
  sessionStorage.setItem(FORM_STORAGE_KEY, JSON.stringify(blob))
}

function prevStep() {
  if (currentStep.value > 1) currentStep.value--
}

function goBack() {
  router.push('/ip-console/hub')
}

function nextStep() {
  if (currentStep.value < 4) {
    if (!canGoNext.value) {
      if (currentStep.value === 1) ElMessage.warning('请填写名称')
      else if (currentStep.value === 2) {
        ElMessage.warning('请填写主要产品/服务、目标人群与目标人群痛点')
      } else if (currentStep.value === 3) ElMessage.warning('请选择语气风格')
      return
    }
    if (currentStep.value === 3) {
      currentStep.value = 4
      onGenerate()
    } else {
      currentStep.value++
    }
  }
}

function generateMockReport() {
  const name = String(form.ipName || '丽姐')
  return {
    ipName: name,
    personaSummary: '该 IP 具有鲜明的职场效率达人特质，兼具理性说服力与亲和力。建议打造「认知升级导师」人设，通过降维输出建立专业信任。',
    coreStrengths: ['实战经验丰富，有真实案例背书', '表达清晰，适合口播与图文', '目标受众明确，变现路径清晰'],
    targetAudience:
      form.audienceTarget.trim()
        ? form.audienceTarget.trim()
        : '25-40 岁职场人、创业者、追求效率提升的知识付费用户',
    contentStrategy: '以「方法论+案例」为主，避免纯技巧堆砌。重点输出认知升级类内容，建立「你懂我」的共鸣感。',
    monetizationPath: '知识付费课程 → 私域咨询 → 社群运营',
    potentialScore: 92,
    priceRange: '¥299 - ¥2999',
    keywords: ['效率提升', '职场进阶', '认知升级', 'AI 工具', '时间管理'],
    platformStrategies: [
      { platform: '抖音', freq: '3次/周', strategy: '口播+干货剪辑，侧重提效反差，吸引精准商业流量' },
      { platform: '小红书', freq: '5次/周', strategy: '精美图文清单，建立高知女性审美护城河' },
      { platform: '视频号', freq: '1次/周', strategy: '深度思考长视频，沉淀私域信任' },
      { platform: '知乎/公众号', freq: '2次/周', strategy: '硬核深度长文，搜索引擎截流高意向用户' },
    ],
    scriptSample: {
      scene: '近景。IP 坐在原木色办公桌前，面前只有一本笔记本，眼神坚定地看向镜头。',
      copy: `很多人的效率低，不是因为不够努力，而是因为在用「勤奋」掩盖「逻辑的懒惰」。我是${name}，今天我们只聊一件事：如何通过数字化工具，把你的 24 小时延长到 48 小时。`,
    },
  }
}

async function onGenerate() {
  if (!form.ipName?.trim()) {
    ElMessage.warning('请至少填写 IP 名称')
    return
  }
  saveFormToStorage()

  loading.value = true
  startLoadingStepRotation()

  try {
    const payload = buildActivateQuestionnairePayload(form)
    const pid = editingProjectId.value
    const isEdit = pid != null && String(pid).trim() !== ''
    sessionStorage.removeItem(RESULT_VIEW_ONLY_KEY)
    const report = (
      isEdit ? await generateIpReportForEdit(pid, payload) : await generateIpReport(payload)
    ) as unknown as Record<string, unknown>
    sessionStorage.setItem(REPORT_STORAGE_KEY, JSON.stringify(report))
    router.push('/ip-console/result')
  } catch (e: unknown) {
    const msg = (e as Error)?.message || '生成报告失败'
    ElMessage.error(msg)
    currentStep.value = 3
  } finally {
    loading.value = false
    stopLoadingStepRotation()
  }
}
</script>

<template>
  <div class="init-page">
    <main class="form-hub">
      <!-- 顶栏固定：返回 + 步骤条并排，不随内容滚动 -->
      <header class="form-hub-header">
        <div class="form-hub-header-back">
          <button
            v-if="!loading"
            type="button"
            class="page-back-btn"
            @click="goBack"
          >
            <el-icon :size="18"><ArrowLeft /></el-icon>
            返回
          </button>
        </div>
        <div class="form-hub-header-stepper">
          <div class="stepper-track-wrap">
          <div class="stepper-track">
            <div class="stepper-line" />
            <div
              class="stepper-line-active"
              :style="{ width: `${stepperLinePercent}%` }"
            />
            <div
              v-for="step in steps"
              :key="step.id"
              class="step-node"
              :class="{ active: currentStep === step.id, done: currentStep > step.id }"
            >
              <el-icon v-if="currentStep > step.id" :size="16" class="step-node-icon"><CircleCheck /></el-icon>
              <span v-else class="step-node-num">{{ step.id }}</span>
              <div
                class="step-node-label"
                :class="{
                  'is-active': currentStep === step.id,
                  'is-done': currentStep > step.id,
                }"
              >
                {{ step.title }}
              </div>
            </div>
          </div>
          </div>
        </div>
        <div class="form-hub-header-spacer" aria-hidden="true" />
      </header>

      <!-- 仅下方可滚动 -->
      <div class="form-hub-scroll no-scrollbar">
        <div class="form-hub-scroll-inner">
      <div class="form-card">
        <Transition name="slide-ip-init" mode="out-in">
          <div :key="currentStep" class="form-card-inner">
            <h2 class="form-card-heading">{{ currentStepMeta.heading }}</h2>
            <p class="form-card-lead">{{ currentStepMeta.lead }}</p>

            <!-- Step 1：IP 个人定位 -->
            <div v-if="currentStep === 1" class="step-fields space-y-8">
              <div class="step1-grid-2">
                <div class="field-block">
                  <label class="field-label">名称 <span class="required">*</span></label>
                  <input
                    v-model="form.ipName"
                    type="text"
                    class="sourcefire-input"
                    placeholder="隔壁老陈 / 丽姐"
                    autocomplete="off"
                  >
                </div>
                <div class="field-block">
                  <label class="field-label">年龄</label>
                  <input
                    v-model="form.ipAge"
                    type="text"
                    class="sourcefire-input"
                    placeholder="36 / 1990 "
                    autocomplete="off"
                  >
                </div>
              </div>
              <div class="step1-grid-2">
                <div class="field-block">
                  <label class="field-label">城市</label>
                  <input
                    v-model="form.ipCity"
                    type="text"
                    class="sourcefire-input"
                    placeholder="北京/朝阳区 河南/新乡市"
                    autocomplete="off"
                  >
                </div>
                <div class="field-block">
                  <label class="field-label">所属行业</label>
                  <select v-model="form.industry" class="sourcefire-input sourcefire-select">
                    <option v-for="opt in industryOptions" :key="opt.value" :value="opt.value">
                      {{ opt.label }}
                    </option>
                  </select>
                </div>
              </div>
              <div class="field-block">
                <label class="field-label">身份标签</label>
                <input
                  v-model="form.ipIdentity"
                  type="text"
                  class="sourcefire-input"
                  placeholder="宝妈，二胎妈妈，前HR，程序员转行，85后北漂10年"
                  autocomplete="off"
                >
              </div>
              <div class="field-block">
                <label class="field-label">经历介绍</label>
                <textarea
                  v-model="form.experienceIntro"
                  class="sourcefire-input sourcefire-textarea"
                  rows="6"
                  placeholder="请涵盖：过往职业、转折点、从业初衷、最大挑战..."
                />
              </div>
            </div>

            <!-- Step 2：IP 商业定位 -->
            <div v-else-if="currentStep === 2" class="step-fields space-y-8">
              <div class="field-block">
                <label class="field-label">主要产品/服务 <span class="required">*</span></label>
                <input
                  v-model="form.mainProducts"
                  type="text"
                  class="sourcefire-input"
                  placeholder="例如：麻将馄饨，手工香皂等"
                  autocomplete="off"
                >
              </div>
              <div class="field-block">
                <label class="field-label">目标人群 <span class="required">*</span></label>
                <textarea
                  v-model="form.audienceTarget"
                  class="sourcefire-input sourcefire-textarea"
                  rows="3"
                  placeholder="例：想变美变瘦的20-40岁女性"
                />
              </div>
              <div class="field-block">
                <label class="field-label">目标人群痛点 <span class="required">*</span></label>
                <textarea
                  v-model="form.painPoints"
                  class="sourcefire-input sourcefire-textarea"
                  rows="4"
                  placeholder="例：没时间做早餐，工作忙没时间健身..."
                />
              </div>
              <div class="field-block">
                <label class="field-label">产品优势</label>
                <textarea
                  v-model="form.advantages"
                  class="sourcefire-input sourcefire-textarea"
                  rows="3"
                  placeholder="描述原材料、工艺或价格优势"
                />
              </div>
              <div class="field-block">
                <label class="field-label">客户反馈</label>
                <textarea
                  v-model="form.customerFeedback"
                  class="sourcefire-input sourcefire-textarea"
                  rows="4"
                  placeholder="例如：孩子每天都盼着吃我的早餐..."
                />
              </div>
            </div>

            <!-- Step 3：风格定位 -->
            <div v-else-if="currentStep === 3" class="step-fields space-y-10">
              <div class="field-block">
                <label class="field-label">语气风格（单选） <span class="required">*</span></label>
                <div class="chip-grid">
                  <button
                    v-for="tone in toneDictOptions"
                    :key="tone.value"
                    type="button"
                    class="selectable-chip"
                    :class="{ selected: form.toneStyle === tone.value }"
                    @click="selectToneStyle(tone.value)"
                  >
                    <el-icon v-if="form.toneStyle === tone.value" :size="16"><Check /></el-icon>
                    {{ tone.label }}
                  </button>
                </div>
              </div>
              <div class="field-block">
                <label class="field-label">个人口头禅（可选）</label>
                <input
                  v-model="form.catchphrase"
                  type="text"
                  class="sourcefire-input"
                  placeholder="例如：加油呀，姐妹们"
                  autocomplete="off"
                >
              </div>
            </div>

            <!-- Step 4：激活大脑（随后进入全屏 loading，图1） -->
            <div v-else-if="currentStep === 4 && !loading" class="step-fields step-activate-new step-activate-final-v2">
              <div class="activate-icon-wrap activate-icon-wrap-solid">
                <div class="activate-icon-inner">
                  <el-icon :size="44" class="activate-icon-pulse"><MagicStick /></el-icon>
                </div>
              </div>
              <h3 class="activate-title-new activate-final-title">准备就绪！</h3>
              <p class="activate-desc-new activate-final-desc">
                所有关键信息已收集完毕，我们将根据您的定位为您生成专属的爆款内容策略。
              </p>
              <div class="activate-progress">
                <div class="activate-progress-fill" />
              </div>
            </div>

            <!-- 操作按钮 -->
            <div v-if="currentStep < 4" class="step-actions">
              <button
                v-if="currentStep > 1"
                type="button"
                class="btn-prev-new"
                @click="prevStep"
              >
                上一步
              </button>
              <button
                type="button"
                class="btn-step-action"
                :disabled="!canGoNext"
                @click="nextStep"
              >
                <template v-if="currentStep < 3">
                  确认并进行下一步
                  <el-icon :size="18"><ArrowRight /></el-icon>
                </template>
                <template v-else>
                  {{ isEditingProject ? '更新AI数字分身' : '激活 AI 数字分身' }}
                  <el-icon :size="18"><MagicStick /></el-icon>
                </template>
              </button>
            </div>
            <div v-else-if="currentStep === 4 && !loading" class="step-actions">
              <button type="button" class="btn-disabled-new" disabled>
                生成中...
              </button>
            </div>
          </div>
        </Transition>
      </div>

        </div>
      </div>
    </main>

    <Transition name="loading-fade">
      <div v-if="loading" class="loading-overlay">
        <div class="loading-engine">
          <div class="engine-core">
            <div class="engine-inner" />
            <div class="engine-ring engine-ring-1" />
            <div class="engine-ring engine-ring-2" />
          </div>
          <div class="engine-glow" />
        </div>
        <Transition name="loading-step" mode="out-in">
          <p :key="loadingStepIndex" class="loading-text">{{ loadingMessage }}</p>
        </Transition>
        <p class="loading-tip">AI 正在深度理解您的 IP 设定，请稍候</p>
      </div>
    </Transition>
  </div>
</template>

<style scoped>
.init-page {
  --ip-init-brand: #ff6b35;
  --ip-init-brand-2: #e85d2a;
  --ip-init-brand-grad: linear-gradient(135deg, #ff6b35 0%, #e85d2a 100%);
  --ip-init-bg: #f8fafc;
  --ip-init-card-shadow: 0 10px 40px -10px rgba(0, 0, 0, 0.05);

  height: 100%;
  min-height: 0;
  max-height: 100%;
  background: var(--ip-init-bg);
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.form-hub {
  flex: 1;
  height: 100%;
  min-height: 0;
  overflow: hidden;
  background: transparent;
  display: flex;
  flex-direction: column;
  position: relative;
}

/* 三列网格：左右等宽，步骤条在视觉水平居中 */
.form-hub-header {
  flex-shrink: 0;
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto minmax(0, 1fr);
  align-items: flex-end;
  gap: 8px;
  padding: 12px 16px 18px;
  background: transparent;
  border-bottom: none;
  z-index: 20;
}

.form-hub-header-back {
  justify-self: start;
  min-width: 0;
}

.form-hub-header-stepper {
  justify-self: center;
  width: min(100vw - 32px, 640px);
  max-width: 100%;
  min-width: 0;
}

.form-hub-header-spacer {
  min-width: 0;
  pointer-events: none;
}

.page-back-btn {
  position: relative;
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  margin-bottom: 10px;
  background: transparent;
  border: none;
  color: #64748b;
  font-size: 14px;
  font-weight: 700;
  cursor: pointer;
  transition: color 0.2s;
  border-radius: 12px;
}

.page-back-btn:hover {
  color: #0f172a;
  background: #f8fafc;
}

.stepper-track-wrap {
  width: 100%;
  display: flex;
  justify-content: center;
  align-items: flex-end;
}

/* Stepper */
.stepper-track {
  width: 100%;
  max-width: 560px;
  margin: 0 auto;
  display: flex;
  justify-content: space-between;
  position: relative;
  margin: 0;
  flex-shrink: 0;
  padding-bottom: 22px;
}

.stepper-line {
  position: absolute;
  top: 16px;
  left: 0;
  right: 0;
  height: 2px;
  background: #f1f5f9;
  z-index: 1;
}

.stepper-line-active {
  position: absolute;
  top: 16px;
  left: 0;
  height: 2px;
  background: var(--ip-init-brand);
  z-index: 2;
  transition: width 0.6s cubic-bezier(0.16, 1, 0.3, 1);
}

.step-node {
  width: 34px;
  height: 34px;
  border-radius: 50%;
  background: #fff;
  border: 2px solid #f1f5f9;
  z-index: 10;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: 0.4s;
  position: relative;
  color: #cbd5e1;
}

.step-node-num {
  font-size: 14px;
  font-weight: 900;
}

.step-node-icon {
  color: #fff;
}

.step-node.active {
  border-color: var(--ip-init-brand);
  color: var(--ip-init-brand);
  transform: scale(1.12);
  box-shadow: 0 0 20px rgba(255, 107, 53, 0.15);
}

.step-node.done {
  background: var(--ip-init-brand);
  border-color: var(--ip-init-brand);
  color: #fff;
}

.step-node-label {
  position: absolute;
  top: 44px;
  left: 50%;
  transform: translateX(-50%);
  white-space: nowrap;
  font-size: 13px;
  font-weight: 800;
  letter-spacing: 0.04em;
  color: #64748b;
}

.step-node-label.is-done {
  color: #475569;
}

.step-node-label.is-active {
  color: var(--ip-init-brand);
  font-size: 14px;
  font-weight: 900;
}

.form-hub-scroll {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  overflow-x: hidden;
  scroll-behavior: smooth;
  -webkit-overflow-scrolling: touch;
}

.form-hub-scroll-inner {
  width: 100%;
  max-width: 840px;
  margin: 0 auto;
  padding: 24px 20px 32px;
  display: flex;
  flex-direction: column;
  align-items: center;
  box-sizing: border-box;
}

.no-scrollbar {
  scrollbar-width: thin;
}

.no-scrollbar::-webkit-scrollbar {
  width: 6px;
}

.no-scrollbar::-webkit-scrollbar-thumb {
  background: #e2e8f0;
  border-radius: 4px;
}

/* 卡片：与步骤条同宽视觉对齐，整体水平居中 */
.form-card {
  width: min(100%, 800px);
  margin-left: auto;
  margin-right: auto;
  max-width: 800px;
  background: #fff;
  border-radius: 40px;
  padding: 48px 56px 40px;
  border: 1.5px solid #f8fafc;
  box-shadow: var(--ip-init-card-shadow);
  position: relative;
  transition: all 0.5s cubic-bezier(0.16, 1, 0.3, 1);
  margin-bottom: 40px;
  box-sizing: border-box;
}

.form-card-inner {
  display: flex;
  flex-direction: column;
  min-height: 0;
}

.form-card-heading {
  font-size: clamp(1.75rem, 4vw, 2.25rem);
  font-weight: 900;
  color: #0f172a;
  letter-spacing: -0.03em;
  line-height: 1.15;
  margin: 0 0 8px;
  min-width: 0;
}

.form-card-lead {
  font-size: 15px;
  font-weight: 500;
  color: #94a3b8;
  line-height: 1.6;
  margin: 0 0 40px;
  max-width: 100%;
}

.space-y-8 > * + * {
  margin-top: 2rem;
}

.space-y-10 > * + * {
  margin-top: 2.5rem;
}

.field-block {
  width: 100%;
}

.field-label {
  display: block;
  font-size: 14px;
  font-weight: 900;
  color: #1e293b;
  margin-bottom: 12px;
  letter-spacing: 0.02em;
}

.field-label-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.char-count {
  font-size: 12px;
  font-weight: 600;
  color: #94a3b8;
}

.required {
  color: #ef4444;
}

.field-hint {
  font-size: 12px;
  color: #94a3b8;
  margin: 10px 0 0;
  line-height: 1.5;
}

.step1-grid-2 {
  display: grid;
  grid-template-columns: 1fr;
  gap: 1.5rem;
  width: 100%;
}

.step1-grid-3 {
  display: grid;
  grid-template-columns: 1fr;
  gap: 1.5rem;
  width: 100%;
}

@media (min-width: 768px) {
  .step1-grid-2 {
    grid-template-columns: 1fr 1fr;
  }

  .step1-grid-3 {
    grid-template-columns: 1fr 1fr 1fr;
  }
}

.step1-textarea-compact {
  min-height: 120px;
  line-height: 1.65;
}

.sourcefire-input {
  width: 100%;
  padding: 18px 24px;
  border-radius: 20px;
  background: #f8fafc;
  border: 1px solid #f1f5f9;
  font-size: 16px;
  font-weight: 600;
  color: #1e293b;
  transition: all 0.3s;
  outline: none;
  box-sizing: border-box;
}

.sourcefire-input:focus {
  background: #fff;
  border-color: var(--ip-init-brand);
  box-shadow: 0 12px 30px -10px rgba(255, 107, 53, 0.15);
}

.sourcefire-textarea {
  resize: vertical;
  min-height: 140px;
  line-height: 1.6;
  font-family: inherit;
}

.sourcefire-select {
  cursor: pointer;
  appearance: none;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='16' height='16' viewBox='0 0 24 24' fill='none' stroke='%2394a3b8' stroke-width='2'%3E%3Cpath d='m6 9 6 6 6-6'/%3E%3C/svg%3E");
  background-repeat: no-repeat;
  background-position: right 20px center;
  padding-right: 48px;
}

.chip-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(160px, 1fr));
  gap: 12px;
}

.selectable-chip {
  padding: 18px 20px;
  border-radius: 20px;
  background: #f8fafc;
  border: 1px solid #f1f5f9;
  cursor: pointer;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
  font-size: 15px;
  font-weight: 700;
  color: #64748b;
  font-family: inherit;
}

.selectable-chip:hover {
  border-color: var(--ip-init-brand);
  background: #fff;
  transform: translateY(-2px);
}

.selectable-chip.selected {
  background: #fff;
  border-color: var(--ip-init-brand);
  color: var(--ip-init-brand);
  box-shadow: 0 10px 25px -8px rgba(255, 107, 53, 0.2);
}

.step-fields {
  flex: 1;
}

.step-activate-new {
  text-align: center;
  padding: 32px 0 16px;
}

.activate-icon-wrap {
  width: 96px;
  height: 96px;
  border-radius: 36px;
  background: #0f172a;
  display: flex;
  align-items: center;
  justify-content: center;
  margin: 0 auto 40px;
  position: relative;
  overflow: hidden;
  box-shadow: 0 25px 50px -12px rgba(15, 23, 42, 0.35);
}

.activate-icon-inner {
  position: relative;
  z-index: 1;
  color: var(--ip-init-brand);
}

.activate-icon-wrap::before {
  content: '';
  position: absolute;
  inset: 0;
  background: linear-gradient(to top right, var(--ip-init-brand), transparent);
  opacity: 0.25;
}

.activate-icon-wrap-solid {
  background: var(--ip-init-brand);
  border-radius: 9999px;
  width: 104px;
  height: 104px;
  box-shadow: 0 25px 50px -12px rgba(255, 107, 53, 0.35);
}

.activate-icon-wrap-solid::before {
  display: none;
}

.activate-icon-wrap-solid .activate-icon-inner {
  color: #fff;
}

.step-activate-final-v2 .activate-final-title {
  margin: 0 0 12px;
}

.step-activate-final-v2 .activate-final-desc {
  margin-bottom: 28px;
}

.activate-icon-pulse {
  animation: ip-init-pulse 1.5s ease-in-out infinite;
}

@keyframes ip-init-pulse {
  0%,
  100% {
    opacity: 1;
    transform: scale(1);
  }
  50% {
    opacity: 0.85;
    transform: scale(1.05);
  }
}

.activate-title-row {
  display: flex;
  flex-direction: row;
  align-items: baseline;
  justify-content: center;
  gap: 14px 20px;
  flex-wrap: wrap;
  margin-bottom: 16px;
  width: 100%;
}

.activate-title-new {
  font-size: 1.75rem;
  font-weight: 900;
  color: #0f172a;
  margin: 0;
  letter-spacing: -0.02em;
}

.activate-title-en {
  font-size: 1.05rem;
  font-weight: 800;
  color: #94a3b8;
  letter-spacing: 0.03em;
}

.activate-desc-new {
  font-size: 15px;
  color: #94a3b8;
  margin: 0 auto 28px;
  max-width: 28rem;
  line-height: 1.65;
  font-weight: 500;
}

.activate-progress {
  width: 256px;
  height: 8px;
  background: #f1f5f9;
  border-radius: 9999px;
  overflow: hidden;
  margin: 0 auto;
}

.activate-progress-fill {
  width: 60%;
  height: 100%;
  background: var(--ip-init-brand);
  border-radius: 9999px;
  animation: progress-pulse 2s ease-in-out infinite;
}

@keyframes progress-pulse {
  0%,
  100% {
    opacity: 1;
  }
  50% {
    opacity: 0.65;
  }
}

.step-actions {
  margin-top: 48px;
  display: flex;
  gap: 16px;
  flex-shrink: 0;
  align-items: stretch;
}

.btn-prev-new {
  padding: 18px 36px;
  background: #f8fafc;
  border: 1px solid #f1f5f9;
  color: #64748b;
  border-radius: 22px;
  font-weight: 700;
  font-size: 15px;
  cursor: pointer;
  transition: all 0.2s;
  font-family: inherit;
}

.btn-prev-new:hover {
  background: #f1f5f9;
  color: #475569;
}

.btn-prev-new:active {
  transform: scale(0.98);
}

.btn-step-action {
  flex: 1;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
  padding: 20px 24px;
  border-radius: 24px;
  background: var(--ip-init-brand-grad);
  color: #fff;
  font-weight: 900;
  font-size: 17px;
  border: none;
  cursor: pointer;
  transition: 0.3s;
  box-shadow: 0 12px 30px -8px rgba(255, 107, 53, 0.35);
  font-family: inherit;
}

.btn-step-action:hover:not(:disabled) {
  transform: translateY(-3px);
  box-shadow: 0 20px 40px -10px rgba(255, 107, 53, 0.45);
}

.btn-step-action:active:not(:disabled) {
  transform: scale(0.97);
}

.btn-step-action:disabled {
  opacity: 0.45;
  cursor: not-allowed;
  transform: none;
  box-shadow: none;
}

.btn-disabled-new {
  flex: 1;
  padding: 20px;
  border-radius: 24px;
  background: #e2e8f0;
  color: #94a3b8;
  font-weight: 700;
  border: none;
  cursor: not-allowed;
  font-family: inherit;
}

/* 步骤切换动画 */
.slide-ip-init-enter-active,
.slide-ip-init-leave-active {
  transition: all 0.4s ease;
}

.slide-ip-init-enter-from {
  opacity: 0;
  transform: translateY(20px);
}

.slide-ip-init-leave-to {
  opacity: 0;
  transform: translateY(-16px);
}

/* Loading overlay（保留原逻辑样式） */
.loading-overlay {
  position: fixed;
  inset: 0;
  z-index: 100;
  background: linear-gradient(135deg, #0f172a 0%, #1e293b 50%, #0f172a 100%);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
}

.loading-engine {
  position: relative;
  width: 140px;
  height: 140px;
  margin-bottom: 40px;
}

.loading-engine .engine-core {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
}

.loading-engine .engine-inner {
  width: 48px;
  height: 48px;
  background: linear-gradient(135deg, #ff6b3d 0%, #ff4500 50%, #ff6b3d 100%);
  border-radius: 50%;
  box-shadow: 0 0 40px rgba(255, 107, 61, 0.8);
  animation: engine-pulse 0.8s ease-in-out infinite;
}

.loading-engine .engine-ring {
  position: absolute;
  top: 50%;
  left: 50%;
  border: 3px solid transparent;
  border-top-color: #ff6b3d;
  border-right-color: rgba(255, 107, 61, 0.3);
  border-radius: 50%;
  transform-origin: center center;
}

.loading-engine .engine-ring-1 {
  width: 80px;
  height: 80px;
  margin: -40px 0 0 -40px;
  border-top-color: #ff6b3d;
  border-right-color: rgba(255, 107, 61, 0.4);
  animation: engine-orbit 1.2s linear infinite;
}

.loading-engine .engine-ring-2 {
  width: 110px;
  height: 110px;
  margin: -55px 0 0 -55px;
  border-top-color: #ff8f6b;
  border-right-color: rgba(255, 107, 61, 0.25);
  animation: engine-orbit 1.6s linear infinite reverse;
}

.loading-engine .engine-glow {
  position: absolute;
  inset: -20px;
  background: radial-gradient(circle, rgba(255, 107, 61, 0.15) 0%, transparent 70%);
  animation: engine-glow-pulse 1.5s ease-in-out infinite;
}

@keyframes engine-orbit {
  from {
    transform: rotate(0deg);
  }
  to {
    transform: rotate(360deg);
  }
}

@keyframes engine-pulse {
  0%,
  100% {
    transform: scale(1);
    box-shadow: 0 0 40px rgba(255, 107, 61, 0.8);
  }
  50% {
    transform: scale(1.1);
    box-shadow: 0 0 60px rgba(255, 107, 61, 1);
  }
}

@keyframes engine-glow-pulse {
  0%,
  100% {
    opacity: 0.6;
  }
  50% {
    opacity: 1;
  }
}

.loading-text {
  font-size: 18px;
  font-weight: 700;
  color: #fff;
  margin: 0;
  min-height: 28px;
}

.loading-tip {
  font-size: 14px;
  color: rgba(255, 255, 255, 0.6);
  margin: 12px 0 0;
  font-weight: 400;
}

.loading-step-enter-active,
.loading-step-leave-active {
  transition: opacity 0.35s ease, transform 0.35s ease;
}

.loading-step-enter-from {
  opacity: 0;
  transform: translateY(8px);
}

.loading-step-leave-to {
  opacity: 0;
  transform: translateY(-8px);
}

.loading-fade-enter-active,
.loading-fade-leave-active {
  transition: opacity 0.4s ease;
}

.loading-fade-enter-from,
.loading-fade-leave-to {
  opacity: 0;
}

@media (max-width: 720px) {
  .form-hub-header {
    display: flex;
    flex-direction: column;
    align-items: stretch;
    padding-bottom: 12px;
  }

  .form-hub-header-spacer {
    display: none;
  }

  .form-hub-header-stepper {
    width: 100%;
    order: 2;
  }

  .form-hub-header-back {
    order: 1;
  }

  .page-back-btn {
    margin-bottom: 0;
  }

  .stepper-track-wrap {
    padding: 12px 0 0;
    justify-content: center;
    overflow-x: auto;
  }

  .stepper-track {
    min-width: min(100%, 520px);
  }
}

@media (max-width: 640px) {
  .form-card {
    padding: 32px 22px 28px;
    border-radius: 28px;
  }

  .step-actions {
    flex-direction: column;
  }

  .btn-prev-new {
    width: 100%;
  }
}
</style>
