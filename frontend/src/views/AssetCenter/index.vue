<script setup lang="ts">
import { ref, computed, onMounted, watch } from 'vue'
import { usePageHudHold } from '@/composables/usePageHud'
import * as echarts from 'echarts'
import {
  getCoinStatistics,
  getCoinTransactions,
  getCoinConsumptionTrend,
  getCoinConsumptionByAgent,
} from '@/api/coin'
import { useCountUp } from '@/composables/useCountUp'
import {
  DataLine,
  Lightning,
  TrendCharts,
  Clock,
  PieChart,
  SuccessFilled,
  ChatDotRound,
  ArrowRight,
} from '@element-plus/icons-vue'

type TaskItem = {
  id: number | string
  type: '消耗' | '充值'
  status: '成功'
  agent: string
  name: string
  desc: string
  model: string
  amount: number
  before: number
  after: number
  time: string
}

type TrendPoint = {
  date: string
  amount: number
}

type UsagePoint = {
  name: string
  value: number
}

const trendChartRef = ref<HTMLElement | null>(null)
const usageChartRef = ref<HTMLElement | null>(null)
let trendChart: echarts.ECharts | null = null
let usageChart: echarts.ECharts | null = null

const remainTokensTarget = ref<number | null>(0)
const monthConsumeTarget = ref<number | null>(0)
const accompanyDaysTarget = ref<number | null>(0)
const totalOutputTarget = ref<number | null>(0)
const totalCallsTarget = ref<number | null>(0)

const displayRemainTokens = useCountUp(remainTokensTarget, { duration: 900 })
const displayMonthConsume = useCountUp(monthConsumeTarget, { duration: 900, decimals: 1 })
const displayAccompanyDays = useCountUp(accompanyDaysTarget, { duration: 900, decimals: 1 })
const displayTotalOutput = useCountUp(totalOutputTarget, { duration: 900 })
const displayTotalCalls = useCountUp(totalCallsTarget, { duration: 900 })

const tasks = ref<TaskItem[]>([])
const currentTaskTab = ref<'all' | 'consume' | 'recharge'>('all')
const taskPageNum = ref(1)
const taskPageSize = ref(10)
const taskTotal = ref(0)
const taskJumpPageInput = ref('1')

function formatNumber(num: number) {
  return num.toString().replace(/\B(?=(\d{3})+(?!\d))/g, ',')
}

function formatK(num: number) {
  if (num >= 10000) return `${(num / 1000).toFixed(1)}k`
  return formatNumber(Math.round(num))
}

const remainTokensText = computed(() => (displayRemainTokens.value == null ? '—' : formatNumber(displayRemainTokens.value)))
const monthConsumeText = computed(() => (displayMonthConsume.value == null ? '—' : formatK(displayMonthConsume.value)))
const accompanyDaysText = computed(() => (displayAccompanyDays.value == null ? '0' : String(Math.round(displayAccompanyDays.value))))
const totalOutputText = computed(() => (displayTotalOutput.value == null ? '0' : formatNumber(displayTotalOutput.value)))
const totalCallsText = computed(() => (displayTotalCalls.value == null ? '0' : formatNumber(displayTotalCalls.value)))
const trendRange = ref<7 | 30>(7)
const trendPoints = ref<TrendPoint[]>([])
const usagePoints = ref<UsagePoint[]>([])
const usageDistributionList = computed(() => {
  const list = usagePoints.value
  if (!list.length) {
    return [
      { name: '文案', amount: 45, percent: 45, color: getUsageColor(0) },
      { name: '选题', amount: 25, percent: 25, color: getUsageColor(1) },
      { name: '工具', amount: 20, percent: 20, color: getUsageColor(2) },
      { name: '其他', amount: 10, percent: 10, color: '#e9edf3' },
    ]
  }
  const total = list.reduce((sum, item) => sum + item.value, 0)
  return list.slice(0, 6).map((item, index) => {
    const percent = total > 0 ? Math.max(1, Math.round((item.value / total) * 100)) : 0
    return {
      name: item.name,
      amount: Math.round(item.value),
      percent,
      color: getUsageColor(index),
    }
  })
})
const taskTotalPages = computed(() => Math.max(1, Math.ceil(taskTotal.value / taskPageSize.value)))
const taskTypeParam = computed<'all' | 'consume' | 'recharge'>(() => (
  currentTaskTab.value === 'all' ? 'all' : currentTaskTab.value
))
const taskPageNumbers = computed(() => {
  const total = taskTotalPages.value
  const current = taskPageNum.value
  if (total <= 7) return Array.from({ length: total }, (_, i) => i + 1)
  if (current <= 4) return [1, 2, 3, 4, 5, -1, total]
  if (current >= total - 3) return [1, -1, total - 4, total - 3, total - 2, total - 1, total]
  return [1, -1, current - 1, current, current + 1, -1, total]
})

function formatTime(ts?: string) {
  if (!ts) return '--'
  const d = new Date(ts)
  if (Number.isNaN(d.getTime())) return '--'
  const year = d.getFullYear()
  const month = String(d.getMonth() + 1).padStart(2, '0')
  const day = String(d.getDate()).padStart(2, '0')
  const hour = String(d.getHours()).padStart(2, '0')
  const minute = String(d.getMinutes()).padStart(2, '0')
  const second = String(d.getSeconds()).padStart(2, '0')
  return `${year}-${month}-${day} ${hour}:${minute}:${second}`
}

function pickArrayPayload(input: unknown): Record<string, unknown>[] {
  if (Array.isArray(input)) return input as Record<string, unknown>[]
  if (!input || typeof input !== 'object') return []
  const obj = input as Record<string, unknown>
  const candidates = [obj.data, obj.list, obj.records, obj.items, obj.result]
  for (const item of candidates) {
    if (Array.isArray(item)) return item as Record<string, unknown>[]
    if (item && typeof item === 'object') {
      const nested = item as Record<string, unknown>
      const nestedCandidates = [nested.data, nested.list, nested.records, nested.items, nested.result]
      for (const sub of nestedCandidates) {
        if (Array.isArray(sub)) return sub as Record<string, unknown>[]
      }
    }
  }
  return []
}

function toTrendPoint(item: Record<string, unknown>): TrendPoint | null {
  const dateRaw = item.date ?? item.day ?? item.statDate ?? item.time
  const amountRaw = item.amount ?? item.value ?? item.consumeAmount ?? item.consumption
  const date = String(dateRaw ?? '').trim()
  const amount = Number(amountRaw ?? 0)
  if (!date || !Number.isFinite(amount)) return null
  return { date, amount: Math.max(0, amount) }
}

function toUsagePoint(item: Record<string, unknown>): UsagePoint | null {
  const nameRaw = item.agentName ?? item.name ?? item.label ?? item.agent
  const valueRaw = item.amount ?? item.value ?? item.consumeAmount ?? item.consumption
  const name = String(nameRaw ?? '').trim()
  const value = Number(valueRaw ?? 0)
  if (!name || !Number.isFinite(value) || value <= 0) return null
  return { name, value }
}

function formatTrendLabel(dateText: string): string {
  const d = new Date(dateText)
  if (Number.isNaN(d.getTime())) return dateText
  return `${String(d.getMonth() + 1).padStart(2, '0')}/${String(d.getDate()).padStart(2, '0')}`
}

function getUsageColor(index: number): string {
  const palette = ['#ff6b35', '#3b82f6', '#10b981', '#a855f7', '#14b8a6', '#f59e0b', '#ec4899', '#6366f1', '#22c55e']
  return palette[index % palette.length] ?? '#e9edf3'
}

function renderTrendChart() {
  if (!trendChart) return
  const points = trendPoints.value
  const fallback = [850, 940, 900, 920, 1150, 1180, 1175]
  const values = points.length ? points.map((x) => x.amount) : fallback
  const labels = points.length
    ? points.map((x) => formatTrendLabel(x.date))
    : ['周一', '周二', '周三', '周四', '周五', '周六', '周日']
  const minVal = Math.min(...values)
  const maxVal = Math.max(...values)
  const pad = Math.max(Math.round((maxVal - minVal) * 0.2), 10)
  const yMin = Math.max(0, minVal - pad)
  const yMax = maxVal + pad
  trendChart.setOption({
    xAxis: { data: labels },
    yAxis: {
      min: yMin,
      max: yMax,
    },
    series: [{ data: values }],
  })
}

function renderUsageChart() {
  if (!usageChart) return
  const points = usagePoints.value
  const fallback = [
    { value: 45, name: '文案' },
    { value: 25, name: '选题' },
    { value: 20, name: '工具' },
    { value: 10, name: '其他' },
  ]
  const data = (points.length ? points : fallback).map((item, index) => ({
    value: item.value,
    name: item.name,
    itemStyle: { color: getUsageColor(index) },
  }))
  usageChart.setOption({
    series: [{ data }],
  })
}

async function loadStats() {
  try {
    const res = (await getCoinStatistics()) as unknown as Record<string, unknown>
    const stats = (res.data as Record<string, unknown>) ?? res
    const withDay = Number(stats.withDay ?? 0)
    const totalContent = Number(stats.totalContent ?? 0)
    const monthConsumption = Number(stats.monthConsumption ?? 0)
    const balance = Number(stats.balance ?? 0)

    accompanyDaysTarget.value = Number.isFinite(withDay) ? Math.max(0, withDay) : 0
    totalOutputTarget.value = Number.isFinite(totalContent) ? Math.max(0, Math.floor(totalContent)) : 0
    monthConsumeTarget.value = Number.isFinite(monthConsumption) ? Math.max(0, monthConsumption) : 0
    remainTokensTarget.value = Number.isFinite(balance) ? Math.max(0, Math.floor(balance)) : 0
  } catch {
    accompanyDaysTarget.value = 0
    totalOutputTarget.value = 0
    monthConsumeTarget.value = 0
    remainTokensTarget.value = 0
  }
}

async function loadTasks() {
  try {
    const res = (await getCoinTransactions({
      pageNum: taskPageNum.value,
      pageSize: taskPageSize.value,
      log_type: taskTypeParam.value,
    })) as unknown as Record<string, unknown>
    const payload = ((res.data && typeof res.data === 'object')
      ? res.data
      : res) as Record<string, unknown>
    const listRaw = (payload.list ?? payload.records ?? payload.data ?? res.list ?? []) as Record<string, unknown>[]
    const list = Array.isArray(listRaw) ? listRaw : []
    const mapped = list
      .map((item, i) => {
        const amount = Number(item.amount ?? item.changeAmount ?? item.change_amount ?? item.delta ?? 0)
        if (Number.isNaN(amount) || amount === 0) return null
        const remark = String(item.remark ?? item.detail ?? item.description ?? 'AI任务')
        const model = String(item.model ?? item.aiModel ?? item.ai_model ?? 'SYSTEM')
        const agent = String(item.agentName ?? item.agent_name ?? item.agent ?? item.businessType ?? remark ?? '系统')
        const createdAt = String(item.createTime ?? item.create_time ?? item.createdAt ?? item.created_at ?? '')
        const before = Number(item.beforeBalance ?? item.balanceBefore ?? item.before ?? 0)
        const after = Number(item.afterBalance ?? item.balanceAfter ?? item.after ?? 0)
        return {
          id: (item.id ?? i) as number | string,
          type: amount > 0 ? '充值' : '消耗',
          status: '成功',
          agent,
          name: amount > 0 ? '算力充值' : 'AI任务消耗',
          desc: remark,
          model,
          amount,
          before: Number.isFinite(before) ? before : 0,
          after: Number.isFinite(after) ? after : 0,
          time: formatTime(createdAt),
        } as TaskItem
      })
      .filter((x): x is TaskItem => x != null)
    tasks.value = mapped
    const totalRaw = Number(payload.total ?? payload.totalCount ?? payload.count ?? mapped.length ?? 0)
    taskTotal.value = Number.isFinite(totalRaw) ? Math.max(0, totalRaw) : mapped.length
    const pageRaw = Number(payload.pageNum ?? payload.page ?? taskPageNum.value)
    taskPageNum.value = Number.isFinite(pageRaw) ? Math.min(taskTotalPages.value, Math.max(1, pageRaw)) : taskPageNum.value
    taskJumpPageInput.value = String(taskPageNum.value)
  } catch {
    tasks.value = []
    taskTotal.value = 0
  }
}

function goTaskPage(page: number) {
  const next = Math.min(taskTotalPages.value, Math.max(1, page))
  if (next === taskPageNum.value) return
  taskPageNum.value = next
  taskJumpPageInput.value = String(next)
  loadTasks()
}

function onTaskJumpPage() {
  const parsed = Number(taskJumpPageInput.value)
  if (!Number.isFinite(parsed)) {
    taskJumpPageInput.value = String(taskPageNum.value)
    return
  }
  goTaskPage(Math.round(parsed))
}

function initTrendChart() {
  if (!trendChartRef.value) return
  trendChart?.dispose()
  trendChart = echarts.init(trendChartRef.value)
  trendChart.setOption({
    grid: { left: 48, right: 20, top: 22, bottom: 38 },
    xAxis: {
      type: 'category',
      data: ['周一', '周二', '周三', '周四', '周五', '周六', '周日'],
      boundaryGap: false,
      axisTick: { show: false },
      axisLine: { lineStyle: { color: '#e2e8f0' } },
      axisLabel: { color: '#64748b', fontSize: 12, fontWeight: 700 },
    },
    yAxis: {
      type: 'value',
      min: 850,
      max: 1200,
      splitNumber: 6,
      axisLine: { show: false },
      axisTick: { show: false },
      axisLabel: { color: '#64748b', fontSize: 11, fontWeight: 700, formatter: (v: number) => v.toLocaleString() },
      splitLine: { lineStyle: { color: '#f1f5f9' } },
    },
    series: [{
      data: [850, 940, 900, 920, 1150, 1180, 1175],
      type: 'line',
      smooth: true,
      symbol: 'circle',
      symbolSize: 7,
      lineStyle: { color: '#ff6b35', width: 4 },
      itemStyle: { color: '#ffffff', borderColor: '#ff6b35', borderWidth: 2 },
      areaStyle: {
        color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
          { offset: 0, color: 'rgba(255, 107, 53, 0.16)' },
          { offset: 1, color: 'rgba(255, 107, 53, 0.02)' },
        ]),
      },
    }],
  })
  renderTrendChart()
}

function initUsageChart() {
  if (!usageChartRef.value) return
  usageChart?.dispose()
  usageChart = echarts.init(usageChartRef.value)
  usageChart.setOption({
    series: [{
      type: 'pie',
      radius: ['62%', '78%'],
      center: ['50%', '50%'],
      silent: true,
      label: { show: false },
      labelLine: { show: false },
      data: [],
      itemStyle: { borderRadius: 12, borderColor: '#fff', borderWidth: 4 },
    }],
  })
  renderUsageChart()
}

async function loadTrendAndUsage() {
  try {
    const [trendRes, usageRes] = await Promise.all([
      getCoinConsumptionTrend({ days: trendRange.value }),
      getCoinConsumptionByAgent({ days: trendRange.value }),
    ])
    const trendList = pickArrayPayload(trendRes)
      .map(toTrendPoint)
      .filter((x): x is TrendPoint => x != null)
      .sort((a, b) => new Date(a.date).getTime() - new Date(b.date).getTime())
    const usageList = pickArrayPayload(usageRes)
      .map(toUsagePoint)
      .filter((x): x is UsagePoint => x != null)
      .sort((a, b) => b.value - a.value)
    trendPoints.value = trendList
    usagePoints.value = usageList
    const usageTotal = usageList.reduce((sum, item) => sum + item.value, 0)
    if (usageTotal > 0) {
      totalCallsTarget.value = Math.round(usageTotal)
    }
    renderTrendChart()
    renderUsageChart()
  } catch (e) {
    trendPoints.value = []
    usagePoints.value = []
    renderTrendChart()
    renderUsageChart()
    console.warn('[AssetCenter] load trend/usage failed:', e)
  }
}

const releasePageHud = usePageHudHold()

onMounted(async () => {
  try {
    await Promise.all([loadStats(), loadTasks()])
    await loadTrendAndUsage()
    initTrendChart()
    initUsageChart()
  } finally {
    releasePageHud()
  }
})

watch(currentTaskTab, () => {
  taskPageNum.value = 1
  taskJumpPageInput.value = '1'
  loadTasks()
})
</script>

<template>
  <div class="asset-page dashboard-container asset-page-layout">
    <header class="header-area">
      <div class="header-flex">
        <div class="title-section">
          <h1 class="page-title">资产中心</h1>
          <div class="badge-group">
            <span class="tag-pill">Centre Asset</span>
          </div>
        </div>
        <div class="v-divider" role="presentation" />
        <div class="description-box">
          <span class="page-desc-line">资产是数据的沉淀，更是价值的起点。</span>
          <span class="page-desc-line">在这里，洞察每一份算力消耗背后的核心增长逻辑。</span>
        </div>
      </div>
      <!-- <div class="asset-balance-card">
        <div class="asset-balance-main">
          <p class="asset-balance-label">当前余额</p>
          <p class="asset-balance-value">{{ remainTokensText }} <span>SF COIN</span></p>
        </div>
        <button type="button" class="asset-export-btn">导出明细</button>
      </div> -->
    </header>

    <div class="asset-page-body">
    <section class="kpi-grid">
      <div class="kpi-card">
        <div class="kpi-icon icon-orange"><el-icon :size="20"><DataLine /></el-icon></div>
        <div class="kpi-value">
          <span class="kpi-num">{{ accompanyDaysText }}</span><span class="kpi-unit kpi-unit--zh">天</span>
        </div>
        <div class="kpi-label">SOURCEFIRE 已陪伴您</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-icon icon-blue"><el-icon :size="20"><Lightning /></el-icon></div>
        <div class="kpi-value">
          <span class="kpi-num">{{ totalOutputText }}</span><span class="kpi-unit kpi-unit--zh">次</span>
        </div>
        <div class="kpi-label">已累积创作产出</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-icon icon-green"><el-icon :size="20"><TrendCharts /></el-icon></div>
        <div class="kpi-value">
          <span class="kpi-num">{{ monthConsumeText }}</span><span class="kpi-unit kpi-unit--coin">SF COIN</span>
        </div>
        <div class="kpi-label">本月累计消耗</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-icon icon-purple"><el-icon :size="20"><Clock /></el-icon></div>
        <div class="kpi-value">
          <span class="kpi-num">{{ remainTokensText }}</span><span class="kpi-unit kpi-unit--coin">SF COIN</span>
        </div>
        <div class="kpi-label">剩余算力 (SF COIN)</div>
      </div>
    </section>

    <section class="charts-main-grid">
      <div class="premium-card">
        <div class="chart-header">
          <h3 class="chart-title"><el-icon><TrendCharts /></el-icon> 算力消耗趋势</h3>
          <div class="view-control">
            <span class="view-btn" :class="{ active: trendRange === 7 }" @click="trendRange = 7; loadTrendAndUsage()">近7天</span>
            <span class="view-btn" :class="{ active: trendRange === 30 }" @click="trendRange = 30; loadTrendAndUsage()">近30天</span>
          </div>
        </div>
        <div ref="trendChartRef" class="chart-canvas-box"></div>
      </div>
      <div class="premium-card">
        <div class="chart-header">
          <h3 class="chart-title"><el-icon><PieChart /></el-icon> 功能使用分布</h3>
        </div>
        <div class="usage-layout">
          <div class="chart-canvas-box chart-canvas-box-center usage-donut-wrap">
            <div ref="usageChartRef" class="chart-canvas-inner"></div>
            <div class="center-stat">
              <span class="center-stat-label">TOTAL SF COIN</span>
              <span class="center-stat-value">{{ totalCallsText }}</span>
            </div>
          </div>
          <div class="usage-list">
            <div v-for="item in usageDistributionList" :key="item.name" class="dist-item">
              <span class="dist-dot" :style="{ background: item.color }" />
              <div class="dist-main">
                <div class="dist-row">
                  <span class="dist-name">{{ item.name }}</span>
                  <span class="dist-amount">{{ item.amount }}</span>
                </div>
                <div class="dist-progress">
                  <span class="dist-progress-bar" :style="{ width: `${item.percent}%`, background: item.color }" />
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>

    <section class="premium-card task-card">
      <div class="task-head">
        <div class="task-tabs">
          <button type="button" class="task-tab" :class="{ active: currentTaskTab === 'all' }" @click="currentTaskTab = 'all'">全部明细</button>
          <button type="button" class="task-tab" :class="{ active: currentTaskTab === 'consume' }" @click="currentTaskTab = 'consume'">仅消耗</button>
          <button type="button" class="task-tab" :class="{ active: currentTaskTab === 'recharge' }" @click="currentTaskTab = 'recharge'">充值记录</button>
        </div>
      </div>
      <div class="task-timeline">
        <div v-for="task in tasks" :key="task.id" class="task-row">
          <div class="task-icon-box" :class="task.amount < 0 ? 'consume' : 'recharge'">
            <el-icon :size="20">
              <ChatDotRound v-if="task.amount < 0" />
              <Lightning v-else />
            </el-icon>
          </div>
          <div class="task-main">
            <div class="task-top">
              <span class="task-type">{{ task.type }}</span>
              <span class="status-badge">
                <el-icon><SuccessFilled /></el-icon>
                {{ task.status }}
              </span>
            </div>
            <div class="task-meta">
              <!-- <p>{{ task.amount < 0 ? 'AI对话消耗 - 智能体:' : '资产包到账 - 渠道:' }} <span class="em">{{ task.agent }}</span></p> -->
              <p>{{ task.amount < 0 ? '' : '' }} <span class="em">{{ task.agent }}</span></p>
              <i class="sep" />
              <p v-if="task.model !== 'SYSTEM'">模型: <span class="model">{{ task.model }}</span></p>
              <i v-if="task.model !== 'SYSTEM'" class="sep" />
              <div class="task-balance">
                变动前 <b>{{ formatNumber(Math.max(0, Math.floor(task.before))) }}</b>
                <el-icon><ArrowRight /></el-icon>
                变动后 <b class="after">{{ formatNumber(Math.max(0, Math.floor(task.after))) }}</b>
              </div>
            </div>
          </div>
          <div class="task-side">
            <div class="task-side-amount" :class="{ recharge: task.amount > 0 }">
              {{ task.amount > 0 ? '+' : '-' }}{{ formatNumber(Math.abs(task.amount)) }}
              <span>SF COIN</span>
            </div>
            <div class="task-side-time">{{ task.time }}</div>
          </div>
        </div>
        <div v-if="!tasks.length" class="task-empty">暂无任务记录</div>
      </div>
      <div class="task-pagination">
        <p class="task-pagination-info">共记 {{ taskTotal }} 记录</p>
        <div class="task-pagination-pages">
          <button type="button" class="page-btn" @click="goTaskPage(taskPageNum - 1)" :disabled="taskPageNum <= 1">‹</button>
          <template v-for="p in taskPageNumbers" :key="`${p}`">
            <span v-if="p === -1" class="page-dots">...</span>
            <button v-else type="button" class="page-btn" :class="{ active: p === taskPageNum }" @click="goTaskPage(p)">{{ p }}</button>
          </template>
          <button type="button" class="page-btn" @click="goTaskPage(taskPageNum + 1)" :disabled="taskPageNum >= taskTotalPages">›</button>
        </div>
        <div class="task-pagination-jump">
          跳至
          <input v-model="taskJumpPageInput" type="text" @keyup.enter="onTaskJumpPage" @blur="onTaskJumpPage">
          页
        </div>
      </div>
    </section>
<!-- 
    <footer class="asset-footer">
      <p class="asset-footer-text">致敬每一位疯狂到相信自己可以改变世界的人</p>
    </footer> -->
    </div>
  </div>
</template>

<style scoped>
.dashboard-container {
  width: 100%;
  max-width: none;
  margin: 0;
  padding: 0;
}

.asset-page {
  padding: 0;
}

/* 页头固定在上，仅下方 asset-page-body 滚动 */
.asset-page-layout {
  display: flex;
  flex-direction: column;
  min-height: 0;
  height: calc(100vh - 48px);
  max-height: calc(100vh - 48px);
  overflow: hidden;
  box-sizing: border-box;
}

.asset-page-body {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  overflow-x: hidden;
  scrollbar-width: none;
  -ms-overflow-style: none;
}

.asset-page-body::-webkit-scrollbar {
  display: none;
}

/* 页头：与项目矩阵 / 思维中枢统一 */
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
  /* 白底上需略深于 #f1f5f9，否则竖线几乎不可见 */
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

.asset-tag-muted {
  color: #cbd5e1;
  font-size: 12px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.08em;
}

.asset-balance-card {
  display: flex;
  align-items: center;
  gap: 24px;
  background: #fff;
  border: 1px solid #e2e8f0;
  border-radius: 16px;
  padding: 14px 16px;
  box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
}

.asset-balance-label {
  margin: 0 0 4px;
  color: #94a3b8;
  font-size: 10px;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  font-weight: 900;
}

.asset-balance-value {
  margin: 0;
  color: #0f172a;
  font-size: 24px;
  font-weight: 900;
  line-height: 1;
}

.asset-balance-value span {
  color: #cbd5e1;
  font-size: 10px;
  font-weight: 700;
  margin-left: 4px;
  text-transform: uppercase;
}

.asset-export-btn {
  border: none;
  background: #0f172a;
  color: #fff;
  border-radius: 12px;
  padding: 10px 18px;
  font-size: 12px;
  font-weight: 800;
  box-shadow: 0 10px 20px -12px rgba(15, 23, 42, 0.45);
  cursor: pointer;
}

.asset-export-btn:active {
  transform: scale(0.98);
}

.kpi-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 24px; margin-bottom: 24px; }
.kpi-card { background: #fff; border-radius: 24px; padding: 24px; border: 1px solid #f1f5f9; position: relative; overflow: hidden; }
.kpi-card::after { content: ''; position: absolute; right: -20px; bottom: -20px; width: 100px; height: 100px; background: #ff6b35; opacity: 0.03; border-radius: 50%; }
.kpi-icon { width: 44px; height: 44px; border-radius: 12px; display: flex; align-items: center; justify-content: center; margin-bottom: 5px; }
.icon-orange { background: #fff7ed; color: #ff6b35; }
.icon-blue { background: #eff6ff; color: #2563eb; }
.icon-green { background: #ecfdf5; color: #059669; }
.icon-purple { background: #f5f3ff; color: #7c3aed; }
.kpi-value {
  display: flex;
  align-items: baseline;
  flex-wrap: wrap;
  gap: 0 2px;
  margin-bottom: 4px;
  line-height: 1.15;
}
.kpi-num {
  font-size: 28px;
  font-weight: 900;
  color: #0f172a;
  letter-spacing: -0.02em;
}
/* 单位单独弱化、字号更小，与数字区分 */
.kpi-unit {
  line-height: 1;
}
.kpi-unit--zh {
  margin-left: 2px;
  font-size: 12px;
  font-weight: 600;
  color: #94a3b8;
}
.kpi-unit--coin {
  margin-left: 0.35em;
  font-size: 12px;
  font-weight: 700;
  color: #94a3b8;
  letter-spacing: 0.06em;
  text-transform: uppercase;
}
.kpi-label { font-size: 11px; font-weight: 700; color: #94a3b8; text-transform: uppercase; letter-spacing: 1px; }

.charts-main-grid { display: grid; grid-template-columns: 8fr 4fr; gap: 24px; margin-bottom: 24px; }
.premium-card { background: #fff; border-radius: 32px; border: 1px solid rgba(255, 255, 255, 0.8); box-shadow: 0 10px 30px -5px rgba(0, 0, 0, 0.02), 0 0 0 1px rgba(0,0,0,0.01); padding: 32px; }
.chart-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px; }
.chart-title { font-size: 18px; font-weight: 900; display: inline-flex; align-items: center; gap: 10px; color: #0f172a; margin: 0; }
.view-control { background: #f1f5f9; padding: 4px; border-radius: 12px; display: flex; gap: 4px; }
.view-btn { padding: 6px 14px; border-radius: 8px; font-size: 11px; font-weight: 800; color: #64748b; }
.view-btn.active { background: #fff; color: #ff6b35; box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05); }
.chart-canvas-box { height: 320px; width: 100%; position: relative; }
.chart-canvas-box-center { display: flex; align-items: center; justify-content: center; }
.chart-canvas-inner { width: 100%; height: 100%; }
.center-stat { position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; pointer-events: none; }
.center-stat-label { font-size: 10px; font-weight: 800; color: #94a3b8; letter-spacing: 0.08em; }
.center-stat-value { margin-top: 4px; font-size: 28px; line-height: 1; font-weight: 900; color: #0f172a; }
.usage-layout { display: flex; align-items: center; gap: 16px; min-height: 320px; }
.usage-donut-wrap { flex: 0 0 50%; height: 300px; }
.usage-list { flex: 1; display: flex; flex-direction: column; gap: 8px; }
.dist-item { display: flex; align-items: center; gap: 10px; }
.dist-dot { width: 8px; height: 8px; border-radius: 50%; flex-shrink: 0; }
.dist-main { flex: 1; min-width: 0; }
.dist-row { display: flex; align-items: baseline; justify-content: space-between; margin-bottom: 5px; gap: 8px; }
.dist-name { font-size: 12px; font-weight: 700; color: #334155; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.dist-amount { font-size: 14px; font-weight: 700; color: #94a3b8; flex-shrink: 0; }
.dist-progress { height: 4px; border-radius: 999px; background: #e2e8f0; overflow: hidden; }
.dist-progress-bar { display: block; height: 100%; border-radius: 999px; transition: width 0.5s ease; }

.task-card { padding: 0; overflow: hidden; }
.task-head { display: flex; align-items: center; justify-content: space-between; gap: 24px; padding: 24px 40px; border-bottom: 1px solid #f8fafc; background: #fdfefe; }
.task-tabs { display: flex; align-items: center; gap: 0; padding: 6px; border-radius: 16px; background: rgba(241, 245, 249, 0.6); }
.task-tab { border: none; background: transparent; color: #64748b; font-size: 14px; font-weight: 900; padding: 8px 24px; border-radius: 12px; cursor: pointer; transition: all 0.2s; }
.task-tab.active { background: #fff; color: #0f172a; box-shadow: 0 2px 8px rgba(15, 23, 42, 0.08); }
.task-timeline { display: flex; flex-direction: column; gap: 2px; padding: 16px; min-height: 400px; }
.task-row { display: flex; align-items: flex-start; gap: 20px; padding: 12px 12px; border-radius: 12px; border: 1px solid transparent; transition: 0.3s; }
.task-row:hover { background: #fbfcfe; border-color: #e2e8f0; transform: translateX(8px); box-shadow: 4px 10px 20px -10px rgba(0,0,0,0.05); }
.task-icon-box { width: 48px; height: 48px; border-radius: 14px; border: 1px solid rgba(0,0,0,0.03); display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
.task-icon-box.consume { color: #ff6b35; background: rgba(255, 107, 53, 0.08); }
.task-icon-box.recharge { color: #10b981; background: rgba(16, 185, 129, 0.1); }
.task-main { flex: 1; min-width: 0; }
.task-top { display: flex; align-items: center; gap: 10px; margin-bottom: 10px; }
.task-type { font-size: 17px; font-weight: 900; color: #0f172a; line-height: 1; }
.status-badge { display: inline-flex; align-items: center; gap: 4px; color: #059669; background: #ecfdf5; border: 1px solid rgba(187, 247, 208, 0.5); border-radius: 6px; font-size: 10px; font-weight: 800; padding: 2px 8px; letter-spacing: 0.02em; }
.task-meta { display: flex; align-items: center; flex-wrap: wrap; gap: 8px; color: #64748b; font-size: 13px; font-weight: 500; }
.task-meta .em { color: #1e293b; font-weight: 800; }
.task-meta .model { display: inline-block; background: #f1f5f9; color: #475569; border-radius: 6px; padding: 1px 8px; font-size: 10px; font-weight: 900; text-transform: uppercase; letter-spacing: 0.04em; }
.task-meta .sep { width: 1px; height: 12px; background: #e2e8f0; display: inline-block; }
.task-balance { display: inline-flex; align-items: center; gap: 6px; background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px; padding: 2px 10px; font-size: 11px; color: #94a3b8; font-weight: 700; }
.task-balance b { color: #64748b; }
.task-balance .after { color: #0f172a; }
.task-side { flex-shrink: 0; text-align: right; min-width: 168px; }
.task-side-amount { font-size: 24px; font-weight: 900; color: #ff6b35; line-height: 1; letter-spacing: -0.02em; }
.task-side-amount.recharge { color: #10b981; }
.task-side-amount span { font-size: 14px; color: #cbd5e1; font-weight: 800; margin-left: 4px; text-transform: uppercase; }
.task-side-time { margin-top: 6px; font-size: 11px; color: #94a3b8; font-weight: 700; letter-spacing: 0.1em; text-transform: uppercase; }
.task-empty { padding: 24px 0; text-align: center; color: #94a3b8; font-size: 14px; }
.task-pagination { padding: 32px 40px; border-top: 1px solid #f1f5f9; background: rgba(248, 250, 252, 0.4); display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; }
.task-pagination-info { margin: 0; font-size: 12px; font-weight: 800; color: #94a3b8; letter-spacing: 0.2em; }
.task-pagination-pages { display: flex; align-items: center; gap: 8px; }
.page-btn { width: 36px; height: 36px; border-radius: 10px; border: 1px solid #e2e8f0; background: #fff; color: #64748b; font-size: 13px; font-weight: 700; cursor: pointer; }
.page-btn.active { border-color: #ff6b35; color: #ff6b35; box-shadow: 0 4px 12px rgba(255, 107, 53, 0.16); }
.page-btn:disabled { opacity: 0.45; cursor: not-allowed; }
.page-dots { color: #cbd5e1; font-weight: 800; padding: 0 4px; }
.task-pagination-jump { display: inline-flex; align-items: center; gap: 8px; color: #94a3b8; font-size: 12px; font-weight: 700; }
.task-pagination-jump input { width: 38px; height: 30px; border: 1px solid #e2e8f0; border-radius: 8px; text-align: center; font-size: 12px; font-weight: 700; color: #0f172a; outline: none; }

.asset-footer {
  margin-top: 24px;
  padding: 20px 0 0;
  border-top: 1px solid #f1f5f9;
  opacity: 0.32;
  text-align: center;
}

.asset-footer-text {
  margin: 0;
  font-size: 11px;
  font-weight: 900;
  color: #0f172a;
  letter-spacing: 0.35em;
  text-transform: uppercase;
}

@media (max-width: 1200px) {
  .kpi-grid { grid-template-columns: repeat(2, 1fr); }
  .charts-main-grid { grid-template-columns: 1fr; }
  .usage-layout { min-height: auto; }
  .usage-donut-wrap { flex-basis: 42%; height: 260px; }
}

@media (max-width: 1024px) {
  .asset-page-layout {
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

  .usage-layout {
    flex-direction: column;
    align-items: stretch;
    gap: 8px;
  }

  .usage-donut-wrap {
    flex-basis: auto;
    height: 220px;
  }

  .task-head {
    flex-direction: column;
    align-items: stretch;
  }

  .task-row {
    padding: 16px;
    border-radius: 16px;
  }

  .task-side-amount {
    font-size: 20px;
  }
}
</style>
