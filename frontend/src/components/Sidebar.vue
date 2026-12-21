<script setup lang="ts">
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { brandLogoUrl } from '@/assets/brand/logoUrl'
import {
  User,
  DArrowLeft,
  DArrowRight,
  GoldMedal,
  TrendCharts,
  SwitchButton,
  View,
} from '@element-plus/icons-vue'
import NavIconUsers from '@/components/icons/NavIconUsers.vue'
import NavIconBrain from '@/components/icons/NavIconBrain.vue'
import { Scissors } from '@/icons/lucide'

interface UserInfo {
  nickname?: string
  avatar?: string
  level?: string
  [key: string]: unknown
}

interface LevelBadge {
  text: string
  class: string
}

interface Props {
  collapsed?: boolean
  userInfo?: UserInfo | null
  levelBadge?: LevelBadge
  menuOptions?: { key: string; label: string; icon: unknown; divided?: boolean }[]
  onMenuSelect?: (key: string) => void
}

const props = withDefaults(defineProps<Props>(), {
  collapsed: false,
  userInfo: null,
  levelBadge: undefined,
  menuOptions: () => [],
  onMenuSelect: () => {},
})

const emit = defineEmits<{
  'update:collapsed': [value: boolean]
}>()

const route = useRoute()
const router = useRouter()

const isCollapsed = computed({
  get: () => props.collapsed,
  set: (v) => emit('update:collapsed', v),
})

const toggleCollapse = () => {
  isCollapsed.value = !isCollapsed.value
}

const coreMenus: { path: string; title: string; icon: unknown; lucide?: boolean }[] = [
  { path: '/asset-center', title: '资产中心', icon: TrendCharts },
  { path: '/ip-console', title: '项目矩阵', icon: NavIconUsers },
  { path: '/test', title: 'Test', icon: View },
  { path: '/inspiration', title: '思维中枢', icon: NavIconBrain },
  { path: '/auto-edit', title: '自动剪辑', icon: Scissors, lucide: true },
]

const communityMenus: { path: string; title: string; icon: unknown }[] = []

const isActive = (path: string) => {
  return route.path === path || route.path.startsWith(path + '/')
}

const goTo = (path: string) => {
  if (path === '/ip-console') {
    try {
      const raw = localStorage.getItem('ip_console_projects')
      const projects = raw ? JSON.parse(raw) : []
      if (projects.length > 0) {
        router.push('/ip-console/hub')
        return
      }
    } catch (_) {}
  }
  router.push(path)
}
</script>

<template>
  <aside
    class="sidebar"
    :class="{ collapsed: isCollapsed }"
  >
    <div class="sidebar-header">
      <div class="logo" @click="goTo('/asset-center')">
        <div class="logo-icon-wrap">
          <img :src="brandLogoUrl" alt="SourceFire AI" class="logo-icon" />
        </div>
        <span v-show="!isCollapsed" class="logo-text">SourceFire AI</span>
      </div>
    </div>

    <nav class="sidebar-nav">
      <div class="nav-section">
        <div v-if="!isCollapsed" class="section-title section-title--split">
          <span class="section-title-zh">核心功能</span>
          <!-- <span class="section-title-en">Core System</span> -->
        </div>
        <div
          v-for="item in coreMenus"
          :key="item.path"
          class="nav-item"
          :class="{ active: isActive(item.path) }"
          @click="goTo(item.path)"
        >
          <el-icon v-if="!item.lucide" class="nav-icon"><component :is="item.icon" /></el-icon>
          <span v-else class="nav-icon nav-icon-lucide" aria-hidden="true">
            <component :is="item.icon" :size="18" :stroke-width="2" />
          </span>
          <span v-show="!isCollapsed">{{ item.title }}</span>
        </div>
      </div>

      <div v-if="communityMenus.length" class="nav-section">
        <div v-if="!isCollapsed" class="section-title">火源社区</div>
        <div
          v-for="item in communityMenus"
          :key="item.path"
          class="nav-item"
          :class="{ active: isActive(item.path) }"
          @click="goTo(item.path)"
        >
          <el-icon class="nav-icon"><component :is="item.icon" /></el-icon>
          <span v-show="!isCollapsed">{{ item.title }}</span>
        </div>
      </div>
    </nav>

    <div class="sidebar-footer">
      <!-- 图1：单卡整合头像 + 昵称/等级(现有 levelBadge 数据) + 收起 + 退出 -->
      <div class="user-console-card" :class="{ 'user-console-card--collapsed': isCollapsed }">
        <template v-if="!isCollapsed">
          <div class="u-avatar-wrap">
            <el-avatar :size="42" class="u-avatar-img" :src="userInfo?.avatar">
              <el-icon v-if="!userInfo?.avatar"><User /></el-icon>
            </el-avatar>
            <span v-if="levelBadge" :class="['u-honor-badge', levelBadge.class]" aria-hidden="true">
              <el-icon :size="9"><GoldMedal /></el-icon>
            </span>
          </div>
          <div class="u-info-text">
            <span class="u-name">{{ userInfo?.nickname || '体验用户' }}</span>
            <span :class="['u-level-badge', levelBadge?.class || 'level-badge-normal']">
              {{ levelBadge?.text || '普通用户' }}
            </span>
          </div>
          <div class="u-actions-group">
            <button
              type="button"
              class="btn-action-small btn-toggle-blue"
              title="收起侧边栏"
              @click="toggleCollapse"
            >
              <el-icon :size="16" class="btn-toggle-blue-icon"><DArrowLeft /></el-icon>
            </button>
            <button
              type="button"
              class="btn-action-small btn-logout-red"
              title="退出登录"
              @click.stop="onMenuSelect?.('logout')"
            >
              <el-icon :size="16"><SwitchButton /></el-icon>
            </button>
          </div>
        </template>
        <!-- 收起态：不展示头像，仅展示「弹出/展开」按钮 -->
        <button
          v-else
          type="button"
          class="user-console-pop-btn"
          title="展开侧边栏"
          aria-label="展开侧边栏"
          @click="toggleCollapse"
        >
          <el-icon :size="18"><DArrowRight /></el-icon>
        </button>
      </div>
    </div>
  </aside>
</template>

<style scoped>
.sidebar {
  position: fixed;
  left: 0;
  top: 0;
  bottom: 0;
  width: 256px;
  background: #0b0f19;
  display: flex;
  flex-direction: column;
  transition: width 0.2s;
  z-index: 100;
}

.sidebar.collapsed {
  width: 64px;
}

.sidebar.collapsed .sidebar-header {
  padding: 0px 14px;
  justify-content: center;
}

.sidebar.collapsed .logo {
  justify-content: center;
  margin-left: 0;
}

.sidebar.collapsed .sidebar-nav {
  padding: 16px 0;
}

.sidebar.collapsed .nav-section {
  display: flex;
  flex-direction: column;
  align-items: center;
}

.sidebar.collapsed .nav-item {
  justify-content: center;
  padding: 10px 0;
  width: calc(100% - 16px);
  margin: 0 8px 4px;
}

.sidebar.collapsed .nav-item .nav-icon {
  width: 24px;
  height: 24px;
}

.sidebar.collapsed .sidebar-footer {
  padding: 16px 14px;
  display: flex;
  justify-content: center;
}

.sidebar-header {
  display: flex;
  align-items: center;
  justify-content: flex-start;
  padding: 32px 10px 16px;
  min-height: 70px;
  /* border-bottom: 2px solid rgba(255, 255, 255, 0.05); */
  height: 70px;
}

.logo {
  margin-left:20px;
  display: flex;
  align-items: center;
  gap: 12px;
  cursor: pointer;
  background: transparent;
}

.logo-icon-wrap {
  width: 42px;
  height: 42px;
  border-radius: 10px;
  overflow: hidden;
  flex-shrink: 0;
  display: flex;
  align-items: center;
  justify-content: center;
}

.logo-icon {
  width: 36px;
  height: 36px;
  object-fit: contain;
  display: block;
}

.logo-text {
  color: #aa9988;
  font-size: 22px;
  font-weight: 900;
  line-height: 1;
  letter-spacing: -0.02em;
}

.collapse-btn {
  width: 28px;
  height: 28px;
  border: none;
  background: rgba(255, 255, 255, 0.08);
  color: #888888;
  border-radius: 6px;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
}

.collapse-btn:hover {
  background: rgba(255, 255, 255, 0.12);
  color: #bbbbbb;
}

.collapse-icon {
  font-size: 14px;
  font-weight: 600;
}

.sidebar-nav {
  flex: 1;
  padding: 0 16px 16px;
  overflow-y: auto;
}

.section-title {
  margin-top: 10px;
  color: #cbd5e1;
  font-size: 11px;
  font-weight: 800;
  text-transform: uppercase;
  letter-spacing: 0.12em;
  padding: 12px 16px 8px;
  margin-bottom: 0;
}

.section-title--split {
  display: flex;
  align-items: baseline;
  flex-wrap: wrap;
  gap: 6px 8px;
  text-transform: none;
  letter-spacing: normal;
}

.section-title--split .section-title-zh {
  font-size: 14px;
  font-weight: 800;
  letter-spacing: 0.06em;
  color: inherit;
}

.section-title--split .section-title-en {
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  color: #94a3b8;
  opacity: 0.95;
}

[data-theme='light'] .section-title--split .section-title-en {
  color: #94a3b8;
}

.nav-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 14px;
  color: #94a3b8;
  border-radius: 10px;
  cursor: pointer;
  transition: all 0.2s;
  position: relative;
  margin: 0 8px 4px;
  font-size: 14px;
  font-weight: 600;
  border: none;
  outline: none;
}

.nav-item .nav-icon {
  font-size: 18px;
  color: inherit;
  flex-shrink: 0;
  display: flex;
  align-items: center;
  justify-content: center;
}

.nav-item .nav-icon-lucide {
  width: 18px;
  height: 18px;
}

.nav-item:hover {
  color: #ffffff;
  background: rgba(255, 255, 255, 0.05);
}

.nav-item.active {
  color: #ffffff;
  background: #ff6b3d;
  box-shadow: none;
  outline: none;
}

.nav-item.active .nav-icon {
  color: #ffffff;
}

.nav-item:focus,
.nav-item:focus-visible {
  outline: none;
}

.sidebar-footer {
  padding: 16px;
  border-top: 5px solid rgba(255, 255, 255, 0.05);
  display: flex;
  flex-direction: column;
  gap: 0;
}

/* ========== 用户操作中心（图1 单卡） ========== */
.user-console-card {
  position: relative;
  background: rgba(30, 41, 59, 0.55);
  border: 1px solid rgba(71, 85, 105, 0.55);
  border-radius: 20px;
  padding: 10px 12px;
  display: flex;
  align-items: center;
  gap: 12px;
  transition:
    border-color 0.3s ease,
    box-shadow 0.3s ease,
    background 0.3s ease;
  box-shadow: 0 4px 15px -5px rgba(0, 0, 0, 0.25);
}

.user-console-card:hover {
  border-color: rgba(100, 116, 139, 0.75);
  box-shadow: 0 10px 25px -10px rgba(0, 0, 0, 0.35);
}

.user-console-card--collapsed {
  justify-content: center;
  padding: 8px;
}

.sidebar.collapsed .user-console-card--collapsed {
  border-color: transparent;
  background: transparent;
  box-shadow: none;
}

.sidebar.collapsed .user-console-card--collapsed:hover {
  border-color: rgba(71, 85, 105, 0.35);
  background: rgba(30, 41, 59, 0.35);
}

.u-avatar-wrap {
  position: relative;
  flex-shrink: 0;
}

.u-avatar-img :deep(img),
.u-avatar-img {
  border-radius: 12px !important;
}

.u-avatar-img {
  border: 2px solid rgba(15, 23, 42, 0.6) !important;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.2);
}

/* 荣誉标：头像右下角 */
.u-honor-badge {
  position: absolute;
  right: -4px;
  bottom: -4px;
  width: 18px;
  height: 18px;
  border-radius: 50%;
  background: linear-gradient(135deg, #ffd700, #f5a623);
  border: 2px solid #0b0f19;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  box-sizing: border-box;
}

.u-honor-badge.level-badge-svip {
  background: linear-gradient(135deg, #fbbf24, #f59e0b);
}

.u-honor-badge.level-badge-vip {
  background: linear-gradient(135deg, #94a3b8, #64748b);
}

.u-honor-badge.level-badge-normal {
  background: linear-gradient(135deg, #f97316, #ea580c);
}

.u-info-text {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.u-name {
  font-size: 14px;
  font-weight: 800;
  color: #f1f5f9;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.u-level-badge {
  font-size: 8px;
  font-weight: 900;
  color: #b45309;
  background: #fffbeb;
  border: 0.5px solid #fef3c7;
  padding: 1px 6px;
  border-radius: 4px;
  width: max-content;
  letter-spacing: 0.02em;
}

.u-level-badge.level-badge-svip {
  color: #92400e;
  background: #fffbeb;
  border-color: #fde68a;
}

.u-level-badge.level-badge-vip {
  color: #334155;
  background: #f1f5f9;
  border-color: #e2e8f0;
}

.u-level-badge.level-badge-normal {
  color: #9a3412;
  background: #ffedd5;
  border-color: #fed7aa;
}

.u-actions-group {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-shrink: 0;
}

.btn-action-small {
  width: 34px;
  height: 34px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.2s ease;
  cursor: pointer;
  padding: 0;
  box-sizing: border-box;
}

.btn-toggle-blue {
  border: 1.5px solid #3b82f6;
  color: #3b82f6;
  background: rgba(15, 23, 42, 0.4);
}

.btn-toggle-blue:hover {
  background: rgba(59, 130, 246, 0.15);
  transform: scale(1.05);
}

.btn-logout-red {
  border: 1.5px solid rgba(254, 202, 202, 0.35);
  color: #94a3b8;
  background: rgba(15, 23, 42, 0.4);
}

.btn-logout-red:hover {
  border-color: #ef4444;
  color: #ef4444;
  background: rgba(239, 68, 68, 0.12);
}

/* 收起态：弹出展开侧栏（双箭头向右，与收起按钮对称） */
.user-console-pop-btn {
  width: 40px;
  height: 40px;
  flex-shrink: 0;
  border-radius: 12px;
  border: 1.5px solid #3b82f6;
  color: #3b82f6;
  background: rgba(15, 23, 42, 0.55);
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 0;
  margin: 0;
  transition:
    background 0.2s ease,
    transform 0.2s ease,
    border-color 0.2s ease;
}

.user-console-pop-btn:hover {
  background: rgba(59, 130, 246, 0.2);
  transform: scale(1.05);
}

.user-console-pop-btn:focus-visible {
  outline: 2px solid #3b82f6;
  outline-offset: 2px;
}

/* .user-panel-power {
  margin-bottom: 16px;
} */

.power-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  /* margin-bottom: 8px; */
  font-size: 10px;
  font-weight: 700;
}

.power-label {
  color: #64748b;
  letter-spacing: 0.05em;
}

.power-value {
  color: #fff;
}

.power-total {
  color: #64748b;
  font-weight: 500;
}

/* ========== 浅色主题 ========== */
[data-theme='light'] .sidebar {
  background: #ffffff;
  border-right: 1px solid #e2e8f0;
}

[data-theme='light'] .sidebar-header {
  border-bottom-color: #f1f5f9;
}

[data-theme='light'] .logo-text {
  color: #1e293b;
}

[data-theme='light'] .collapse-btn {
  background: #f1f5f9;
  color: #64748b;
}

[data-theme='light'] .collapse-btn:hover {
  background: #e2e8f0;
  color: #475569;
}

[data-theme='light'] .section-title {
  color: #64748b;
}

[data-theme='light'] .nav-item {
  color: #64748b;
}

[data-theme='light'] .nav-item:hover {
  color: #1e293b;
  background: #f8fafc;
}

[data-theme='light'] .nav-item.active {
  color: #ffffff;
  background: #ff6b3d;
}

[data-theme='light'] .sidebar-footer {
  border-top-color: #f1f5f9;
}

[data-theme='light'] .user-console-card {
  background: #ffffff;
  border-color: #f1f5f9;
  box-shadow: 0 4px 15px -5px rgba(0, 0, 0, 0.06);
}

[data-theme='light'] .user-console-card:hover {
  border-color: #e2e8f0;
  box-shadow: 0 10px 25px -10px rgba(0, 0, 0, 0.08);
}

[data-theme='light'] .sidebar.collapsed .user-console-card--collapsed {
  background: transparent;
  box-shadow: none;
}

[data-theme='light'] .sidebar.collapsed .user-console-card--collapsed:hover {
  background: #f8fafc;
  border-color: #e2e8f0;
}

[data-theme='light'] .u-avatar-img {
  border-color: #ffffff !important;
}

[data-theme='light'] .u-honor-badge {
  border-color: #ffffff;
}

[data-theme='light'] .u-name {
  color: #1e293b;
}

[data-theme='light'] .btn-toggle-blue {
  background: #fff;
}

[data-theme='light'] .btn-toggle-blue:hover {
  background: #f0f7ff;
}

[data-theme='light'] .btn-logout-red {
  background: #fff;
}

[data-theme='light'] .btn-logout-red:hover {
  background: #fef2f2;
}

[data-theme='light'] .user-console-pop-btn {
  background: #ffffff;
}

[data-theme='light'] .user-console-pop-btn:hover {
  background: #f0f7ff;
}

[data-theme='light'] .power-label {
  color: #64748b;
}

[data-theme='light'] .power-value {
  color: #1e293b;
}

[data-theme='light'] .power-total {
  color: #94a3b8;
}
</style>
