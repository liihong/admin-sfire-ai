<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { usePageHudHold } from '@/composables/usePageHud'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { RefreshLeft, Download, DArrowRight } from '@element-plus/icons-vue'
import { createProject, updateProject } from '@/api/projects'
import type { ProjectCreate } from '@/api/types'
import { buildProjectCreateFromInitForm, type InitFormShape } from '@/utils/projectInitPayload'

const REPORT_STORAGE_KEY = 'ip_report_result'
/** 从项目矩阵点头像区进入：只读展示 */
const RESULT_VIEW_ONLY_KEY = 'ip_result_view_only'
const FORM_STORAGE_KEY = 'ip_form_draft'
/** 导出 PPT 功能暂未开放，接口就绪后可改为 true */
const exportPptEnabled = false

const router = useRouter()

interface ReportData {
  name?: string
  persona_tags?: string[]
  core_archetype?: string
  one_line_intro?: string
  content_moat?: { insight?: string; emotional_hook?: string }
  language_fingerprint?: { tone_modeling?: string; atmosphere?: string }
  business_potential?: { viral_potential?: string; red_lines?: string }
  expert_message?: string
}

interface StoredResult {
  report?: ReportData
  score?: number
  score_reason?: string
}

const report = ref<ReportData>({})
const score = ref<number>(0)
const scoreReason = ref<string>('')

const formDraft = ref<Record<string, unknown>>({})
const isViewOnly = ref(false)

const releasePageHud = usePageHudHold()

onMounted(() => {
  isViewOnly.value = sessionStorage.getItem(RESULT_VIEW_ONLY_KEY) === '1'
  const saved = sessionStorage.getItem(REPORT_STORAGE_KEY)
  if (saved) {
    try {
      const data = JSON.parse(saved) as StoredResult
      if (data.report) {
        report.value = data.report
        score.value = data.score ?? 0
        scoreReason.value = data.score_reason ?? ''
      }
    } catch (_) {}
  }
  const formSaved = sessionStorage.getItem(FORM_STORAGE_KEY)
  if (formSaved) {
    try {
      formDraft.value = JSON.parse(formSaved) as Record<string, unknown>
      isUpdatingExisting.value = resolveExistingProjectId(formDraft.value) != null
    } catch (_) {}
  }
  releasePageHud()
})

const personaTags = computed(() => report.value.persona_tags ?? [])

const profileFirstChar = computed(() => {
  const name = report.value.name || '未命名 IP'
  return name.slice(0, 1)
})

const TAG_COLORS = [
  { bg: '#fff7ed', color: '#c2410c' },
  { bg: '#fef3c7', color: '#b45309' },
  { bg: '#ecfdf5', color: '#047857' },
  { bg: '#e0e7ff', color: '#4338ca' },
  { bg: '#fce7f3', color: '#be185d' },
  { bg: '#e0f2fe', color: '#0369a1' },
  { bg: '#f5f3ff', color: '#6d28d9' },
  { bg: '#fef9c3', color: '#a16207' },
]

function getTagColor(index: number): { bg: string; color: string } {
  return TAG_COLORS[index % TAG_COLORS.length] as { bg: string; color: string }
}
const contentMoat = computed(() => report.value.content_moat ?? {})
const languageFingerprint = computed(() => report.value.language_fingerprint ?? {})
const businessPotential = computed(() => report.value.business_potential ?? {})

const creating = ref(false)
/** 问卷草稿中带 project_id 时为编辑重生成报告后的确认，走更新接口 */
const isUpdatingExisting = ref(false)

/** 将 "1. xxx 2. xxx" 格式转为换行显示，每个数字项单独一行 */
function formatNumberedContent(text: string | undefined): string {
  if (!text || typeof text !== 'string') return ''
  return text.replace(/\s+(?=\d+\.)/g, '\n').trim()
}

function onCloseView() {
  sessionStorage.removeItem(RESULT_VIEW_ONLY_KEY)
  router.push('/ip-console/hub')
}

function onReInput() {
  router.push('/ip-console/init')
}

function onExport() {
  // TODO: 导出报告
}

/** 矩阵「编辑」→ InitConfig 会在问卷草稿里带上 project_id，结果页确认时应 PUT 更新而非 POST 新建 */
function resolveExistingProjectId(f: Record<string, unknown>): number | string | null {
  const raw = f.project_id ?? f.projectId
  if (raw == null || raw === '') return null
  if (typeof raw === 'number' && Number.isFinite(raw)) return Math.trunc(raw)
  const s = String(raw).trim()
  if (!s) return null
  if (/^\d+$/.test(s)) {
    const n = Number(s)
    return Number.isFinite(n) ? n : null
  }
  return s
}

function draftTargetAudienceString(f: Record<string, unknown>): string | null {
  if (f.audienceTarget != null && String(f.audienceTarget).trim()) return String(f.audienceTarget).trim()
  const ta = f.targetAudience
  if (Array.isArray(ta)) return ta.filter((x) => typeof x === 'string' && x.trim()).join('、') || null
  if (typeof ta === 'string' && ta.trim()) return ta.trim()
  return null
}

function formDraftToInitShape(f: Record<string, unknown>, reportName: string): InitFormShape {
  const aud = draftTargetAudienceString(f)
  return {
    ipName: String(f.ipName ?? reportName ?? ''),
    industry: f.industry != null ? String(f.industry) : '',
    ipAge: f.ipAge != null ? String(f.ipAge) : '',
    ipCity:
      f.ipCity != null
        ? String(f.ipCity)
        : f.ipLocation != null
          ? String(f.ipLocation)
          : '',
    ipIdentity: f.ipIdentity != null ? String(f.ipIdentity) : '',
    experienceIntro:
      f.experienceIntro != null
        ? String(f.experienceIntro)
        : f.industryUnderstanding != null
          ? String(f.industryUnderstanding)
          : '',
    mainProducts:
      f.mainProducts != null
        ? String(f.mainProducts)
        : f.ipCurrentDoing != null
          ? String(f.ipCurrentDoing)
          : '',
    audienceTarget: aud ?? '',
    painPoints:
      f.painPoints != null
        ? String(f.painPoints)
        : f.targetAudiencePain != null
          ? String(f.targetAudiencePain)
          : '',
    advantages:
      f.advantages != null
        ? String(f.advantages)
        : f.industryDifferentView != null
          ? String(f.industryDifferentView)
          : '',
    customerFeedback: f.customerFeedback != null ? String(f.customerFeedback) : '',
    toneStyle: f.toneStyle != null ? String(f.toneStyle) : '',
    catchphrase: f.catchphrase != null ? String(f.catchphrase) : '',
  }
}

async function onEnterMatrix() {
  const r = report.value
  const f = formDraft.value
  const existingId = resolveExistingProjectId(f)
  const formShape = formDraftToInitShape(f, r.name || '')
  const payload: ProjectCreate = buildProjectCreateFromInitForm(formShape)
  creating.value = true
  try {
    if (existingId != null) {
      const updated = await updateProject(existingId, payload)
      const serverMsg =
        updated &&
        typeof updated === 'object' &&
        '__apiSuccessMsg' in updated &&
        typeof (updated as { __apiSuccessMsg?: unknown }).__apiSuccessMsg === 'string'
          ? (updated as { __apiSuccessMsg: string }).__apiSuccessMsg
          : ''
      ElMessage.success(serverMsg || '项目信息已更新')
    } else {
      await createProject(payload)
    }
    sessionStorage.removeItem(REPORT_STORAGE_KEY)
    sessionStorage.removeItem(RESULT_VIEW_ONLY_KEY)
    sessionStorage.removeItem(FORM_STORAGE_KEY)
    router.push('/ip-console/hub')
  } catch (e: unknown) {
    const msg = (e as Error)?.message || (existingId != null ? '更新项目失败' : '创建项目失败')
    ElMessage.error(msg)
  } finally {
    creating.value = false
  }
}
</script>

<template>
  <div class="result-page">
    <div class="result-content">
      <!-- Header -->
      <div class="result-header">
        <div class="header-left">
          <span class="status-badge">分析完成</span>
          <h1 class="report-title">IP 数字资产报告</h1>
          <p class="report-subtitle">基于您的输入，AI 已完成资产建模与研判</p>
        </div>
        <div class="header-actions">
          <button v-if="!isViewOnly" class="btn-outline" @click="onReInput">
            <el-icon :size="16"><RefreshLeft /></el-icon>
            返回修改
          </button>
          <button v-if="exportPptEnabled && !isViewOnly" class="btn-outline" @click="onExport">
            <el-icon :size="16"><Download /></el-icon>
            导出 PPT
          </button>
          <button v-if="isViewOnly" class="btn-primary" type="button" @click="onCloseView">返回</button>
          <button v-else class="btn-primary" :disabled="creating" @click="onEnterMatrix">
            {{
              creating
                ? (isUpdatingExisting ? '更新中...' : '创建中...')
                : (isUpdatingExisting ? '更新并开始创作' : '确认并开始创作')
            }}
            <el-icon v-if="!creating" :size="16"><DArrowRight /></el-icon>
          </button>
        </div>
      </div>

      <div class="result-grid">
        <!-- Left Col -->
        <div class="col-left">
          <div class="profile-card">
            <div class="profile-deco" />
            <div class="profile-inner">
              <div class="profile-header-row">
                <div class="profile-avatar">{{ profileFirstChar }}</div>
                <h2 class="profile-name">{{ report.name || '未命名 IP' }}</h2>
              </div>
              <div class="profile-tags">
                <span
                  v-for="(tag, i) in personaTags"
                  :key="tag"
                  class="tag"
                  :style="{ background: getTagColor(i).bg, color: getTagColor(i).color }"
                ># {{ tag }}</span>
              </div>
              <div class="profile-stats">
                <div class="stat-row">
                  <span class="stat-label">综合评分</span>
                  <span class="stat-value">{{ score }}/100</span>
                </div>
                <div class="stat-row">
                  <span class="stat-label">核心原型</span>
                  <span class="stat-value">{{ report.core_archetype || '—' }}</span>
                </div>
              </div>
            </div>
          </div>

          <div class="ai-judge-card">
            <div class="judge-header">
              <span class="judge-bar" />
              <span class="judge-label">一句话定位</span>
            </div>
            <p class="judge-text">"{{ report.one_line_intro || '—' }}"</p>
          </div>

          <div class="report-section">
            <h3 class="section-title"><span class="title-bar" />评分说明</h3>
            <p class="section-content">{{ formatNumberedContent(scoreReason) || '—' }}</p>
          </div>

          <div class="report-section">
            <h3 class="section-title"><span class="title-bar" />内容护城河 · 洞察</h3>
            <p class="section-content">{{ formatNumberedContent(contentMoat.insight) || '—' }}</p>
          </div>

          <div class="report-section">
            <h3 class="section-title"><span class="title-bar" />内容护城河 · 情感钩子</h3>
            <p class="section-content">{{ formatNumberedContent(contentMoat.emotional_hook) || '—' }}</p>
          </div>
        </div>

        <!-- Right Col -->
        <div class="col-right">
          <div class="report-section">
            <h3 class="section-title"><span class="title-bar" />语言指纹 · 语感建模</h3>
            <p class="section-content">{{ formatNumberedContent(languageFingerprint.tone_modeling) || '—' }}</p>
          </div>

          <div class="report-section">
            <h3 class="section-title"><span class="title-bar" />语言指纹 · 氛围</h3>
            <p class="section-content">{{ formatNumberedContent(languageFingerprint.atmosphere) || '—' }}</p>
          </div>

          <div class="report-section">
            <h3 class="section-title"><span class="title-bar" />商业潜力 · 爆款潜质</h3>
            <p class="section-content">{{ formatNumberedContent(businessPotential.viral_potential) || '—' }}</p>
          </div>

          <div class="report-section">
            <h3 class="section-title"><span class="title-bar" />商业潜力 · 红线</h3>
            <p class="section-content">{{ formatNumberedContent(businessPotential.red_lines) || '—' }}</p>
          </div>

          <div class="expert-card">
            <h3 class="strategy-title">
              <span class="title-bar" />
              AI 专家寄语
            </h3>
            <p class="expert-message">{{ formatNumberedContent(report.expert_message) || '—' }}</p>
          </div>
        </div>
      </div>
    </div>

    <!-- 创建中 Loading Overlay -->
    <Transition name="loading-fade">
      <div v-if="creating" class="creating-overlay">
        <div class="creating-engine">
          <div class="engine-core">
            <div class="engine-inner" />
            <div class="engine-ring engine-ring-1" />
            <div class="engine-ring engine-ring-2" />
          </div>
          <div class="engine-glow" />
        </div>
        <p class="creating-text">请耐心等待，SourceFire AI 引擎正在工作</p>
        <p class="creating-hint">数据量较大时可能需要较长时间，请勿关闭页面</p>
      </div>
    </Transition>
  </div>
</template>

<style scoped>
.result-page {
  min-height: calc(100vh - 112px);
  background: #f8fafc;
  /* 仅左右抵消 main-content 的 padding，避免上下负 margin 顶穿父级产生错位/透边 */
  margin: 0 -24px;
  padding: 48px 24px;
  box-sizing: border-box;
}

@media (max-width: 1024px) {
  .result-page {
    margin: 0 -16px;
  }
}

[data-theme='dark'] .result-page {
  background: #12141a;
}

.result-content {
  max-width: 1280px;
  margin: 0 auto;
}

.result-header {
  position: sticky;
  top: 0;
  z-index: 10;
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 24px;
  margin-bottom: 48px;
  padding: 24px 0;
  background: #f8fafc;
  border-bottom: 1px solid #e2e8f0;
}

[data-theme='dark'] .result-header {
  background: #12141a;
  border-bottom-color: rgba(255, 255, 255, 0.08);
}

.status-badge {
  display: inline-block;
  padding: 4px 12px;
  background: #ffedd5;
  color: #ea580c;
  font-size: 10px;
  font-weight: 900;
  text-transform: uppercase;
  letter-spacing: 0.1em;
  border-radius: 9999px;
  margin-bottom: 1rem;
}

.report-title {
  font-size: 3rem;
  font-weight: 900;
  letter-spacing: -0.05em;
  color: #0f172a;
  margin: 0;
}

[data-theme='dark'] .status-badge {
  background: rgba(234, 88, 12, 0.2);
  color: #fb923c;
}

[data-theme='dark'] .report-title {
  color: #f1f5f9;
}

.report-subtitle {
  font-size: 14px;
  font-weight: 700;
  color: #94a3b8;
  margin: 0.5rem 0 0 0;
}

[data-theme='dark'] .report-subtitle {
  color: #94a3b8;
}

.header-actions {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
  flex-shrink: 0;
}

.btn-outline {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 12px 24px;
  background: #fff;
  border: 1px solid #e2e8f0;
  border-radius: 24px;
  font-weight: 700;
  color: #475569;
  cursor: pointer;
  transition: all 0.2s;
}

.btn-outline:hover {
  background: #f8fafc;
}

.btn-primary {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 12px 32px;
  background: #ff6b3d;
  color: #fff;
  border: none;
  border-radius: 24px;
  font-weight: 700;
  cursor: pointer;
  transition: all 0.2s;
}

.btn-primary:hover {
  background: #ff5722;
  transform: scale(1.02);
}

[data-theme='dark'] .btn-outline {
  background: rgba(255, 255, 255, 0.04);
  border-color: rgba(255, 255, 255, 0.08);
  color: #e2e8f0;
}

[data-theme='dark'] .btn-primary {
  background: #ff6b3d;
}

.result-grid {
  display: grid;
  grid-template-columns: 1fr 2fr;
  gap: 32px;
}

@media (max-width: 1024px) {
  .result-grid {
    grid-template-columns: 1fr;
  }
}

.col-left {
  display: flex;
  flex-direction: column;
  gap: 24px;
}

.col-right {
  display: flex;
  flex-direction: column;
  gap: 24px;
}

.profile-card {
  background: #fff;
  border-radius: 24px;
  padding: 40px;
  border: 1px solid #f1f5f9;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.06);
  position: relative;
  overflow: hidden;
}

[data-theme='dark'] .profile-card {
  background: rgba(255, 255, 255, 0.04);
  border-color: rgba(255, 255, 255, 0.08);
}

.profile-deco {
  position: absolute;
  top: -40px;
  right: -40px;
  width: 160px;
  height: 160px;
  background: #fff7ed;
  border-radius: 50%;
  filter: blur(48px);
  opacity: 0.5;
}

.profile-inner {
  position: relative;
  z-index: 1;
}

.profile-header-row {
  display: flex;
  align-items: center;
  gap: 20px;
  margin-bottom: 24px;
}

.profile-avatar {
  width: 64px;
  height: 64px;
  flex-shrink: 0;
  background: linear-gradient(135deg, #ff6b3d 0%, #fb923c 100%);
  color: #fff;
  border-radius: 16px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.75rem;
  font-weight: 800;
}

.profile-name {
  font-size: 1.875rem;
  font-weight: 800;
  color: #0f172a;
  margin: 0;
}

[data-theme='dark'] .profile-name {
  color: #f1f5f9;
}

.profile-tags {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 8px;
  margin-bottom: 32px;
}

@media (max-width: 480px) {
  .profile-tags {
    grid-template-columns: repeat(2, 1fr);
  }
}

.tag {
  padding: 6px 12px;
  font-size: 11px;
  font-weight: 600;
  border-radius: 20px;
  overflow-wrap: break-word;
}

[data-theme='dark'] .tag {
  opacity: 0.95;
}

.profile-stats {
  padding-top: 24px;
  border-top: 1px solid #f1f5f9;
}

[data-theme='dark'] .profile-stats {
  border-color: rgba(255, 255, 255, 0.08);
}

.stat-row {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 12px;
  gap: 16px;
}

.stat-row:last-child {
  margin-bottom: 0;
}

.stat-row .stat-value {
  text-align: right;
  max-width: 60%;
}

.stat-label {
  font-size: 12px;
  font-weight: 800;
  color: #94a3b8;
  text-transform: uppercase;
}

.stat-value {
  font-size: 16px;
  font-weight: 700;
  color: #334155;
}

[data-theme='dark'] .stat-value {
  color: #e2e8f0;
}

.ai-judge-card {
  background: #0f172a;
  color: #fff;
  border-radius: 24px;
  padding: 32px;
  box-shadow: 0 25px 50px -12px rgba(0, 0, 0, 0.25);
}

.judge-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 16px;
}

.judge-bar {
  width: 6px;
  height: 16px;
  background: #ff6b3d;
  border-radius: 24px;
}

.judge-label {
  font-size: 10px;
  font-weight: 800;
  color: #ff6b3d;
  text-transform: uppercase;
  letter-spacing: 0.1em;
}

.judge-text {
  font-size: 16px;
  line-height: 1.7;
  color: #e2e8f0;
  font-weight: 500;
  margin: 0;
}

.report-section {
  background: #fff;
  border-radius: 24px;
  padding: 24px;
  border: 1px solid #f1f5f9;
}

[data-theme='dark'] .report-section {
  background: rgba(255, 255, 255, 0.04);
  border-color: rgba(255, 255, 255, 0.08);
}

.section-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 15px;
  font-weight: 700;
  color: #0f172a;
  margin: 0 0 12px 0;
}

[data-theme='dark'] .section-title {
  color: #f1f5f9;
}

.section-content {
  font-size: 15px;
  color: #64748b;
  line-height: 1.6;
  margin: 0;
  white-space: pre-line;
}

[data-theme='dark'] .section-content {
  color: #94a3b8;
}

.expert-card {
  background: #fff;
  border-radius: 24px;
  padding: 40px;
  border: 1px solid #f1f5f9;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.06);
}

[data-theme='dark'] .expert-card {
  background: rgba(255, 255, 255, 0.04);
  border-color: rgba(255, 255, 255, 0.08);
}

.strategy-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 1.25rem;
  font-weight: 700;
  color: #0f172a;
  margin: 0 0 24px 0;
}

[data-theme='dark'] .strategy-title {
  color: #f1f5f9;
}

.title-bar {
  width: 6px;
  height: 24px;
  background: #ff6b3d;
  border-radius: 24px;
}

.expert-message {
  font-size: 15px;
  color: #64748b;
  line-height: 1.8;
  margin: 0;
  white-space: pre-line;
}

[data-theme='dark'] .expert-message {
  color: #94a3b8;
}

/* 创建中 Loading Overlay - 引擎动效 */
.creating-overlay {
  position: fixed;
  inset: 0;
  z-index: 100;
  background: linear-gradient(135deg, #0f172a 0%, #1e293b 50%, #0f172a 100%);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
}

.creating-engine {
  position: relative;
  width: 140px;
  height: 140px;
  margin-bottom: 32px;
}

.engine-core {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
}

.engine-inner {
  width: 48px;
  height: 48px;
  background: linear-gradient(135deg, #ff6b3d 0%, #ff4500 50%, #ff6b3d 100%);
  border-radius: 50%;
  box-shadow: 0 0 40px rgba(255, 107, 61, 0.8);
  animation: engine-pulse 0.8s ease-in-out infinite;
}

.engine-ring {
  position: absolute;
  top: 50%;
  left: 50%;
  border: 3px solid transparent;
  border-top-color: #ff6b3d;
  border-right-color: rgba(255, 107, 61, 0.3);
  border-radius: 50%;
  transform-origin: center center;
}

.engine-ring-1 {
  width: 80px;
  height: 80px;
  margin: -40px 0 0 -40px;
  border-top-color: #ff6b3d;
  border-right-color: rgba(255, 107, 61, 0.4);
  animation: engine-orbit 1.2s linear infinite;
}

.engine-ring-2 {
  width: 110px;
  height: 110px;
  margin: -55px 0 0 -55px;
  border-top-color: #ff8f6b;
  border-right-color: rgba(255, 107, 61, 0.25);
  animation: engine-orbit 1.6s linear infinite reverse;
}

.engine-glow {
  position: absolute;
  inset: -20px;
  background: radial-gradient(circle, rgba(255, 107, 61, 0.15) 0%, transparent 70%);
  animation: engine-glow-pulse 1.5s ease-in-out infinite;
}

.creating-text {
  font-size: 18px;
  font-weight: 700;
  color: #fff;
  margin: 0 0 8px 0;
}

.creating-hint {
  font-size: 13px;
  color: #94a3b8;
  margin: 0;
}

@keyframes engine-orbit {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}

@keyframes engine-pulse {
  0%, 100% { transform: scale(1); box-shadow: 0 0 40px rgba(255, 107, 61, 0.8); }
  50% { transform: scale(1.1); box-shadow: 0 0 60px rgba(255, 107, 61, 1); }
}

@keyframes engine-glow-pulse {
  0%, 100% { opacity: 0.6; }
  50% { opacity: 1; }
}

.loading-fade-enter-active,
.loading-fade-leave-active {
  transition: opacity 0.4s ease;
}

.loading-fade-enter-from,
.loading-fade-leave-to {
  opacity: 0;
}
</style>
