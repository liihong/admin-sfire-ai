<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Plus, Search } from 'lucide-vue-next'
import { listProjects } from '@/api/projects'
import { getCoinBalance, getCoinStatistics } from '@/api/coin'
import { useAuth } from '@/composables/useAuth'

interface TestProject {
  id: number | string
  name: string
  category: string
  tone: string
  description: string
  tags: string[]
}

const router = useRouter()
const { getUserInfo } = useAuth()

const loading = ref(true)
const loadError = ref('')
const needsLogin = ref(false)
const keyword = ref('')
const projects = ref<TestProject[]>([])
const companionDays = ref<number | null>(null)
const coinBalance = ref<number | null>(null)

const nickname = computed(() => {
  const info = getUserInfo() as { nickname?: string } | null
  return String(info?.nickname || '').trim()
})

const greeting = computed(() => {
  const hour = new Date().getHours()
  const hello = hour < 12 ? '上午好' : hour < 18 ? '下午好' : '晚上好'
  return nickname.value ? `${hello}，${nickname.value}` : hello
})

const visibleProjects = computed(() => {
  const q = keyword.value.trim().toLowerCase()
  if (!q) return projects.value
  return projects.value.filter((item) =>
    `${item.name} ${item.category} ${item.tone} ${item.description}`.toLowerCase().includes(q),
  )
})

function textOf(value: unknown): string {
  return value == null ? '' : String(value).trim()
}

function firstText(...values: unknown[]): string {
  for (const value of values) {
    const text = textOf(value)
    if (text) return text
  }
  return ''
}

function cleanDescription(raw: string): string {
  return raw
    .replace(/\*\*([^*]+)\*\*/g, '$1')
    .replace(/\*([^*]+)\*/g, '$1')
    .replace(/\s+/g, ' ')
    .trim()
}

function mapProject(raw: Record<string, unknown>): TestProject {
  const persona = (raw.persona_settings as Record<string, unknown>) || {}
  const keywordSource = raw.keywords ?? persona.keywords ?? raw.traits
  const keywords = Array.isArray(keywordSource)
    ? keywordSource.map((item) => textOf(item)).filter(Boolean)
    : []
  const toneSource = persona.style_tones ?? raw.style_tones ?? raw.styleTones ?? persona.tone ?? raw.tone
  const tones = Array.isArray(toneSource)
    ? toneSource.map((item) => textOf(item)).filter(Boolean)
    : textOf(toneSource)
        .split(/[,，、;；|/]+/)
        .map((item) => item.trim())
        .filter(Boolean)
  const description = cleanDescription(
    firstText(
      persona.ip_experience,
      raw.ip_experience,
      raw.introduction,
      persona.introduction,
      raw.slogan,
      '暂无项目简介',
    ),
  )
  return {
    id: (raw.id as number | string) ?? '',
    name: textOf(raw.name) || '未命名',
    category: firstText(raw.industry, raw.category, '通用'),
    tone: tones.join('、'),
    description,
    tags: keywords.slice(0, 3),
  }
}

function readStoredProjects(): TestProject[] {
  try {
    const raw = localStorage.getItem('ip_console_projects')
    const parsed = raw ? (JSON.parse(raw) as Record<string, unknown>[]) : []
    return Array.isArray(parsed) ? parsed.map(mapProject) : []
  } catch {
    return []
  }
}

async function loadProjects() {
  const res = (await listProjects()) as { projects?: unknown[]; list?: unknown[] }
  const rawList = (res?.projects ?? res?.list ?? (Array.isArray(res) ? res : [])) as Record<string, unknown>[]
  projects.value = rawList.map(mapProject)
}

async function loadCoins() {
  try {
    const balance = (await getCoinBalance()) as Record<string, unknown>
    const amount = balance?.balance ?? balance?.remaining ?? balance?.amount
    coinBalance.value = amount == null ? null : Number(amount)
  } catch {
    coinBalance.value = null
  }
  try {
    const stats = (await getCoinStatistics()) as Record<string, unknown>
    const nested = stats?.data && typeof stats.data === 'object' ? (stats.data as Record<string, unknown>) : null
    const days = stats?.withDay ?? stats?.with_day ?? nested?.withDay ?? nested?.with_day
    const parsed = Number(days)
    companionDays.value = days == null || !Number.isFinite(parsed) ? null : Math.max(0, Math.floor(parsed))
  } catch {
    companionDays.value = null
  }
}

function openProject(project: TestProject) {
  sessionStorage.setItem('sf_workspace_hub_entry_loading', '1')
  sessionStorage.removeItem('ip_workspace_agent')
  sessionStorage.removeItem('ip_workspace_new_chat')
  sessionStorage.setItem(
    'ip_workspace_project',
    JSON.stringify({
      id: project.id,
      name: project.name,
      avatarLetter: project.name.slice(0, 1),
      industry: project.category,
      styleTones: project.tone,
      keywords: project.tags,
    }),
  )
  router.push(`/test2/${project.id}`)
}

onMounted(async () => {
  loading.value = true
  loadError.value = ''
  // 没登录时不要打接口：现有请求层会把 401 直接送回登录页，设计预览就看不到了
  if (!localStorage.getItem('sf_token')) {
    needsLogin.value = true
    loading.value = false
    return
  }
  try {
    await Promise.all([loadProjects(), loadCoins()])
  } catch {
    projects.value = readStoredProjects()
    loadError.value = projects.value.length
      ? '线上项目暂时没有刷新，下面是上次打开过的项目。'
      : '项目列表加载失败。'
    ElMessage.error('项目列表加载失败')
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <div class="test-page">
    <section class="shell">
      <header class="top">
        <div class="title">
          <h1>{{ greeting }}</h1>
          <p class="desc">这里用项目矩阵的真实数据。</p>
        </div>
        <div class="top-actions">
          <label class="search">
            <Search :size="16" :stroke-width="1.75" aria-hidden="true" />
            <input v-model="keyword" type="search" placeholder="搜索项目" aria-label="搜索项目" />
          </label>
          <button type="button" class="primary" @click="router.push('/ip-console/init')">
            <Plus :size="16" :stroke-width="1.75" />
            孵化新项目
          </button>
        </div>
      </header>

      <p v-if="needsLogin" class="note">当前浏览器还没有登录，登录后这里会请求项目矩阵的真实数据。</p>
      <p v-else-if="loadError" class="note">{{ loadError }}</p>

      <section class="metrics">
        <article class="metric">
          <span>已陪伴</span>
          <strong>{{ companionDays == null ? '—' : companionDays }}<small v-if="companionDays != null">天</small></strong>
        </article>
        <article class="metric">
          <span>孵化项目</span>
          <strong>{{ projects.length }}<small>个</small></strong>
        </article>
        <article class="metric">
          <span>剩余算力</span>
          <strong>{{ coinBalance == null ? '—' : coinBalance.toLocaleString() }}<small v-if="coinBalance != null">tokens</small></strong>
        </article>
        <button type="button" class="metric link" @click="router.push('/asset-center')">
          <span>资产中心</span>
          <strong class="action">查看使用情况</strong>
        </button>
      </section>

      <div class="section-head">
        <h2>IP 阵列资产</h2>
        <span class="page-name">Test</span>
        <span class="count">{{ visibleProjects.length }} 个项目</span>
      </div>

      <div v-if="loading" class="list">
        <article v-for="n in 3" :key="n" class="project skeleton" />
      </div>

      <div v-else class="list">
        <article v-for="project in visibleProjects" :key="project.id" class="project">
          <div class="project-id">
            <span class="initial">{{ project.name.slice(0, 1) }}</span>
            <div class="name-block">
              <strong>{{ project.name }}</strong>
              <small>{{ project.category }}</small>
            </div>
          </div>
          <div class="project-copy">
            <p class="summary">{{ project.description }}</p>
            <p class="tone">风格调性：{{ project.tone || '—' }}</p>
            <div v-if="project.tags.length" class="keywords">
              <span v-for="tag in project.tags" :key="tag"># {{ tag }}</span>
            </div>
          </div>
          <button type="button" class="enter" @click="openProject(project)">进入排产工作区</button>
        </article>

        <button type="button" class="create" @click="router.push('/ip-console/init')">
          <span class="plus"><Plus :size="16" :stroke-width="1.75" /></span>
          <span class="create-copy">
            <strong>孵化新 IP 项目</strong>
            <small>初始化一个新的项目空间</small>
          </span>
        </button>
      </div>

      <p v-if="!loading && keyword && visibleProjects.length === 0" class="empty">没有匹配的项目</p>
    </section>
  </div>
</template>

<style>
/* Hallmark · shape: app screen · genre: modern-minimal · theme: brand · redesign: full
 * paper: #e6edf2 · accent: #ff6b3d · display: Inter · body: Inter
 * nav: the existing sidebar · signature: the project list · states: loading, empty, error, signed-out
 * axes: light/grotesk-sans/warm · posture: restrained · contrast: pass · v2.0.0 */
/* Hallmark · pre-emit critique: P4 H4 E4 S3 R4 V4 · weakest: S, a project index could be any admin; the row now leads with each project's own description and orange stays on one action */
/* Hallmark · copy: verbatim */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&display=swap');
@import url('./hallmark/tokens.css');
@import url('./hallmark/base.css');
</style>

<style scoped>
.test-page,
.test-page * {
  font-family: var(--font-body) !important;
}

.test-page {
  margin: calc(var(--space-lg) * -1) !important;
  min-height: calc(100% + var(--space-lg));
  padding: var(--space-md);
  background: var(--color-paper);
  color: var(--color-ink);
  font-size: var(--text-sm);
  font-weight: 400;
  line-height: 1.65;
  -webkit-font-smoothing: antialiased;
}

.shell {
  background: var(--color-paper-2);
  border-radius: var(--radius-shell);
  box-shadow: var(--shadow-shell);
  padding: var(--space-lg);
}

.top,
.top-actions,
.section-head,
.project-id,
.name-block,
.keywords,
.create,
.create-copy {
  display: flex;
}

.top {
  align-items: flex-end;
  justify-content: space-between;
  gap: var(--space-lg);
}

.title { min-width: 0; }

h1,
h2,
.name-block strong,
.create strong {
  margin: 0;
  color: var(--color-ink);
  font-weight: var(--display-weight);
  letter-spacing: var(--tracking-display);
  overflow-wrap: break-word;
  min-width: 0;
  text-wrap: balance;
}

h1 {
  font-size: var(--text-display);
  line-height: 1.3;
}

h2 {
  font-size: var(--text-title);
  line-height: 1.4;
}

.desc,
.summary {
  margin: var(--space-xs) 0 0;
  color: var(--color-ink);
  font-size: var(--text-md);
  font-weight: 400;
  line-height: 1.65;
}

.desc { max-width: 42em; }

.page-name,
.count,
.tone,
.note,
.empty,
.name-block small,
.create small,
.keywords span,
.metric > span {
  color: var(--color-muted);
  font-size: var(--text-xs);
  font-weight: 500;
  line-height: 1.4;
}

.top-actions {
  align-items: center;
  gap: var(--space-sm);
}

.search {
  width: 240px;
  height: var(--space-xl);
  display: flex;
  align-items: center;
  gap: var(--space-xs);
  padding: 0 var(--space-md);
  background: var(--color-paper);
  border: var(--rule-hair) solid var(--color-muted);
  border-radius: var(--radius-pill);
  color: var(--color-muted);
}

.search:focus-within {
  outline: 2px solid var(--color-focus);
  outline-offset: 2px;
}

.search input {
  width: 100%;
  border: 0;
  outline: none;
  background: transparent;
  color: var(--color-ink);
  font: inherit;
}

.search input::placeholder { color: var(--color-muted); }

.primary,
.enter,
.create,
.metric.link {
  border: var(--rule-hair) solid var(--color-muted);
  cursor: pointer;
  font: inherit;
  background: var(--color-paper-2);
  color: var(--color-ink);
}

.primary,
.enter,
.create {
  height: var(--space-xl);
  white-space: nowrap;
  transition: background-color var(--dur-micro) var(--ease-out), color var(--dur-micro) var(--ease-out);
}

.primary {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: var(--space-xs);
  padding: 0 var(--space-md);
  border-color: var(--color-accent);
  border-radius: var(--radius-pill);
  background: var(--color-accent);
  color: var(--color-accent-ink);
  font-size: var(--text-sm);
  font-weight: 500;
}

.primary:hover,
.primary:active {
  background: var(--color-accent-hover);
  color: var(--color-accent-ink);
}

.note,
.empty { margin-top: var(--space-md); }

.metrics {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: var(--space-xs);
  margin-top: var(--space-lg);
}

.metric {
  min-width: 0;
  min-height: var(--space-xl);
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  justify-content: center;
  gap: var(--space-2xs);
  padding: var(--space-sm) var(--space-md);
  background: var(--color-paper);
  border-radius: var(--radius-control);
  text-align: left;
}

.metric strong {
  display: flex;
  align-items: baseline;
  gap: var(--space-2xs);
  color: var(--color-ink);
  font-size: var(--text-xl);
  font-weight: var(--display-weight);
  line-height: 1.2;
  font-variant-numeric: tabular-nums;
}

.metric small,
.metric .action {
  color: var(--color-muted);
  font-size: var(--text-xs);
  font-weight: 500;
}

.metric.link:hover,
.enter:hover,
.create:hover {
  background: var(--color-paper-3);
}

.section-head {
  align-items: baseline;
  gap: var(--space-sm);
  margin-top: var(--space-lg);
}

.list { margin-top: var(--space-sm); }

.project {
  display: grid;
  grid-template-columns: minmax(160px, 220px) minmax(0, 1fr) auto;
  gap: var(--space-md);
  align-items: center;
  padding: var(--space-md) 0;
  border-top: var(--rule-hair) solid var(--color-rule);
}

.project-id { align-items: center; gap: var(--space-sm); min-width: 0; }

.initial,
.plus {
  width: 36px;
  height: 36px;
  display: grid;
  place-items: center;
  flex: none;
  border-radius: var(--radius-control);
  background: var(--color-paper);
  color: var(--color-muted);
  font-size: var(--text-sm);
  font-weight: 600;
}

.name-block { min-width: 0; flex-direction: column; gap: var(--space-3xs); }

.name-block strong {
  overflow: hidden;
  font-size: var(--text-md);
  font-weight: 500;
  line-height: 1.4;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.project-copy { min-width: 0; }

.summary {
  margin: 0;
  display: -webkit-box;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.tone { margin: var(--space-2xs) 0 0; }

.keywords { flex-wrap: wrap; gap: var(--space-xs); margin-top: var(--space-xs); }

.keywords span {
  padding: var(--space-2xs) var(--space-xs);
  border-radius: var(--radius-control);
  background: var(--color-paper);
}

.enter {
  padding: 0 var(--space-md);
  border-radius: var(--radius-pill);
  font-size: var(--text-sm);
  font-weight: 500;
}

.create {
  width: 100%;
  align-items: center;
  gap: var(--space-sm);
  margin-top: var(--space-sm);
  padding: 0 var(--space-md);
  border-radius: var(--radius-control);
  text-align: left;
}

.create-copy { flex-direction: column; align-items: flex-start; gap: var(--space-3xs); }

.create strong {
  font-size: var(--text-md);
  font-weight: 500;
  line-height: 1.4;
}

.skeleton { min-height: var(--space-2xl); }

.skeleton::before,
.skeleton::after {
  content: '';
  display: block;
  height: var(--space-md);
  border-radius: var(--radius-control);
  background: var(--color-paper);
  animation: test-pulse 1.2s var(--ease-in-out) infinite;
}

.skeleton::before { width: 46%; margin-bottom: var(--space-sm); }

@keyframes test-pulse {
  50% { opacity: 0.55; }
}

@media (max-width: 1100px) {
  .metrics { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .project { grid-template-columns: minmax(0, 1fr); }
}

@media (max-width: 767px) {
  .test-page {
    margin: calc(var(--space-md) * -1) !important;
    padding: var(--space-md);
  }
  .shell { padding: var(--space-md); }
  .top { flex-direction: column; align-items: stretch; }
  .top-actions,
  .search { width: 100%; }
  .metrics { grid-template-columns: minmax(0, 1fr); }
  h1 { font-size: var(--text-display-s); }
  .metric strong { font-size: var(--text-lg); }
}

@media (prefers-reduced-motion: reduce) {
  .primary,
  .enter,
  .create,
  .skeleton::before,
  .skeleton::after {
    transition: none;
    animation: none;
  }
}
</style>
