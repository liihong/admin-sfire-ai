<script setup lang="ts">
import { ref, watch, computed, onMounted, onUnmounted, nextTick } from 'vue'
import { usePageHudHold } from '@/composables/usePageHud'
import { useRoute, useRouter } from 'vue-router'
import { ArrowLeft, Calendar, User } from '@element-plus/icons-vue'
import { getArticleDetail } from '@/api/articles'

type ArticleDetail = {
  id: number | string
  category: string
  title: string
  img: string
  date: string
  author: string
  tags: string[]
  /** 正文优先来自接口 content；为空时再退回 html / 摘要等 */
  content: string
}

const route = useRoute()
const router = useRouter()
const article = ref<ArticleDetail | null>(null)
const loading = ref(true)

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

function looksLikeHtml(s: string): boolean {
  return /<[a-z][\s\S]*>/i.test(s.trim())
}

function mapApiDetail(raw: Record<string, unknown>): ArticleDetail {
  const contentField = String(raw.content ?? '').trim()
  const htmlField = String(raw.contentHtml ?? raw.content_html ?? raw.html ?? '').trim()
  const plainFallback = String(raw.body ?? raw.text ?? raw.description ?? raw.summary ?? '')
  const content = contentField || htmlField || plainFallback

  const rawTags = raw.tags ?? raw.tagList ?? []
  const tags = Array.isArray(rawTags)
    ? rawTags.map((t) => String(t).trim()).filter(Boolean)
    : []

  return {
    id: raw.id ?? raw.articleId ?? '',
    category: String(
      raw.category_name ?? raw.categoryName ?? raw.category ?? raw.tag ?? '',
    ).trim(),
    title: String(raw.title ?? raw.name ?? ''),
    img: String(
      raw.cover_image ?? raw.coverImage ?? raw.img ?? raw.image ?? raw.cover ?? '',
    ).trim(),
    date: formatDateZh(
      raw.updated_at ?? raw.updatedAt ?? raw.publish_time ?? raw.publishTime ?? raw.createdAt ?? raw.created_at,
    ),
    author: String(raw.author ?? '').trim() || '—',
    tags,
    content,
  }
}

/** 正文为 HTML（含 content 字段直接返回 HTML）时用 v-html */
const bodyIsHtml = computed(() => {
  const c = article.value?.content
  if (c == null || c === '') return false
  return looksLikeHtml(c)
})

/** 标签色：按文案哈希稳定配色，同一标签颜色不变 */
const DETAIL_TAG_PALETTE = [
  { bg: '#ecfdf5', color: '#047857', border: '#a7f3d0' },
  { bg: '#fef3c7', color: '#b45309', border: '#fcd34d' },
  { bg: '#eff6ff', color: '#1d4ed8', border: '#bfdbfe' },
  { bg: '#faf5ff', color: '#7c3aed', border: '#e9d5ff' },
  { bg: '#fff7ed', color: '#c2410c', border: '#fed7aa' },
  { bg: '#fce7f3', color: '#be185d', border: '#f9a8d4' },
  { bg: '#e0f2fe', color: '#0369a1', border: '#7dd3fc' },
  { bg: '#f1f5f9', color: '#475569', border: '#cbd5e1' },
] as const

function detailTagPillStyle(tag: string, index: number): Record<string, string> {
  const s = String(tag)
  let h = 0
  for (let i = 0; i < s.length; i++) h = (h << 5) - h + s.charCodeAt(i)
  const idx = Math.abs(h + index * 31) % DETAIL_TAG_PALETTE.length
  const p = DETAIL_TAG_PALETTE[idx]!
  return {
    background: p.bg,
    color: p.color,
    borderColor: p.border,
  }
}

const releasePageHud = usePageHudHold()
let articleLoadSeq = 0

async function loadArticle() {
  const seq = ++articleLoadSeq
  const idParam = route.params.id as string
  const id = idParam ? decodeURIComponent(idParam) : ''
  if (!id) {
    article.value = null
    loading.value = false
    releasePageHud()
    return
  }
  loading.value = true
  article.value = null
  try {
    const data = (await getArticleDetail(id)) as unknown as Record<string, unknown>
    if (seq !== articleLoadSeq) return
    article.value = mapApiDetail(data)
  } catch {
    if (seq !== articleLoadSeq) return
    article.value = null
  } finally {
    if (seq !== articleLoadSeq) return
    loading.value = false
    releasePageHud()
  }
}

watch(() => route.params.id, () => {
  loadArticle()
  nextTick(() => syncHeaderCompact())
})

const pageRoot = ref<HTMLElement | null>(null)
/** 主内容区滚动时顶栏收束为单行（与 MainLayout .main-content 联动） */
const headerCompact = ref(false)
let scrollParentEl: HTMLElement | Window | null = null

function findScrollParent(el: HTMLElement | null): HTMLElement | Window {
  if (!el) return window
  let p: HTMLElement | null = el.parentElement
  while (p) {
    const { overflowY } = getComputedStyle(p)
    if (overflowY === 'auto' || overflowY === 'scroll' || overflowY === 'overlay') return p
    p = p.parentElement
  }
  return window
}

function syncHeaderCompact() {
  const root = scrollParentEl
  if (!root) return
  const top = root instanceof Window ? root.scrollY : root.scrollTop
  headerCompact.value = top > 12
}

function bindScrollParent() {
  scrollParentEl = findScrollParent(pageRoot.value)
  syncHeaderCompact()
  scrollParentEl.addEventListener('scroll', syncHeaderCompact, { passive: true })
}

onMounted(() => {
  loadArticle()
  nextTick(() => bindScrollParent())
})

onUnmounted(() => {
  scrollParentEl?.removeEventListener('scroll', syncHeaderCompact)
  scrollParentEl = null
})
</script>

<template>
  <div
    ref="pageRoot"
    class="inspiration-detail-page"
    v-loading="loading"
    element-loading-background="rgba(248, 250, 252, 0.85)"
  >
    <div class="detail-inner">
      <article v-if="article" class="detail-article">
        <div
          class="detail-header-wrap"
          :class="{ 'detail-header-wrap--compact': headerCompact }"
        >
          <button type="button" class="detail-back-btn" @click="router.push('/inspiration')">
            <el-icon :size="16"><ArrowLeft /></el-icon>
            <span class="detail-back-label">返回列表</span>
            <span class="detail-back-label-short">返回</span>
          </button>

          <div class="detail-header-body">
            <h1 class="detail-article-title">{{ article.title }}</h1>

            <div class="detail-article-meta">
              <span v-if="article.category" class="detail-category-tag">{{ article.category }}</span>
              <div class="detail-author-inline">
                <el-icon :size="18" class="detail-author-icon"><User /></el-icon>
                <span class="detail-author-text">{{ article.author }}</span>
              </div>
              <div class="detail-meta-chip">
                <el-icon :size="16"><Calendar /></el-icon>
                {{ article.date }}
              </div>
              <div v-if="article.tags.length" class="detail-meta-tags">
                <span
                  v-for="(tag, ti) in article.tags"
                  :key="`${tag}-${ti}`"
                  class="detail-meta-tag-pill"
                  :style="detailTagPillStyle(tag, ti)"
                ># {{ tag }}</span>
              </div>
            </div>
          </div>
        </div>

        <div
          class="detail-hero"
          :class="{ 'detail-hero--empty': !article.img.trim() }"
        >
          <img
            v-if="article.img.trim()"
            :src="article.img"
            :alt="article.title"
          />
        </div>

        <div class="detail-content" :class="{ 'detail-content--html': bodyIsHtml }">
          <template v-if="bodyIsHtml">
            <div class="detail-html" v-html="article.content" />
          </template>
          <template v-else>
            <p v-for="(para, i) in article.content.split(/\n+/).filter(Boolean)" :key="i">
              {{ para }}
            </p>
          </template>
        </div>
      </article>

      <div v-else-if="!loading" class="detail-not-found">
        <p>文章不存在或已被删除</p>
        <button type="button" class="detail-back-btn" @click="router.push('/inspiration')">
          返回列表
        </button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.inspiration-detail-page {
  min-height: calc(100vh - 48px);
  background: #f8fafc;
  color: #0f172a;
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
  -webkit-font-smoothing: antialiased;
  /* 抵消 MainLayout .main-content 左右留白，横向铺满主区域 */
  margin-left: -24px;
  margin-right: -24px;
  width: calc(100% + 48px);
  max-width: none;
  box-sizing: border-box;
}

[data-theme='dark'] .inspiration-detail-page {
  background: #12141a;
  color: #f1f5f9;
}

@media (max-width: 1024px) {
  .inspiration-detail-page {
    margin-left: -16px;
    margin-right: -16px;
    width: calc(100% + 32px);
  }
}

.detail-inner {
  max-width: none;
  width: 100%;
  margin: 0;
  padding: 32px 24px 80px;
  box-sizing: border-box;
}

.detail-article {
  margin: 0;
}

/* 顶区：默认大标题布局；滚动后 sticky 收束为单行 */
.detail-header-wrap {
  position: sticky;
  top: 0;
  z-index: 30;
  display: flex;
  flex-direction: column;
  align-items: stretch;
  margin: -32px -24px 0;
  padding: 32px 24px 0;
  box-sizing: border-box;
  background: #f8fafc;
  transition:
    padding 0.22s ease,
    box-shadow 0.22s ease,
    border-color 0.22s ease;
}

[data-theme='dark'] .detail-header-wrap {
  background: #12141a;
}

.detail-header-body {
  display: flex;
  flex-direction: column;
  width: 100%;
  min-width: 0;
}

.detail-back-label-short {
  display: none;
}

.detail-header-wrap--compact {
  flex-direction: row;
  align-items: center;
  gap: 10px 14px;
  padding: 10px 24px;
  margin: -32px -24px 16px;
  box-shadow: 0 8px 24px rgba(15, 23, 42, 0.08);
  border-bottom: 1px solid #e2e8f0;
}

[data-theme='dark'] .detail-header-wrap--compact {
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.35);
  border-bottom-color: rgba(255, 255, 255, 0.08);
}

.detail-header-wrap--compact .detail-header-body {
  flex: 1;
  min-width: 0;
  flex-direction: row;
  align-items: center;
  gap: 10px 12px;
}

.detail-header-wrap--compact .detail-article-title {
  flex: 1;
  min-width: 0;
  margin: 0;
  font-size: 16px;
  font-weight: 800;
  line-height: 1.35;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  letter-spacing: -0.02em;
}

.detail-header-wrap--compact .detail-article-meta {
  flex: 0 1 auto;
  min-width: 0;
  max-width: min(56vw, 520px);
  margin: 0;
  padding: 0;
  border-bottom: none;
  flex-wrap: wrap;
  align-items: center;
  align-content: center;
  gap: 8px 12px;
}

/* 吸顶：与列表顶栏一致 — 分类 → 作者 → 日期 → 话题标签 */
.detail-header-wrap--compact .detail-category-tag {
  order: 1;
  white-space: nowrap;
  padding: 4px 10px;
  font-size: 11px;
}

.detail-header-wrap--compact .detail-author-inline {
  order: 2;
  gap: 6px;
  font-size: 12px;
  font-weight: 600;
  color: #64748b;
}

.detail-header-wrap--compact .detail-meta-chip {
  order: 3;
  padding: 4px 8px;
  font-size: 12px;
  font-weight: 600;
  color: #64748b;
  background: transparent;
  gap: 6px;
}

[data-theme='dark'] .detail-header-wrap--compact .detail-author-inline,
[data-theme='dark'] .detail-header-wrap--compact .detail-meta-chip {
  color: #94a3b8;
}

[data-theme='dark'] .detail-header-wrap--compact .detail-meta-chip {
  background: transparent;
}

.detail-header-wrap--compact .detail-author-inline .el-icon,
.detail-header-wrap--compact .detail-meta-chip .el-icon {
  transform: scale(0.92);
}

.detail-header-wrap--compact .detail-back-btn {
  margin-bottom: 0;
  padding: 8px 12px;
  flex-shrink: 0;
  transform: none;
}

.detail-header-wrap--compact .detail-back-btn:hover {
  transform: none;
}

.detail-header-wrap--compact .detail-back-label {
  display: none;
}

.detail-header-wrap--compact .detail-back-label-short {
  display: inline;
}

.detail-back-btn {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 10px 20px;
  margin-bottom: 32px;
  align-self: flex-start;
  background: #f8fafc;
  border: 1px solid #f1f5f9;
  border-radius: 12px;
  font-size: 14px;
  font-weight: 700;
  color: #64748b;
  cursor: pointer;
  transition: all 0.2s;
}

.detail-back-btn:hover {
  background: #fff;
  color: #ff6b3d;
  border-color: #ff6b3d;
  transform: translateX(-4px);
}

[data-theme='dark'] .detail-back-btn {
  background: rgba(255, 255, 255, 0.06);
  border-color: rgba(255, 255, 255, 0.1);
  color: #94a3b8;
}

[data-theme='dark'] .detail-back-btn:hover {
  color: #ff6b3d;
  border-color: #ff6b3d;
}

.detail-article-title {
  font-size: clamp(28px, 4vw, 42px);
  font-weight: 950;
  color: #0f172a;
  margin: 0 0 24px;
  line-height: 1.2;
  letter-spacing: -0.02em;
}

[data-theme='dark'] .detail-article-title {
  color: #f1f5f9;
}

.detail-article-meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 16px 24px;
  margin-bottom: 40px;
  padding-bottom: 24px;
  border-bottom: 1px solid #f1f5f9;
}

[data-theme='dark'] .detail-article-meta {
  border-bottom-color: rgba(255, 255, 255, 0.08);
}

.detail-author-inline {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  min-width: 0;
  color: #6b7c93;
  font-size: 14px;
  font-weight: 600;
}

.detail-author-icon {
  flex-shrink: 0;
  color: inherit;
}

.detail-author-text {
  color: inherit;
  letter-spacing: 0.02em;
}

[data-theme='dark'] .detail-author-inline {
  color: #94a3b8;
}

.detail-meta-chip {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
  font-weight: 600;
  color: #64748b;
  background: #f8fafc;
  padding: 6px 12px;
  border-radius: 8px;
}

[data-theme='dark'] .detail-meta-chip {
  background: rgba(255, 255, 255, 0.06);
  color: #94a3b8;
}

.detail-category-tag {
  flex-shrink: 0;
  padding: 6px 14px;
  background: #ff6b3d;
  color: #fff;
  font-size: 12px;
  font-weight: 800;
  border-radius: 10px;
}

.detail-meta-tags {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  min-width: 0;
}

.detail-meta-tag-pill {
  font-size: 11px;
  font-weight: 700;
  padding: 5px 12px;
  border-radius: 30px;
  border: 1px solid transparent;
  white-space: nowrap;
}

.detail-header-wrap--compact .detail-meta-tags {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  order: 4;
  gap: 6px;
  min-width: 0;
}

.detail-header-wrap--compact .detail-meta-tag-pill {
  font-size: 10px;
  font-weight: 700;
  padding: 3px 8px;
  border-radius: 999px;
}

@media (max-width: 900px) {
  .detail-header-wrap--compact .detail-article-meta {
    max-width: 100%;
  }
}

.detail-hero {
  width: 100%;
  height: min(48vh, 480px);
  border-radius: 0;
  overflow: hidden;
  margin-bottom: 48px;
  box-shadow: none;
}

.detail-hero img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.detail-hero--empty {
  background: linear-gradient(135deg, #f1f5f9 0%, #e8eef4 100%);
  border: 1px solid #e2e8f0;
  box-sizing: border-box;
}

[data-theme='dark'] .detail-hero--empty {
  background: linear-gradient(
    135deg,
    rgba(255, 255, 255, 0.07) 0%,
    rgba(255, 255, 255, 0.03) 100%
  );
  border-color: rgba(255, 255, 255, 0.08);
}

.detail-content {
  font-size: 18px;
  line-height: 1.8;
  color: #334155;
  max-width: none;
}

[data-theme='dark'] .detail-content {
  color: #cbd5e1;
}

.detail-content:not(.detail-content--html) p {
  margin: 0 0 24px;
}

.detail-html :deep(p) {
  margin: 0 0 24px;
}

.detail-html :deep(h2),
.detail-html :deep(h3),
.detail-html :deep(h4) {
  font-weight: 800;
  color: #0f172a;
  margin: 40px 0 20px;
  line-height: 1.35;
}

.detail-html :deep(h3) {
  font-size: 24px;
}

[data-theme='dark'] .detail-html :deep(h2),
[data-theme='dark'] .detail-html :deep(h3),
[data-theme='dark'] .detail-html :deep(h4) {
  color: #f1f5f9;
}

.detail-html :deep(blockquote) {
  padding-left: 24px;
  border-left: 4px solid #ff6b3d;
  font-style: italic;
  color: #64748b;
  margin: 32px 0;
}

.detail-html :deep(a) {
  color: #ff6b3d;
  text-decoration: underline;
  text-underline-offset: 3px;
}

.detail-html :deep(img) {
  max-width: 100%;
  border-radius: 16px;
  margin: 24px 0;
}

.detail-html :deep(ul),
.detail-html :deep(ol) {
  margin: 0 0 24px;
  padding-left: 1.5em;
}

.detail-not-found {
  text-align: center;
  padding: 80px 24px;
}

.detail-not-found p {
  font-size: 16px;
  color: #64748b;
  margin: 0 0 24px;
}
</style>
