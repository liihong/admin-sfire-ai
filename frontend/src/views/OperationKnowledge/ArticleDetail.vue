<template>
  <div class="article-detail-page">
    <button type="button" class="back-btn" @click="router.push('/operation-knowledge')">
      <el-icon><ArrowLeft /></el-icon>
      返回列表
    </button>

    <article v-if="article" class="detail-article">
      <div class="detail-cover">
        <img :src="article.img || 'https://images.unsplash.com/photo-1451187580459-43490279c0fa?auto=format&fit=crop&q=80&w=400'" :alt="article.title" />
        <span class="detail-tag">{{ article.tag }}</span>
      </div>
      <div class="detail-body">
        <h1 class="detail-title">{{ article.title }}</h1>
        <div class="detail-meta">
          <div class="author-row">
            <div class="author-avatar">{{ article.avatar }}</div>
            <span class="author-name">{{ article.author }}</span>
            <span class="detail-time">{{ article.time }}</span>
          </div>
          <div class="detail-stats">
            <span class="stat-item"><el-icon><Star /></el-icon> {{ article.stars }}</span>
            <span class="stat-item"><el-icon><Share /></el-icon> {{ article.forks }}</span>
          </div>
        </div>
        <div class="detail-content" :class="{ 'detail-content-html': article.contentHtml }">
          <template v-if="article.contentHtml" v-html="article.contentHtml" />
          <template v-else>{{ article.content }}</template>
        </div>
      </div>
    </article>

    <div v-else-if="!loading" class="not-found">
      <p>文章不存在或已被删除</p>
      <button type="button" class="back-btn" @click="router.push('/operation-knowledge')">返回列表</button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, watch, onMounted } from 'vue'
import { usePageHudHold } from '@/composables/usePageHud'
import { useRoute, useRouter } from 'vue-router'
import { ArrowLeft, Star, Share } from '@element-plus/icons-vue'
import { getArticleDetail } from '@/api/articles'

type ArticleDetail = {
  id: number | string
  tag: string
  title: string
  img: string
  author: string
  avatar: string
  stars: number
  forks: number
  time: string
  content: string
  contentHtml?: string
}

const route = useRoute()
const router = useRouter()
const article = ref<ArticleDetail | null>(null)
const loading = ref(true)

function formatTime(val: string | number | Date | null): string {
  if (!val) return '—'
  const d = typeof val === 'number' || typeof val === 'string' ? new Date(val) : val
  if (Number.isNaN(d.getTime())) return '—'
  const now = Date.now()
  const diff = now - d.getTime()
  const days = Math.floor(diff / (24 * 60 * 60 * 1000))
  if (days < 1) return '今天'
  if (days === 1) return '1天前'
  if (days < 7) return `${days}天前`
  if (days < 30) return `${Math.floor(days / 7)}周前`
  return d.toLocaleDateString('zh-CN')
}

function mapApiDetail(raw: Record<string, unknown>): ArticleDetail {
  const author = String(raw.author ?? raw.authorName ?? raw.author_name ?? '')
  const avatar = String(raw.avatar ?? raw.authorAvatar ?? author?.slice(0, 1) ?? '?')
  const createdAt = raw.createdAt ?? raw.created_at ?? raw.publishTime ?? raw.publish_time
  return {
    id: raw.id ?? raw.articleId ?? 0,
    tag: String(raw.tag ?? raw.category ?? raw.categoryName ?? ''),
    title: String(raw.title ?? raw.name ?? ''),
    img: String(raw.img ?? raw.image ?? raw.cover ?? raw.coverImage ?? raw.cover_image ?? raw.thumbnail_url ?? ''),
    author,
    avatar,
    stars: Number(raw.stars ?? raw.likes ?? raw.starCount ?? 0),
    forks: Number(raw.forks ?? raw.shares ?? raw.forkCount ?? 0),
    time: formatTime(createdAt as string),
    content: String(raw.content ?? raw.body ?? raw.text ?? raw.description ?? ''),
    contentHtml: (raw.contentHtml ?? raw.content_html ?? raw.html) as string | undefined,
  }
}

const releasePageHud = usePageHudHold()
let articleLoadSeq = 0

async function loadArticle() {
  const seq = ++articleLoadSeq
  const id = route.params.id as string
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
  } catch (_) {
    if (seq !== articleLoadSeq) return
    article.value = null
  } finally {
    if (seq !== articleLoadSeq) return
    loading.value = false
    releasePageHud()
  }
}

watch(() => route.params.id, () => loadArticle(), { immediate: false })
onMounted(() => loadArticle())
</script>

<style scoped>
.article-detail-page {
  max-width: 800px;
  margin: 0 auto;
  padding-bottom: 48px;
}

.back-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 8px 16px;
  margin-bottom: 24px;
  background: transparent;
  border: 1px solid #e2e8f0;
  border-radius: 10px;
  font-size: 14px;
  color: #64748b;
  cursor: pointer;
  transition: all 0.2s;
}

.back-btn:hover {
  border-color: #ff6b3d;
  color: #ff6b3d;
}

[data-theme='dark'] .back-btn {
  border-color: rgba(255, 255, 255, 0.2);
  color: #94a3b8;
}

[data-theme='dark'] .back-btn:hover {
  border-color: #ff6b3d;
  color: #ff6b3d;
}

.detail-article {
  background: #fff;
  border-radius: 20px;
  overflow: hidden;
  border: 1px solid #e2e8f0;
}

[data-theme='dark'] .detail-article {
  background: rgba(255, 255, 255, 0.04);
  border-color: rgba(255, 255, 255, 0.08);
}

.detail-cover {
  position: relative;
  width: 100%;
  height: 280px;
  overflow: hidden;
}

.detail-cover img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.detail-tag {
  position: absolute;
  top: 20px;
  left: 24px;
  padding: 6px 14px;
  background: rgba(255, 107, 61, 0.95);
  color: #fff;
  font-size: 12px;
  font-weight: 700;
  border-radius: 8px;
}

.detail-body {
  padding: 32px 40px;
}

.detail-title {
  font-size: 26px;
  font-weight: 800;
  color: #1e293b;
  line-height: 1.35;
  margin: 0 0 20px;
  letter-spacing: -0.02em;
}

[data-theme='dark'] .detail-title {
  color: #f1f5f9;
}

.detail-meta {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 28px;
  padding-bottom: 24px;
  border-bottom: 1px solid #e2e8f0;
}

[data-theme='dark'] .detail-meta {
  border-bottom-color: rgba(255, 255, 255, 0.08);
}

.author-row {
  display: flex;
  align-items: center;
  gap: 12px;
}

.author-avatar {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  background: linear-gradient(135deg, #ff6b3d 0%, #e85a2a 100%);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 14px;
  font-weight: 700;
  color: #fff;
}

.author-name {
  font-size: 15px;
  font-weight: 600;
  color: #475569;
}

[data-theme='dark'] .author-name {
  color: #cbd5e1;
}

.detail-time {
  font-size: 13px;
  color: #94a3b8;
}

.detail-stats {
  display: flex;
  gap: 20px;
}

.detail-stats .stat-item {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 14px;
  color: #64748b;
}

[data-theme='dark'] .detail-stats .stat-item {
  color: #94a3b8;
}

.detail-content {
  font-size: 16px;
  line-height: 1.8;
  color: #334155;
  white-space: pre-wrap;
}

[data-theme='dark'] .detail-content {
  color: #cbd5e1;
}

.not-found {
  text-align: center;
  padding: 80px 24px;
}

.not-found p {
  font-size: 16px;
  color: #64748b;
  margin: 0 0 24px;
}
</style>
