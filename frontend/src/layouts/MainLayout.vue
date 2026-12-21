<script setup lang="ts">
import { ref, computed, onMounted, watch, nextTick } from 'vue'
import { useCountUp } from '@/composables/useCountUp'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import Sidebar from '@/components/Sidebar.vue'
import PageHud from '@/components/PageHud.vue'
import { providePageHud } from '@/composables/usePageHud'
import RechargeModal from '@/components/RechargeModal.vue'
import { useTheme } from '@/composables/useTheme'
import { useRechargeModal } from '@/composables/useRechargeModal'
import { useAuth } from '@/composables/useAuth'
import { getCurrentUser } from '@/api/auth'
import { getCoinStatistics } from '@/api/coin'
import {
  User,
  Key,
  Picture,
  SwitchButton,
  Sunny,
  Moon,
  TurnOff,
} from '@element-plus/icons-vue'

const collapsed = ref(false)
const showLogoutModal = ref(false)
const { theme, toggleTheme } = useTheme()
const { rechargeModalOpen } = useRechargeModal()
const route = useRoute()
const router = useRouter()
const { hudVisible } = providePageHud(route)
/** 创作工作区已有自己的首屏加载层，这里不再叠一层 */
const showPageHud = computed(() => hudVisible.value && !/\/ip-console\/workspace\//.test(route.path))
const mainContentRef = ref<HTMLElement | null>(null)

watch(() => route.path, async () => {
  await nextTick()
  if (mainContentRef.value) mainContentRef.value.scrollTop = 0
})
const { removeToken, getUserInfo, setUserInfo } = useAuth()

const userInfo = ref<{
  nickname?: string
  avatar?: string
  level?: string
  createTime?: string | number
  createdAt?: string | number
  registerTime?: string | number
  [key: string]: unknown
} | null>(null)

/** 统计数据：从 coin/statistics 接口获取 */
const statistics = ref<{ withDay?: number; totalContent?: number; [key: string]: unknown } | null>(null)

const totalOutputNum = computed(() => {
  const v = statistics.value?.totalContent ?? statistics.value?.total_output ?? userInfo.value?.totalContent ?? userInfo.value?.total_output ?? userInfo.value?.totalOutput
  return v != null ? Number(v) : 1284
})
const statHitRate = computed(() => {
  const v = userInfo.value?.hit_rate ?? userInfo.value?.hitRate
  return v != null ? Number(v) : '24.8'
})
const statAvgDuration = computed(() => {
  const v = userInfo.value?.avg_duration ?? userInfo.value?.avgDuration
  return v != null ? Number(v) : '12.5'
})

/** 等级徽章：code 使用 level_code，名称使用 level_name */
const levelBadge = computed(() => {
  const levelInfo = (userInfo.value?.levelInfo as Record<string, unknown> | undefined) ?? {}
  const code = String(
    userInfo.value?.level_code
      ?? userInfo.value?.level
      ?? levelInfo.code
      ?? 'normal',
  ).toLowerCase()
  const fallbackNameMap: Record<string, string> = {
    normal: '普通用户',
    vip: '黄金会员',
    svip: '铂金/钻石会员',
    max: '旗舰/至尊版',
  }
  const name = String(
    userInfo.value?.level_name
      ?? userInfo.value?.partner_status
      ?? userInfo.value?.partnerStatus
      ?? levelInfo.name
      ?? fallbackNameMap[code]
      ?? '普通用户',
  )
  if (code === 'svip' || code === 'max') return { text: name, class: 'level-badge-svip' }
  if (code === 'vip') return { text: name, class: 'level-badge-vip' }
  return { text: name, class: 'level-badge-normal' }
})

/** 已陪伴天数：优先从 coin/statistics 的 withDay 获取 */
const accompanyDays = computed(() => {
  const v = statistics.value?.withDay
  if (v != null) return Math.max(0, Number(v))
  const info = userInfo.value
  if (!info) return 0
  const raw =
    info.createTime ?? info.createdAt ?? info.registerTime ?? info.create_time ?? info.created_at
  if (!raw) return 0
  const ts = typeof raw === 'number' ? raw : new Date(String(raw)).getTime()
  if (Number.isNaN(ts)) return 0
  const diff = Date.now() - ts
  return Math.max(0, Math.floor(diff / (24 * 60 * 60 * 1000)))
})

/** 数字滚动动画 */
const displayAccompanyDays = useCountUp(accompanyDays, { duration: 800 })
const displayTotalOutput = useCountUp(totalOutputNum, { duration: 800 })

onMounted(async () => {
  const cached = getUserInfo()
  if (cached) userInfo.value = cached
  try {
    const res = (await getCurrentUser()) as unknown as { userInfo?: Record<string, unknown> }
    const info = res?.userInfo ?? res
    if (info) {
      userInfo.value = info as typeof userInfo.value
      setUserInfo(info)
    }
  } catch {
    // 保持缓存数据
  }
  try {
    const stats = (await getCoinStatistics()) as unknown as Record<string, unknown>
    if (stats) statistics.value = stats
  } catch {
    // 统计接口失败时使用 userInfo 或默认值
  }
})

const isWorkspaceFullBleed = computed(() =>
  route.matched.some((record) => record.meta.fullBleed === true) ||
  /\/ip-console\/workspace\//.test(route.path)
)

/** 项目矩阵页面（含 hub/init/result 等）隐藏顶部统计栏，内容区占满全屏 */
const isIPConsole = computed(() => /^\/ip-console/.test(route.path))

/** 算力充值页面隐藏顶部统计栏 */
const isPricing = computed(() => /^\/pricing/.test(route.path))

/** 运营集中营页面隐藏顶部统计栏 */
const isOperationKnowledge = computed(() => /^\/operation-knowledge/.test(route.path))

const userMenuOptions = computed(() => [
  { key: 'password', label: '修改密码', icon: Key },
  { key: 'avatar', label: '修改头像', icon: Picture },
  {
    key: 'theme',
    label: theme.value === 'dark' ? '切换为浅色' : '切换为深色',
    icon: theme.value === 'dark' ? Sunny : Moon,
    divided: true,
  },
  { key: 'logout', label: '退出登录', icon: SwitchButton, divided: true },
])

function onUserMenuSelect(key: string) {
  if (key === 'password') {
    ElMessage.info('修改密码功能开发中')
    return
  }
  if (key === 'avatar') {
    ElMessage.info('修改头像功能开发中')
    return
  }
  if (key === 'theme') {
    toggleTheme()
    return
  }
  if (key === 'logout') {
    showLogoutModal.value = true
  }
}

function handleLogoutConfirm() {
  showLogoutModal.value = false
  removeToken()
  router.push('/login')
}
</script>

<template>
  <div class="main-layout">
    <Sidebar
          v-if="!isWorkspaceFullBleed"
          v-model:collapsed="collapsed"
          :user-info="userInfo"
          :level-badge="levelBadge"
          :menu-options="userMenuOptions"
          :on-menu-select="onUserMenuSelect"
        />
    <div class="main-right" :class="{ 'sidebar-collapsed': collapsed, 'full-bleed': isWorkspaceFullBleed }">
      <!-- <header v-if="!isIPConsole && !isCompute && !isPricing && !isOperationKnowledge" class="top-bar">
        <div class="top-bar-stats">
          <div class="stat-item stat-accompany">
            <p class="stat-label">已陪伴您</p>
            <p class="stat-value">{{ displayAccompanyDays != null ? displayAccompanyDays : 0 }}<span class="stat-unit">天</span></p>
          </div>
          <div class="stat-item">
            <p class="stat-label">累计创作产出</p>
            <p class="stat-value">{{ (displayTotalOutput != null ? displayTotalOutput : 0).toLocaleString() }}<span class="stat-unit">次</span></p>
          </div>
          <div class="agent-badge">
          <span class="agent-dot"></span>
          <div class="agent-text-wrap">
            <span class="agent-line">火源AI引擎已准备就绪，随时等候您的调用</span>
          </div>
        </div>
        </div>
      </header> -->
      <main
          ref="mainContentRef"
          class="main-content"
          :class="{
            'sidebar-collapsed': collapsed,
            'main-content-full-bleed': isWorkspaceFullBleed || isPricing,
            'main-content-hud-lock': showPageHud,
          }"
        >
        <router-view v-slot="{ Component }">
          <component v-if="Component" :is="Component" />
        </router-view>
        <PageHud v-if="showPageHud" />
      </main>
    </div>

    <RechargeModal v-model="rechargeModalOpen" />

    <!-- 退出登录确认弹窗 -->
    <Teleport to="body">
      <div v-if="showLogoutModal" class="logout-modal-overlay" @click.self="showLogoutModal = false">
        <div class="logout-modal-panel">
          <div class="logout-modal-icon-box">
            <el-icon :size="32"><TurnOff /></el-icon>
          </div>
          <h2 class="logout-modal-title">确定要离开吗？</h2>
          <p class="logout-modal-desc">
            退出后将无法实时接收 AI 的创作建议。<br>
            您的灵感草稿已同步至云端，可随时再次登录。
          </p>
          <div class="logout-modal-actions">
            <button type="button" class="logout-btn-cancel" @click="showLogoutModal = false">取消</button>
            <button type="button" class="logout-btn-confirm" @click="handleLogoutConfirm">确定退出</button>
          </div>
        </div>
      </div>
    </Teleport>
  </div>
</template>

<style scoped>
.main-layout {
  display: flex;
  min-height: 100vh;
}

.main-right {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-width: 0;
  min-height: 0;
  height: 100vh;
  margin-left: 256px;
  transition: margin-left 0.2s;
}

.main-right.sidebar-collapsed {
  margin-left: 64px;
}

.main-right.full-bleed {
  margin-left: 0;
}

.top-bar {
  height: 80px;
  flex-shrink: 0;
  display: flex;
  align-items: center;
  gap: 24px;
  padding: 0 24px;
  border-bottom: 1px solid #e2e8f0;
  background: #ffffff;
}

.top-bar-stats {
  flex: 1;
  display: flex;
  align-items: center;
  gap: 48px;
  min-width: 0;
}

.stat-item {
  min-width: 0;
  display: flex;
  flex-direction: column;
}

.stat-item .stat-label {
  font-size: 10px;
  font-weight: 700;
  color: #94a3b8;
  text-transform: uppercase;
  letter-spacing: 0.1em;
  margin: 0 0 4px;
}

.stat-item .stat-value {
  display: flex;
  align-items: baseline;
  gap: 4px;
  font-size: 20px;
  font-weight: 700;
  color: #1e293b;
  letter-spacing: -0.025em;
  margin: 0;
  line-height: 1.2;
}

.stat-item .stat-unit {
  font-size: 10px;
  font-weight: 500;
  color: #94a3b8;
}

.agent-badge {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 16px;
  background: #f8fafc;
  border-radius: 12px;
  border: 1px solid #f1f5f9;
  font-size: 11px;
  font-weight: 600;
  color: #475569;
  flex-shrink: 0;
}

.agent-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #22c55e;
  flex-shrink: 0;
  animation: breathe-dot 2s ease-in-out infinite;
}

@keyframes breathe-dot {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.5; }
}

.agent-text-wrap {
  display: flex;
  flex-direction: column;
  gap: 2px;
  line-height: 1.3;
}

.agent-line {
  white-space: nowrap;
}

.main-content {
  flex: 1;
  min-height: 0;
  min-width: 0;
  position: relative;
  overflow-y: auto;
  overflow-x: hidden;
  /* 勿设 padding-top：滚动内容会绘入 padding 区，吸顶页头盖不住顶部「留白带」 */
  padding: 0 24px 24px;
  background: #ffffff;
  transition: background 0.2s;
  scrollbar-width: none;
}

/* 原 padding-top 改为首屏子元素 margin，避免滚动穿透 */
.main-content:not(.main-content-full-bleed) > *:first-child {
  margin-top: 24px;
}

@media (max-width: 1024px) {
  .main-content {
    padding: 0 16px 16px;
  }

  .main-content:not(.main-content-full-bleed) > *:first-child {
    margin-top: 16px;
  }
}

.main-content::-webkit-scrollbar {
  display: none;
}

.main-content.main-content-hud-lock {
  overflow: hidden;
}

.main-content.main-content-full-bleed {
  padding: 0;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.main-content.main-content-full-bleed > *:first-child {
  margin-top: 0;
}

[data-theme='dark'] .main-content {
  background: #12141a;
}

[data-theme='dark'] .top-bar {
  background: #1a1d29;
  border-bottom-color: rgba(255, 255, 255, 0.06);
}

[data-theme='dark'] .stat-item .stat-label {
  color: #6b7280;
}

[data-theme='dark'] .stat-item .stat-value {
  color: #f1f5f9;
}

[data-theme='dark'] .stat-item .stat-unit {
  color: #94a3b8;
}

[data-theme='dark'] .agent-badge {
  background: rgba(255, 255, 255, 0.08);
  color: #94a3b8;
}

/* 退出登录弹窗 - 与设计稿一致 */
.logout-modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  background: rgba(15, 23, 42, 0.4);
  backdrop-filter: blur(8px);
  z-index: 1000;
  display: flex;
  align-items: center;
  justify-content: center;
  animation: logoutModalFadeIn 0.3s ease;
}

.logout-modal-panel {
  width: 400px;
  background: white;
  border-radius: 32px;
  padding: 40px;
  box-shadow: 0 25px 70px -12px rgba(0, 0, 0, 0.25);
  border: 1px solid rgba(255, 255, 255, 0.8);
  text-align: center;
  position: relative;
  animation: logoutModalSlideUp 0.4s cubic-bezier(0.16, 1, 0.3, 1);
}

.logout-modal-icon-box {
  width: 64px;
  height: 64px;
  border-radius: 22px;
  background: #fff7ed;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #ff6b35;
  margin: 0 auto 24px;
  border: 1px solid #ffedd5;
}

.logout-modal-title {
  font-size: 22px;
  font-weight: 900;
  color: #0f172a;
  margin: 0 0 12px;
}

.logout-modal-desc {
  font-size: 14px;
  color: #94a3b8;
  line-height: 1.6;
  margin: 0 0 32px;
  padding: 0 10px;
}

.logout-modal-actions {
  display: flex;
  gap: 12px;
}

.logout-btn-cancel {
  flex: 1;
  padding: 14px;
  border-radius: 16px;
  border: 1px solid #e2e8f0;
  background: #f8fafc;
  color: #475569;
  font-weight: 800;
  font-size: 14px;
  cursor: pointer;
  transition: all 0.2s;
}

.logout-btn-cancel:hover {
  background: #f1f5f9;
}

.logout-btn-confirm {
  flex: 1;
  padding: 14px;
  border-radius: 16px;
  border: none;
  background: linear-gradient(135deg, #ff6b35 0%, #e85d2a 100%);
  color: white;
  font-weight: 800;
  font-size: 14px;
  cursor: pointer;
  box-shadow: 0 8px 16px rgba(255, 107, 53, 0.3);
  transition: all 0.2s;
}

.logout-btn-confirm:hover {
  transform: scale(1.02);
}

@keyframes logoutModalFadeIn {
  from { opacity: 0; }
  to { opacity: 1; }
}

@keyframes logoutModalSlideUp {
  from { opacity: 0; transform: translateY(30px) scale(0.95); }
  to { opacity: 1; transform: translateY(0) scale(1); }
}

</style>
