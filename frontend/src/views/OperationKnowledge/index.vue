<script setup lang="ts">
import { ref, computed, watch, onMounted } from 'vue'
import { usePageHudHold } from '@/composables/usePageHud'
import { useRouter } from 'vue-router'
import { EditPen, Star, Share, Document, View } from '@element-plus/icons-vue'
import { getArticles } from '@/api/articles'

type ArticleItem = {
  id: number | string
  tag: string
  tags: string[]
  title: string
  desc: string
  img: string
  author: string
  avatar: string
  stars: number
  forks: number
  viewCount: number
  time: string
}

const router = useRouter()
const activeTab = ref<'hot' | 'new' | 'featured'>('hot')
const searchQuery = ref('')
const articles = ref<ArticleItem[]>([])
const articlesLoading = ref(false)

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

const TAG_COLORS = [
  '#ff6b3d', '#3b82f6', '#22c55e', '#eab308', '#a855f7',
  '#ec4899', '#06b6d4', '#f97316', '#14b8a6', '#8b5cf6',
]

function getTagColor(tag: string): string {
  let h = 0
  for (let i = 0; i < tag.length; i++) h = (h << 5) - h + tag.charCodeAt(i)
  const idx = Math.abs(h) % TAG_COLORS.length
  return TAG_COLORS[idx]
}

function mapApiArticle(raw: Record<string, unknown>, index: number): ArticleItem {
  const id = raw.id ?? raw.articleId ?? index
  const author = String(raw.author ?? raw.authorName ?? raw.author_name ?? '')
  const avatar = String(raw.avatar ?? raw.authorAvatar ?? author?.slice(0, 1) ?? '?')
  const createdAt = raw.publish_time ?? raw.publishTime ?? raw.createdAt ?? raw.created_at
  const rawTags = raw.tags ?? raw.tagList ?? []
  const tags = Array.isArray(rawTags) ? rawTags.map((t) => String(t).trim()).filter(Boolean) : []
  return {
    id,
    tag: String(raw.tag ?? raw.category ?? raw.categoryName ?? ''),
    tags,
    title: String(raw.title ?? raw.name ?? ''),
    desc: (() => {
      const s = String(raw.desc ?? raw.description ?? raw.summary ?? raw.content ?? '')
      return s.length > 80 ? s.slice(0, 80) + '...' : s || '—'
    })(),
    img: String(raw.img ?? raw.image ?? raw.cover ?? raw.coverImage ?? raw.cover_image ?? ''),
    author,
    avatar,
    stars: Number(raw.stars ?? raw.likes ?? raw.starCount ?? 0),
    forks: Number(raw.forks ?? raw.shares ?? raw.forkCount ?? 0),
    viewCount: Number(raw.view_count ?? raw.viewCount ?? raw.views ?? 0),
    time: formatTime(createdAt as string),
  }
}

const releasePageHud = usePageHudHold()

async function loadArticles() {
  articlesLoading.value = true
  try {
    const res = (await getArticles({
      tab: activeTab.value,
      keyword: searchQuery.value.trim() || undefined,
    })) as unknown
    const data = (res as Record<string, unknown>) ?? {}
    const list = (data.list ?? data.records ?? data.data ?? res) as Record<string, unknown>[]
    const arr = Array.isArray(list) ? list : []
    articles.value = arr.map((item, i) => mapApiArticle(item, i))
  } catch (_) {
    articles.value = []
  } finally {
    articlesLoading.value = false
    releasePageHud()
  }
}

const filteredArticles = computed(() => {
  let list = articles.value
  const q = searchQuery.value.trim().toLowerCase()
  if (q) {
    list = list.filter(
      (a) =>
        a.title.toLowerCase().includes(q) ||
        a.desc.toLowerCase().includes(q) ||
        a.author.toLowerCase().includes(q) ||
        a.tags.some((t) => t.toLowerCase().includes(q))
    )
  }
  return list
})

watch(activeTab, () => loadArticles())
onMounted(() => loadArticles())
</script>

<template>
  <div class="community-page">
    <!-- 页面头部 -->
    <header class="community-header">
      <div class="header-left">
        <h1 class="page-title">运营集中营</h1>
        <p class="page-desc">分享你的运营经验，与创作者一起成长</p>
      </div>
      <button type="button" class="btn-publish">
        <el-icon :size="18"><EditPen /></el-icon>
        发布文章
      </button>
    </header>

    <!-- 搜索 + 筛选 -->
    <div class="toolbar">
      <div class="search-wrap">
        <input
          v-model="searchQuery"
          type="text"
          placeholder="搜索文章、作者..."
          class="search-input"
        />
      </div>
      <div class="tabs">
        <button
          type="button"
          class="tab-btn"
          :class="{ active: activeTab === 'hot' }"
          @click="activeTab = 'hot'"
        >
          热门
        </button>
        <button
          type="button"
          class="tab-btn"
          :class="{ active: activeTab === 'new' }"
          @click="activeTab = 'new'"
        >
          最新
        </button>
        <button
          type="button"
          class="tab-btn"
          :class="{ active: activeTab === 'featured' }"
          @click="activeTab = 'featured'"
        >
          精选
        </button>
      </div>
    </div>

    <!-- 主内容区 -->
    <div class="community-layout">
      <main class="article-list" v-loading="articlesLoading">
        <article
          v-for="article in filteredArticles"
          :key="article.id"
          class="article-card"
          @click="router.push(`/operation-knowledge/${article.id}`)"
        >
          <div class="article-cover">
            <img :src="article.img || 'https://images.unsplash.com/photo-1451187580459-43490279c0fa?auto=format&fit=crop&q=80&w=400'" :alt="article.title" />
            <span class="article-tag">{{ article.tag }}</span>
          </div>
          <div class="article-body">
            <div class="article-title-row">
              <h3 class="article-title">{{ article.title }}</h3>
              <div v-if="article.tags.length" class="article-tags">
                <span
                  v-for="t in article.tags"
                  :key="t"
                  class="tag-pill"
                  :style="{ backgroundColor: getTagColor(t) + '22', color: getTagColor(t) }"
                >
                  {{ t }}
                </span>
              </div>
            </div>
            <p class="article-desc">{{ article.desc }}</p>
            <div class="article-meta">
              <div class="author-row">
                <div class="author-avatar">{{ article.avatar }}</div>
                <span class="author-name">{{ article.author }}</span>
                <span class="article-time">{{ article.time }}</span>
              </div>
              <div class="article-stats">
                <span class="stat-item">
                  <el-icon :size="14"><View /></el-icon>
                  {{ article.viewCount }}
                </span>
                <span class="stat-item">
                  <el-icon :size="14"><Star /></el-icon>
                  {{ article.stars }}
                </span>
                <span class="stat-item">
                  <el-icon :size="14"><Share /></el-icon>
                  {{ article.forks }}
                </span>
              </div>
            </div>
            <button type="button" class="read-btn" @click.stop="router.push(`/operation-knowledge/${article.id}`)">阅读全文</button>
          </div>
        </article>
      </main>

      <!-- 右侧边栏 -->
      <aside class="community-sidebar">
        <div class="sidebar-card publish-card">
          <div class="publish-icon">
            <el-icon :size="28"><Document /></el-icon>
          </div>
          <h3 class="publish-title">分享你的经验</h3>
          <p class="publish-desc">上传文章、脚本模板或选题清单，帮助更多创作者</p>
          <button type="button" class="btn-publish-sidebar">发布文章</button>
        </div>

        <div class="sidebar-card about-card">
          <h4 class="about-title">关于运营集中营</h4>
          <p class="about-desc">
            像 GitHub 一样，每个人都可以贡献内容。发布你的运营心得、爆款案例、脚本模板，获得 Star 与 Fork，与社区一起成长。
          </p>
        </div>
      </aside>
    </div>
  </div>
</template>

<style scoped>
.community-page {
  min-height: 100%;
  padding: 0;
}

/* 页面头部 */
.community-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 0 24px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
  margin-bottom: 24px;
}

[data-theme='dark'] .community-header {
  border-bottom-color: rgba(255, 255, 255, 0.08);
}

.header-left {
  flex: 1;
}

.page-title {
  font-size: 1.75rem;
  font-weight: 800;
  color: #1e293b;
  margin: 0 0 4px;
  letter-spacing: -0.02em;
}

[data-theme='dark'] .page-title {
  color: #f1f5f9;
}

.page-desc {
  font-size: 14px;
  color: #64748b;
  margin: 0;
}

[data-theme='dark'] .page-desc {
  color: #94a3b8;
}

.btn-publish {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 12px 24px;
  background: #ff6b3d;
  color: #fff;
  border: none;
  border-radius: 12px;
  font-size: 14px;
  font-weight: 700;
  cursor: pointer;
  transition: all 0.2s;
}

.btn-publish:hover {
  background: #e85a2a;
  transform: translateY(-1px);
}

/* 工具栏 */
.toolbar {
  display: flex;
  align-items: center;
  gap: 24px;
  margin-bottom: 24px;
  flex-wrap: wrap;
}

.search-wrap {
  flex: 1;
  min-width: 200px;
}

.search-input {
  width: 100%;
  max-width: 320px;
  padding: 12px 20px;
  border-radius: 12px;
  border: 1px solid #e2e8f0;
  background: #fff;
  font-size: 14px;
  color: #1e293b;
  outline: none;
}

.search-input::placeholder {
  color: #94a3b8;
}

.search-input:focus {
  border-color: #ff6b3d;
  box-shadow: 0 0 0 3px rgba(255, 107, 61, 0.15);
}

[data-theme='dark'] .search-input {
  background: rgba(255, 255, 255, 0.06);
  border-color: rgba(255, 255, 255, 0.12);
  color: #f1f5f9;
}

[data-theme='dark'] .search-input:focus {
  border-color: #ff6b3d;
}

.tabs {
  display: flex;
  gap: 8px;
}

.tab-btn {
  padding: 10px 20px;
  border-radius: 10px;
  border: 1px solid #e2e8f0;
  background: #fff;
  font-size: 14px;
  font-weight: 600;
  color: #64748b;
  cursor: pointer;
  transition: all 0.2s;
}

.tab-btn:hover {
  border-color: #ff6b3d;
  color: #ff6b3d;
}

.tab-btn.active {
  background: #ff6b3d;
  border-color: #ff6b3d;
  color: #fff;
}

[data-theme='dark'] .tab-btn {
  background: rgba(255, 255, 255, 0.04);
  border-color: rgba(255, 255, 255, 0.1);
  color: #94a3b8;
}

[data-theme='dark'] .tab-btn.active {
  background: #ff6b3d;
  border-color: #ff6b3d;
  color: #fff;
}

/* 主布局 */
.community-layout {
  display: grid;
  grid-template-columns: 1fr 320px;
  gap: 32px;
}

@media (max-width: 1023px) {
  .community-layout {
    grid-template-columns: 1fr;
  }
}

/* 文章列表 */
.article-list {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.article-card {
  display: flex;
  background: #fff;
  border-radius: 16px;
  overflow: hidden;
  border: 1px solid #e2e8f0;
  transition: all 0.25s;
  cursor: pointer;
}

.article-card:hover {
  border-color: rgba(255, 107, 61, 0.3);
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.08);
}

[data-theme='dark'] .article-card {
  background: rgba(255, 255, 255, 0.04);
  border-color: rgba(255, 255, 255, 0.08);
}

[data-theme='dark'] .article-card:hover {
  border-color: rgba(255, 107, 61, 0.3);
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.2);
}

.article-cover {
  position: relative;
  width: 200px;
  min-height: 140px;
  flex-shrink: 0;
  overflow: hidden;
}

@media (max-width: 640px) {
  .article-cover {
    width: 100%;
    height: 160px;
  }

  .article-card {
    flex-direction: column;
  }
}

.article-cover img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.article-tag {
  position: absolute;
  top: 12px;
  left: 12px;
  padding: 4px 10px;
  background: rgba(255, 107, 61, 0.9);
  color: #fff;
  font-size: 11px;
  font-weight: 700;
  border-radius: 6px;
}

.article-body {
  flex: 1;
  padding: 20px 24px;
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.article-title-row {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px 12px;
  margin-bottom: 8px;
}

.article-title {
  font-size: 17px;
  font-weight: 700;
  color: #1e293b;
  line-height: 1.4;
  margin: 0;
  transition: color 0.2s;
}

.article-card:hover .article-title {
  color: #ff6b3d;
}

.article-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.tag-pill {
  font-size: 11px;
  font-weight: 600;
  padding: 3px 8px;
  border-radius: 6px;
}

[data-theme='dark'] .article-title {
  color: #f1f5f9;
}

.article-desc {
  font-size: 14px;
  color: #64748b;
  line-height: 1.5;
  margin: 0 0 16px;
  display: -webkit-box;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
  overflow: hidden;
}

[data-theme='dark'] .article-desc {
  color: #94a3b8;
}

.article-meta {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: auto;
  flex-wrap: wrap;
  gap: 12px;
}

.author-row {
  display: flex;
  align-items: center;
  gap: 10px;
}

.author-avatar {
  width: 28px;
  height: 28px;
  border-radius: 50%;
  background: linear-gradient(135deg, #ff6b3d 0%, #e85a2a 100%);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  font-weight: 700;
  color: #fff;
}

.author-name {
  font-size: 13px;
  font-weight: 600;
  color: #475569;
}

[data-theme='dark'] .author-name {
  color: #cbd5e1;
}

.article-time {
  font-size: 12px;
  color: #94a3b8;
}

.article-stats {
  display: flex;
  gap: 16px;
}

.stat-item {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 13px;
  color: #64748b;
}

[data-theme='dark'] .stat-item {
  color: #94a3b8;
}

.read-btn {
  margin-top: 12px;
  align-self: flex-start;
  font-size: 13px;
  font-weight: 700;
  color: #ff6b3d;
  background: none;
  border: none;
  cursor: pointer;
  padding: 0;
}

.read-btn:hover {
  color: #e85a2a;
  text-decoration: underline;
}

/* 右侧边栏 */
.community-sidebar {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.sidebar-card {
  background: #fff;
  border-radius: 16px;
  padding: 24px;
  border: 1px solid #e2e8f0;
}

[data-theme='dark'] .sidebar-card {
  background: rgba(255, 255, 255, 0.04);
  border-color: rgba(255, 255, 255, 0.08);
}

.publish-card {
  background: linear-gradient(135deg, rgba(255, 107, 61, 0.08) 0%, rgba(255, 107, 61, 0.02) 100%);
  border-color: rgba(255, 107, 61, 0.2);
}

[data-theme='dark'] .publish-card {
  background: linear-gradient(135deg, rgba(255, 107, 61, 0.12) 0%, rgba(255, 107, 61, 0.04) 100%);
  border-color: rgba(255, 107, 61, 0.25);
}

.publish-icon {
  width: 48px;
  height: 48px;
  border-radius: 12px;
  background: #ff6b3d;
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 16px;
}

.publish-title {
  font-size: 16px;
  font-weight: 700;
  color: #1e293b;
  margin: 0 0 8px;
}

[data-theme='dark'] .publish-title {
  color: #f1f5f9;
}

.publish-desc {
  font-size: 13px;
  color: #64748b;
  line-height: 1.5;
  margin: 0 0 20px;
}

[data-theme='dark'] .publish-desc {
  color: #94a3b8;
}

.btn-publish-sidebar {
  width: 100%;
  padding: 12px;
  background: #ff6b3d;
  color: #fff;
  border: none;
  border-radius: 10px;
  font-size: 14px;
  font-weight: 700;
  cursor: pointer;
  transition: all 0.2s;
}

.btn-publish-sidebar:hover {
  background: #e85a2a;
}

.about-title {
  font-size: 14px;
  font-weight: 700;
  color: #1e293b;
  margin: 0 0 12px;
}

[data-theme='dark'] .about-title {
  color: #f1f5f9;
}

.about-desc {
  font-size: 13px;
  color: #64748b;
  line-height: 1.6;
  margin: 0;
}

[data-theme='dark'] .about-desc {
  color: #94a3b8;
}
</style>
