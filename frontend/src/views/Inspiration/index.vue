<script setup lang="ts">
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import { usePageHudHold } from '@/composables/usePageHud'
import { useRouter } from 'vue-router'
import { User, Calendar, ArrowLeft, ArrowRight } from '@element-plus/icons-vue'
import { getArticles } from '@/api/articles'
import { getDictItems, parseDictItemsToOptions } from '@/api/dict'

type NewsItem = {
  id: number | string
  category: string
  title: string
  author: string
  date: string
  summary: string
  tags: string[]
  image: string
}

const router = useRouter()

/** 思维中枢分类 Tab：GET /api/v1/client/dict/items?dict_id=4&enabled_only=true */
const INSPIRATION_CATEGORY_DICT_ID = 4
const CATEGORY_ALL_VALUE = ''

type CategoryTab = { label: string; value: string }

/** 分类 Tab 仅使用字典接口数据，加载完成前不渲染占位项 */
const categoryTabs = ref<CategoryTab[]>([])
const categoryTabsLoading = ref(true)
/** 当前筛选值；空字符串表示「全部」，与文章列表 category 参数对应（取字典条目 value） */
const activeCategoryValue = ref(CATEGORY_ALL_VALUE)
const currentPage = ref(1)
const itemsPerPage = 10

const newsList = ref<NewsItem[]>([])
const listLoading = ref(false)
/** 接口返回的总条数；无 total 时用当前页长度推算 */
const totalItems = ref(0)

type HotArticle = {
  id: number | string
  title: string
  category: string
  viewCount: number
  image: string
}

const hotList = ref<HotArticle[]>([])
const hotLoading = ref(false)
const hotError = ref('')

function formatDateZh(val: unknown): string {
  if (val == null || val === '') return '—'
  const d =
    typeof val === 'number' || typeof val === 'string' ? new Date(val) : (val as Date)
  if (Number.isNaN(d.getTime())) return '—'
  return d.toLocaleDateString('zh-CN', {
    year: 'numeric',
    month: 'long',
    day: 'numeric',
  })
}

function stripHtml(s: string): string {
  return s.replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ').trim()
}

/** 优先用封面字段；没有封面时，取正文里第一张可访问的图片 */
function articleCover(raw: Record<string, unknown>): string {
  const direct = String(
    raw.cover_image ?? raw.coverImage ?? raw.img ?? raw.image ?? raw.cover ?? '',
  ).trim()
  if (direct) return direct
  const html = String(raw.content ?? '')
  const match = html.match(/<img[^>]+src=["']([^"']+)["']/i)
  const src = (match?.[1] ?? '').trim()
  if (/^https?:\/\//i.test(src) && !src.includes('你的服务器域名')) return src
  return ''
}

function mapRawToNewsItem(raw: Record<string, unknown>, index: number): NewsItem {
  const id = raw.id ?? raw.articleId ?? index
  const rawTags = raw.tags ?? raw.tagList ?? []
  const tags = Array.isArray(rawTags)
    ? rawTags.map((t) => String(t).trim()).filter(Boolean)
    : []
  /** 列表角标展示分类名称；后台将返回 category_name，暂无则退回 category（如 04） */
  const catRaw = String(
    raw.category_name ?? raw.categoryName ?? raw.category ?? raw.tag ?? raw.tagName ?? '',
  ).trim()
  const summaryRaw = String(
    raw.summary ?? raw.description ?? raw.desc ?? raw.content ?? '',
  )
  const summary = stripHtml(summaryRaw)
  const displaySummary =
    summary.length > 160 ? `${summary.slice(0, 160)}…` : summary || '—'
  const img = String(
    raw.cover_image ?? raw.coverImage ?? raw.img ?? raw.image ?? raw.cover ?? raw.cover_image ?? '',
  ).trim()
  return {
    id: typeof id === 'number' || typeof id === 'string' ? id : index,
    category: catRaw || '—',
    title: String(raw.title ?? raw.name ?? '—'),
    author: String(raw.author ?? '').trim() || '—',
    date: formatDateZh(
      raw.updated_at ?? raw.updatedAt ?? raw.publish_time ?? raw.publishTime ?? raw.createdAt ?? raw.created_at,
    ),
    summary: displaySummary,
    tags: tags.length ? tags : [],
    image: img,
  }
}

function pickPositiveInt(...vals: unknown[]): number | null {
  for (const v of vals) {
    if (v == null || v === '') continue
    const n = Number(v)
    if (Number.isFinite(n) && n > 0) return Math.floor(n)
  }
  return null
}

function applyTotalFromResponse(
  res: Record<string, unknown>,
  listLen: number,
  page: number,
  pageSize: number,
) {
  const nested = res.pagination ?? res.page
  const nestedObj =
    nested && typeof nested === 'object' ? (nested as Record<string, unknown>) : null

  const totalFromApi = pickPositiveInt(
    res.total,
    res.totalCount,
    res.totalSize,
    res.totalElements,
    res.count,
    res.recordCount,
    res.recordsTotal,
    nestedObj?.total,
    nestedObj?.totalCount,
  )

  if (totalFromApi != null) {
    totalItems.value = totalFromApi
    return
  }

  /** 仅返回总页数时，用页数推算条数（近似） */
  const pagesFromApi = pickPositiveInt(res.pages, res.totalPages, res.pageTotal, nestedObj?.pages)
  if (pagesFromApi != null && pagesFromApi > 1) {
    totalItems.value = pagesFromApi * pageSize
    return
  }

  /**
   * 接口未给 total 或 total 为 0 但仍有数据时：用本页条数推断。
   * 注意：此前把 total===0 当真会导致整页数据被当成「仅 1 页」而不出分页按钮。
   */
  if (listLen < pageSize) {
    totalItems.value = (page - 1) * pageSize + listLen
  } else {
    totalItems.value = page * pageSize + 1
  }
}

async function loadArticles() {
  listLoading.value = true
  try {
    /** 「全部」：不带 category；其它 Tab：category = 字典 value（如 01） */
    const res = (await getArticles({
      pageNum: currentPage.value,
      pageSize: itemsPerPage,
      ...(activeCategoryValue.value === CATEGORY_ALL_VALUE
        ? {}
        : { category: activeCategoryValue.value.trim() }),
    })) as unknown
    const data = (res as Record<string, unknown>) ?? {}
    const rawList = (data.list ?? data.records ?? data.rows ?? data.data ?? res) as unknown
    const arr = Array.isArray(rawList) ? rawList : []
    newsList.value = arr.map((item, i) =>
      mapRawToNewsItem((item as Record<string, unknown>) ?? {}, i),
    )
    applyTotalFromResponse(data, arr.length, currentPage.value, itemsPerPage)
  } catch {
    newsList.value = []
    totalItems.value = 0
  } finally {
    listLoading.value = false
    markFirstScreenPart()
  }
}

/** 最热文章单独请求，不跟左侧分类和分页绑在一起 */
async function loadHotArticles() {
  hotLoading.value = true
  hotError.value = ''
  try {
    const res = (await getArticles({
      tab: 'hot',
      pageNum: 1,
      pageSize: 100,
    })) as unknown
    const data = (res as Record<string, unknown>) ?? {}
    const rawList = (data.list ?? data.records ?? data.rows ?? data.data ?? res) as unknown
    const arr = Array.isArray(rawList) ? rawList : []
    hotList.value = arr.map((item, index) => {
      const raw = (item as Record<string, unknown>) ?? {}
      const id = raw.id ?? raw.articleId ?? index
      const category = String(raw.category_name ?? raw.categoryName ?? raw.category ?? '').trim()
      const views = Number(raw.view_count ?? raw.viewCount ?? raw.views ?? 0)
      const image = articleCover(raw)
      return {
        id: typeof id === 'number' || typeof id === 'string' ? id : index,
        title: String(raw.title ?? raw.name ?? '—'),
        category: category || '—',
        viewCount: Number.isFinite(views) ? views : 0,
        image,
      }
    }).sort((a, b) => b.viewCount - a.viewCount).slice(0, 8)
  } catch {
    hotList.value = []
    hotError.value = '最热文章加载失败'
  } finally {
    hotLoading.value = false
  }
}

const totalPages = computed(() => Math.max(1, Math.ceil(totalItems.value / itemsPerPage) || 1))

watch(activeCategoryValue, () => {
  currentPage.value = 1
}, { flush: 'sync' })

watch([activeCategoryValue, currentPage], () => {
  loadArticles()
}, { immediate: true })

function tabsFromDictResponse(raw: unknown): CategoryTab[] {
  const opts = parseDictItemsToOptions(raw)
  const rows: CategoryTab[] = []
  for (const o of opts) {
    const label = String(o.label || o.value || '').trim()
    const value = String(o.value || o.label || '').trim()
    if (!label && !value) continue
    rows.push({ label: label || value, value: value || label })
  }
  return rows.filter((t) => t.value !== CATEGORY_ALL_VALUE)
}

async function loadCategoryTabs() {
  categoryTabsLoading.value = true
  try {
    const raw = await getDictItems(INSPIRATION_CATEGORY_DICT_ID, { enabled_only: true })
    const fromDict = tabsFromDictResponse(raw as unknown)
    categoryTabs.value = [
      { label: '全部', value: CATEGORY_ALL_VALUE },
      ...fromDict,
    ]
  } catch {
    categoryTabs.value = [{ label: '全部', value: CATEGORY_ALL_VALUE }]
  } finally {
    categoryTabsLoading.value = false
  }
}

const releasePageHud = usePageHudHold()
let firstScreenPending = 3

function markFirstScreenPart() {
  firstScreenPending -= 1
  if (firstScreenPending <= 0) releasePageHud()
}

onMounted(() => {
  void loadCategoryTabs().finally(markFirstScreenPart)
  void loadHotArticles().finally(markFirstScreenPart)
})

watch(totalPages, (tp) => {
  if (currentPage.value > tp) currentPage.value = Math.max(1, tp)
})

/** 底部话题标签：按文案哈希分配浅色底+深色字，同一标签颜色稳定 */
const FOOTER_TAG_STYLES = [
  { bg: '#fff7ed', color: '#c2410c', border: '#fed7aa' },
  { bg: '#eff6ff', color: '#1d4ed8', border: '#bfdbfe' },
  { bg: '#ecfdf5', color: '#047857', border: '#a7f3d0' },
  { bg: '#faf5ff', color: '#7c3aed', border: '#e9d5ff' },
  { bg: '#fef3c7', color: '#b45309', border: '#fcd34d' },
  { bg: '#fce7f3', color: '#be185d', border: '#f9a8d4' },
  { bg: '#e0f2fe', color: '#0369a1', border: '#7dd3fc' },
  { bg: '#fff1f2', color: '#be123c', border: '#fecdd3' },
] as const

function footerTagStyle(tag: string, index: number): Record<string, string> {
  const s = String(tag)
  let h = 0
  for (let i = 0; i < s.length; i++) h = (h << 5) - h + s.charCodeAt(i)
  const idx = Math.abs(h + index * 31) % FOOTER_TAG_STYLES.length
  const p = FOOTER_TAG_STYLES[idx]!
  return {
    background: p.bg,
    color: p.color,
    borderColor: p.border,
  }
}

function goToDetail(item: { id: number | string }) {
  const id = encodeURIComponent(String(item.id))
  router.push(`/inspiration/${id}`)
}

/** 列表区滚动条：默认隐藏，滚动时显示，静止后收起 */
const inspScrollActive = ref(false)
let inspScrollHideTimer: ReturnType<typeof setTimeout> | null = null

function onInspScrollAreaScroll() {
  inspScrollActive.value = true
  if (inspScrollHideTimer != null) clearTimeout(inspScrollHideTimer)
  inspScrollHideTimer = setTimeout(() => {
    inspScrollActive.value = false
    inspScrollHideTimer = null
  }, 900)
}

onUnmounted(() => {
  if (inspScrollHideTimer != null) clearTimeout(inspScrollHideTimer)
})

</script>

<template>
  <div class="inspiration-page">
    <header class="insp-header">
      <div class="header-area">
        <div class="header-flex">
          <div class="title-section">
            <h1 class="page-title">思维中枢</h1>
            <div class="badge-group">
              <span class="tag-pill">THINKING HUB</span>
            </div>
          </div>
          <div class="v-divider" role="presentation" />
          <div class="description-box">
            <span class="page-desc-line">
              即便在这个充满算力的时代，最动人的力量依然来自人。
            </span>
            <span class="page-desc-line">
              用人文主义标准加 AI 创造出最优质的内容。
            </span>
          </div>
        </div>
      </div>
      <div class="insp-category-tabs" :class="{ 'insp-category-tabs--loading': categoryTabsLoading }">
        <template v-if="categoryTabsLoading">
          <span class="insp-category-tabs-hint">分类加载中…</span>
        </template>
        <template v-else>
          <button
            v-for="(tab, ti) in categoryTabs"
            :key="tab.value === CATEGORY_ALL_VALUE ? 'all' : `d-${ti}-${tab.value}`"
            type="button"
            class="insp-tab-item"
            :class="{ active: activeCategoryValue === tab.value }"
            @click="activeCategoryValue = tab.value"
          >
            {{ tab.label }}
          </button>
        </template>
      </div>
    </header>

    <div class="insp-body">
    <div
      class="insp-scroll-area"
      :class="{ 'insp-scroll-area--scrolling': inspScrollActive }"
      v-loading="listLoading"
      element-loading-background="rgba(255, 255, 255, 0.75)"
      @scroll.passive="onInspScrollAreaScroll"
    >
      <div v-if="!listLoading && newsList.length === 0" class="insp-empty">
        暂无文章
      </div>
      <div class="insp-news-list">
        <div
          v-for="(item, index) in newsList"
          :key="item.id"
          class="insp-news-card"
          role="button"
          tabindex="0"
          @click="goToDetail(item)"
          @keydown.enter.prevent="goToDetail(item)"
        >
          <div class="insp-card-index">
            {{ String((currentPage - 1) * itemsPerPage + index + 1).padStart(2, '0') }}
          </div>
          <div class="insp-card-main">
            <div class="insp-card-meta">
              <span class="insp-card-tag">{{ item.category }}</span>
              <div class="insp-meta-info insp-meta-info--creator">
                <el-icon :size="15"><User /></el-icon>
                <span>{{ item.author }}</span>
              </div>
              <div class="insp-meta-info">
                <el-icon :size="14"><Calendar /></el-icon>
                {{ item.date }}
              </div>
            </div>
            <h2 class="insp-card-title">{{ item.title }}</h2>
            <p class="insp-card-summary">{{ item.summary }}</p>
            <div class="insp-card-footer-tags">
              <span
                v-for="(tag, ti) in item.tags"
                :key="`${item.id}-${tag}-${ti}`"
                class="insp-footer-tag"
                :style="footerTagStyle(tag, ti)"
              ># {{ tag }}</span>
            </div>
          </div>
          <div
            class="insp-card-image"
            :class="{ 'insp-card-image--empty': !item.image }"
          >
            <img v-if="item.image" :src="item.image" alt="" loading="lazy" />
          </div>
        </div>
      </div>

      <div v-if="totalPages > 1" class="insp-pagination">
        <button
          type="button"
          class="insp-page-btn"
          :disabled="currentPage === 1"
          @click="currentPage--"
        >
          <el-icon :size="18"><ArrowLeft /></el-icon>
        </button>
        <button
          v-for="p in totalPages"
          :key="p"
          type="button"
          class="insp-page-btn"
          :class="{ active: currentPage === p }"
          @click="currentPage = p"
        >
          {{ p }}
        </button>
        <button
          type="button"
          class="insp-page-btn"
          :disabled="currentPage === totalPages"
          @click="currentPage++"
        >
          <el-icon :size="18"><ArrowRight /></el-icon>
        </button>
      </div>
    </div>

    <aside class="insp-hot" aria-label="最热文章">
      <h2 class="insp-hot-title">最热文章</h2>
      <p v-if="hotLoading" class="insp-hot-state">加载中…</p>
      <p v-else-if="hotError" class="insp-hot-state">{{ hotError }}</p>
      <p v-else-if="hotList.length === 0" class="insp-hot-state">暂无最热文章</p>
      <ol v-else class="insp-hot-list">
        <li v-for="(item, index) in hotList" :key="item.id">
          <button type="button" class="insp-hot-item" @click="goToDetail(item)">
            <span class="insp-hot-rank">{{ String(index + 1).padStart(2, '0') }}</span>
            <span class="insp-hot-thumb" :class="{ 'insp-hot-thumb--empty': !item.image }">
              <img v-if="item.image" :src="item.image" alt="" loading="lazy" />
            </span>
            <span class="insp-hot-copy">
              <span class="insp-hot-name">{{ item.title }}</span>
              <span class="insp-hot-meta">{{ item.category }} · {{ item.viewCount }} 次阅读</span>
            </span>
          </button>
        </li>
      </ol>
    </aside>
    </div>
  </div>
</template>

<style scoped>
/* scoped 下 :root 不会挂到 html，变量会失效；写在页面根节点上才能被整页继承 */
.inspiration-page {
  --insp-primary: #ff6b3d;
  --insp-bg: #ffffff;
  --insp-text-main: #1e293b;
  --insp-text-muted: #94a3b8;
  --insp-border: #eef2f6;
  max-width: none;
  margin: 0;
  width: 100%;
  box-sizing: border-box;
  /* padding: 24px 40px 0; */
  height: calc(100vh - 48px);
  max-height: calc(100vh - 48px);
  display: flex;
  flex-direction: column;
  overflow: hidden;
  background: var(--insp-bg);
  color: var(--insp-text-main);
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
  -webkit-font-smoothing: antialiased;
}

@media (max-width: 1024px) {
  .inspiration-page {
    padding: 0;
    height: calc(100vh - 32px);
    max-height: calc(100vh - 32px);
  }
}

/* 顶栏固定在上，仅 insp-scroll-area 滚动 */
.insp-header {
  flex-shrink: 0;
  width: 100%;
  background: #ffffff;
}

[data-theme='dark'] .insp-header {
  background: #12141a;
}

/* 页头：与资产中心 / 项目矩阵统一 */
.header-area {
  background: transparent;
  padding-bottom: 30px;
  box-sizing: border-box;
  margin-bottom: 0;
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

.insp-category-tabs {
  display: flex;
  flex-wrap: wrap;
  gap: 24px 40px;
  border-bottom: 1px solid var(--insp-border);
  align-items: flex-end;
}

.insp-category-tabs--loading {
  min-height: 52px;
  align-items: center;
}

.insp-category-tabs-hint {
  font-size: 14px;
  font-weight: 600;
  color: var(--insp-text-muted);
  padding: 16px 0;
}

[data-theme='dark'] .insp-category-tabs-hint {
  color: #94a3b8;
}

.insp-tab-item {
  appearance: none;
  -webkit-appearance: none;
  background: transparent;
  border: none;
  margin: 0;
  padding: 16px 0;
  font: inherit;
  font-size: 15px;
  font-weight: 800;
  /* 未选中也要能看清，避免过浅灰 */
  color: #64748b;
  cursor: pointer;
  position: relative;
  outline: none;
  box-shadow: none;
  -webkit-tap-highlight-color: transparent;
}

/* 去掉浏览器默认的蓝色聚焦框（鼠标点击后仍保留 focus 时） */
.insp-tab-item:focus {
  outline: none;
  box-shadow: none;
}

/* 仅键盘聚焦时显示品牌色描边，避免蓝框 */
.insp-tab-item:focus-visible {
  outline: 2px solid rgba(255, 107, 61, 0.55);
  outline-offset: 4px;
  border-radius: 6px;
}

.insp-tab-item:hover {
  color: #64748b;
}

.insp-tab-item.active {
  color: var(--insp-primary);
}

.insp-tab-item.active::after {
  content: '';
  position: absolute;
  bottom: -1px;
  left: 0;
  width: 100%;
  height: 4px;
  background: var(--insp-primary);
  border-radius: 999px;
}

.insp-tab-item.active:focus-visible {
  outline-color: rgba(255, 107, 61, 0.75);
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

.insp-empty {
  max-width: 1100px;
  padding: 48px 24px;
  text-align: center;
  font-size: 15px;
  font-weight: 600;
  color: var(--insp-text-muted);
}

.insp-body {
  flex: 1;
  min-height: 0;
  display: grid;
  grid-template-columns: minmax(0, 1fr) 340px;
  gap: 28px;
  align-items: stretch;
}

.insp-scroll-area {
  min-width: 0;
  min-height: 0;
  overflow-y: auto;
  padding: 32px 0px;
  scroll-behavior: smooth;
  scrollbar-width: none;
  -ms-overflow-style: none;
}

.insp-scroll-area::-webkit-scrollbar {
  width: 0;
  height: 0;
}

.insp-scroll-area.insp-scroll-area--scrolling {
  scrollbar-width: thin;
  scrollbar-color: #e2e8f0 transparent;
}

.insp-scroll-area.insp-scroll-area--scrolling::-webkit-scrollbar {
  width: 6px;
}

.insp-scroll-area.insp-scroll-area--scrolling::-webkit-scrollbar-thumb {
  background: #e2e8f0;
  border-radius: 10px;
}

[data-theme='dark'] .insp-scroll-area.insp-scroll-area--scrolling {
  scrollbar-color: rgba(148, 163, 184, 0.45) transparent;
}

[data-theme='dark'] .insp-scroll-area.insp-scroll-area--scrolling::-webkit-scrollbar-thumb {
  background: rgba(148, 163, 184, 0.45);
}

.insp-news-list {
  display: flex;
  flex-direction: column;
  gap: 24px;
}

.insp-hot {
  align-self: start;
  min-width: 0;
  margin-top: 24px;
  padding: 16px 14px 8px;
  border: 1px solid #e8eef4;
  border-radius: 20px;
  background: #f8fafc;
}

.insp-hot-title {
  margin: 0 0 16px;
  font-size: 16px;
  font-weight: 600;
  letter-spacing: 0;
  color: #1e293b;
}

[data-theme='dark'] .insp-hot {
  background: #1a1f28;
  border-color: rgba(255, 255, 255, 0.08);
}

[data-theme='dark'] .insp-hot-title {
  color: #f1f5f9;
}

.insp-hot-state {
  margin: 0;
  font-size: 13px;
  color: #64748b;
}

.insp-hot-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.insp-hot-item {
  width: 100%;
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 4px;
  border: none;
  border-radius: 12px;
  background: transparent;
  text-align: left;
  cursor: pointer;
}

.insp-hot-item:hover {
  background: rgba(255, 255, 255, 0.72);
}

.insp-hot-thumb {
  flex-shrink: 0;
  width: 64px;
  height: 44px;
  border-radius: 8px;
  overflow: hidden;
  background: #fff;
}

.insp-hot-thumb--empty {
  background: linear-gradient(135deg, #eef2f6 0%, #e2e8f0 100%);
  border: 1px solid #e8eef4;
  box-sizing: border-box;
}

.insp-hot-thumb img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}

.insp-hot-rank {
  flex-shrink: 0;
  width: 28px;
  font-size: 16px;
  font-weight: 700;
  font-style: italic;
  line-height: 1.4;
  color: rgba(30, 41, 59, 0.28);
}

.insp-hot-list li:nth-child(-n+3) .insp-hot-rank {
  color: #ff6b3d;
}

.insp-hot-copy {
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.insp-hot-name {
  font-size: 14px;
  font-weight: 600;
  line-height: 1.45;
  color: #1e293b;
}

.insp-hot-meta {
  font-size: 12px;
  color: #64748b;
}

[data-theme='dark'] .insp-hot-item:hover {
  background: rgba(255, 255, 255, 0.06);
}

[data-theme='dark'] .insp-hot-thumb {
  background: #12141a;
}

[data-theme='dark'] .insp-hot-thumb--empty {
  background: linear-gradient(135deg, rgba(255, 255, 255, 0.08) 0%, rgba(255, 255, 255, 0.03) 100%);
  border-color: rgba(255, 255, 255, 0.08);
}

[data-theme='dark'] .insp-hot-name {
  color: #f1f5f9;
}

[data-theme='dark'] .insp-hot-meta,
[data-theme='dark'] .insp-hot-state {
  color: #94a3b8;
}

@media (max-width: 1100px) {
  .insp-body {
    grid-template-columns: minmax(0, 1fr);
    grid-template-rows: minmax(0, 1fr) auto;
  }

  .insp-hot {
    max-height: 360px;
    margin-top: 0;
    overflow: auto;
  }
}

.insp-news-card {
  background: #fff;
  border-radius: 28px;
  padding: 28px;
  display: flex;
  gap: 32px;
  border: 1px solid transparent;
  transition: all 0.4s cubic-bezier(0.16, 1, 0.3, 1);
  box-shadow: 0 4px 20px -4px rgba(0, 0, 0, 0.03);
  cursor: pointer;
}

.insp-news-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 20px 40px -12px rgba(0, 0, 0, 0.08);
  border-color: #e2e8f0;
}

.insp-card-index {
  font-size: 36px;
  font-weight: 900;
  /* 背景装饰序号：比 #f1f5f9 更易辨认，仍弱于正文 */
  color: rgba(30, 41, 59, 0.22);
  font-style: italic;
  min-width: 32px;
  line-height: 1.2;
}

.insp-card-main {
  flex: 1;
  min-width: 0;
}

.insp-card-meta {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 12px 16px;
  margin-bottom: 12px;
}

/* 全部分类统一为品牌橙底白字 */
.insp-card-tag {
  background: var(--insp-primary);
  color: #fff;
  font-size: 11px;
  font-weight: 800;
  padding: 4px 10px;
  border-radius: 8px;
}

.insp-meta-info {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  font-weight: 600;
  color: #64748b;
}

.insp-meta-info--creator {
  gap: 8px;
  color: #6b7c93;
  font-weight: 600;
}

.insp-meta-info--creator .el-icon {
  color: inherit;
}

.insp-card-title {
  font-size: 19px;
  font-weight: 800;
  margin: 0 0 12px;
  color: var(--insp-text-main);
  line-height: 1.35;
}

.insp-card-summary {
  font-size: 14px;
  color: #64748b;
  line-height: 1.7;
  margin: 0 0 20px;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.insp-card-footer-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.insp-footer-tag {
  font-size: 11px;
  font-weight: 700;
  padding: 5px 12px;
  border-radius: 30px;
  border: 1px solid transparent;
  /* 背景/字色由 footerTagStyle 内联 */
}

.insp-card-image {
  width: 200px;
  height: 130px;
  border-radius: 20px;
  overflow: hidden;
  flex-shrink: 0;
}

.insp-card-image--empty {
  background: linear-gradient(135deg, #f1f5f9 0%, #e8eef4 100%);
  border: 1px solid var(--insp-border);
  box-sizing: border-box;
}

[data-theme='dark'] .insp-card-image--empty {
  background: linear-gradient(
    135deg,
    rgba(255, 255, 255, 0.07) 0%,
    rgba(255, 255, 255, 0.03) 100%
  );
  border-color: rgba(255, 255, 255, 0.08);
}

.insp-card-image img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  transition: transform 0.8s ease;
}

.insp-news-card:hover .insp-card-image img {
  transform: scale(1.06);
}

.insp-pagination {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 8px;
  margin-top: 48px;
  flex-wrap: wrap;
}

.insp-page-btn {
  width: 40px;
  height: 40px;
  border-radius: 12px;
  border: 1px solid var(--insp-border);
  background: #fff;
  color: var(--insp-text-main);
  font-weight: 700;
  font-size: 14px;
  cursor: pointer;
  transition: all 0.2s;
  display: inline-flex;
  align-items: center;
  justify-content: center;
}

.insp-page-btn:hover:not(:disabled) {
  border-color: var(--insp-primary);
  color: var(--insp-primary);
}

.insp-page-btn.active {
  background-color: var(--insp-primary);
  color: #fff;
  border-color: var(--insp-primary);
  box-shadow: 0 4px 10px rgba(255, 107, 61, 0.25);
}

.insp-page-btn:disabled {
  opacity: 0.45;
  cursor: not-allowed;
}
</style>
