<script setup lang="ts">
import { onMounted } from 'vue'
import { usePageHudHold } from '@/composables/usePageHud'
import { useRouter } from 'vue-router'
import { FolderAdd, StarFilled, CirclePlusFilled, CircleCheck } from '@element-plus/icons-vue'

const router = useRouter()
usePageHudHold(true)

// 预加载配置页，避免点击时卡顿
function preloadInitConfig() {
  import('./InitConfig.vue')
}

onMounted(() => {
  preloadInitConfig()
})

function onInitProject() {
  router.push('/ip-console/init')
}
</script>

<template>
  <div class="ip-console-page">
    <div class="ip-console-content">
      <div class="content-inner">
        <!-- 引导插图 -->
        <div class="illustration-wrap">
          <div class="icon-box">
            <el-icon :size="64"><FolderAdd /></el-icon>
          </div>
          <div class="deco-sparkle">
            <el-icon :size="24"><StarFilled /></el-icon>
          </div>
          <div class="deco-blur" />
        </div>

        <h1 class="title">开启你的第一个 IP 矩阵项目</h1>
        <p class="desc">
          SourceFire 已经为你准备好了所有自动化工具。
        </p>
        <p class="desc1">
          只需创建一个项目，即可开始配置你的 AI 运营官。
        </p>

        <div class="actions">
          <button
            class="pulse-button primary-btn"
            @mouseenter="preloadInitConfig"
            @click="onInitProject"
          >
            <el-icon :size="24"><CirclePlusFilled /></el-icon>
            立即初始化项目
          </button>

          <div class="info-cards">
            <div class="info-card">
              <el-icon :size="20" class="card-icon"><CircleCheck /></el-icon>
              <h4>独立环境</h4>
              <p>每个项目拥有独立的存储空间</p>
            </div>
            <div class="info-card">
              <el-icon :size="20" class="card-icon"><CircleCheck /></el-icon>
              <h4>多平台适配</h4>
              <p>支持抖音、小红书、视频号</p>
            </div>
          </div>
        </div>
      </div>

      <!-- 背景装饰：火焰图标 -->
      <div class="bg-deco" aria-hidden="true">
        <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="currentColor">
          <path d="M12 23a7.5 7.5 0 0 0 7.5-7.5c0-.866-.23-1.697-.5-2.47q-2.5 2.47-3.8 2.47c3.995-7 1.8-10-4.2-14c.5 5-2.796 7.274-4.138 8.537A7.5 7.5 0 0 0 12 23m.71-17.765c3.241 2.75 3.257 4.887.753 9.274c-.761 1.333.202 2.991 1.737 2.991c.688 0 1.384-.2 2.119-.595a5.5 5.5 0 1 1-9.087-5.412c.126-.118.765-.685.793-.71c.424-.38.773-.717 1.118-1.086c1.23-1.318 2.114-2.78 2.566-4.462"/>
        </svg>
      </div>
    </div>
  </div>
</template>

<style scoped>
.ip-console-page {
  min-height: calc(100vh - 112px);
  background: #f8fafc;
  margin: -24px;
  padding: 24px;
}

[data-theme='dark'] .ip-console-page {
  background: #12141a;
}

.ip-console-content {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 48px 24px;
  min-height: calc(100vh - 64px);
  position: relative;
}

.content-inner {
  max-width: 672px;
  width: 100%;
  text-align: center;
}

.illustration-wrap {
  position: relative;
  display: inline-block;
  margin-bottom: 40px;
}

.icon-box {
  width: 128px;
  height: 128px;
  background: #fff;
  border-radius: 24px;
  box-shadow: 0 25px 50px -12px rgba(0, 0, 0, 0.25);
  display: flex;
  align-items: center;
  justify-content: center;
  color: #cbd5e1;
  position: relative;
  z-index: 10;
  border: 1px solid #f1f5f9;
}

[data-theme='dark'] .icon-box {
  background: rgba(255, 255, 255, 0.06);
  border-color: rgba(255, 255, 255, 0.08);
  color: #64748b;
}

.deco-sparkle {
  position: absolute;
  top: -16px;
  right: -16px;
  width: 48px;
  height: 48px;
  background: #fed7aa;
  color: #ea580c;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  animation: bounce 2s infinite;
}

.deco-blur {
  position: absolute;
  bottom: -24px;
  left: -24px;
  width: 80px;
  height: 80px;
  background: #dbeafe;
  border-radius: 50%;
  mix-blend-mode: multiply;
  filter: blur(24px);
  opacity: 0.7;
  animation: pulse 2s infinite;
}

[data-theme='dark'] .deco-blur {
  background: rgba(59, 130, 246, 0.3);
}

@keyframes bounce {
  0%, 100% { transform: translateY(0); }
  50% { transform: translateY(-8px); }
}

@keyframes pulse {
  0%, 100% { opacity: 0.7; }
  50% { opacity: 0.4; }
}

.title {
  font-size: 2.25rem;
  font-weight: 800;
  color: #0f172a;
  margin-bottom: 16px;
  letter-spacing: -0.025em;
}

[data-theme='dark'] .title {
  color: #f1f5f9;
}

.desc,
.desc1 {
  color: #64748b;
  font-size: 1.125rem;
  max-width: 28rem;
  margin-left: auto;
  margin-right: auto;
  line-height: 1.6;
}

.desc1 {
  margin-bottom: 48px;
}

[data-theme='dark'] .desc,
[data-theme='dark'] .desc1 {
  color: #94a3b8;
}

.actions {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 24px;
}

.pulse-button {
  position: relative;
}

.pulse-button::after {
  content: '';
  position: absolute;
  inset: -4px;
  border-radius: 24px;
  border: 2px solid #ff6b3d;
  animation: pulse-ring 2s infinite;
  opacity: 0;
}

@keyframes pulse-ring {
  0% { transform: scale(1); opacity: 0.5; }
  100% { transform: scale(1.1); opacity: 0; }
}

.primary-btn {
  display: inline-flex;
  align-items: center;
  gap: 12px;
  background: #ff6b3d;
  color: #fff;
  padding: 20px 48px;
  border-radius: 24px;
  font-size: 1.125rem;
  font-weight: 800;
  border: none;
  cursor: pointer;
  box-shadow: 0 25px 50px -12px rgba(255, 107, 61, 0.3);
  transition: transform 0.2s;
}

.primary-btn:hover {
  transform: scale(1.05);
}

.primary-btn:active {
  transform: scale(0.95);
}

.info-cards {
  display: flex;
  align-items: stretch;
  gap: 32px;
  padding-top: 32px;
  margin-top: 16px;
  border-top: 1px solid #e2e8f0;
  width: 100%;
}

[data-theme='dark'] .info-cards {
  border-color: rgba(255, 255, 255, 0.08);
}

.info-card {
  flex: 1;
  text-align: left;
  padding: 24px;
  border-radius: 24px;
  background: #fff;
  border: 1px solid #f1f5f9;
}

[data-theme='dark'] .info-card {
  background: rgba(255, 255, 255, 0.04);
  border-color: rgba(255, 255, 255, 0.08);
}

.card-icon {
  color: #ff6b3d;
  margin-bottom: 8px;
}

.info-card h4 {
  font-weight: 700;
  color: #1e293b;
  font-size: 0.875rem;
  margin: 0 0 4px 0;
}

[data-theme='dark'] .info-card h4 {
  color: #e2e8f0;
}

.info-card p {
  font-size: 0.75rem;
  color: #94a3b8;
  margin: 0;
}

[data-theme='dark'] .info-card p {
  color: #64748b;
}

.bg-deco {
  position: fixed;
  top: 80px;
  right: 48px;
  width: 200px;
  height: 200px;
  color: #e2e8f0;
  opacity: 0.2;
  pointer-events: none;
}

[data-theme='dark'] .bg-deco {
  color: #334155;
}

.bg-deco svg {
  width: 100%;
  height: 100%;
}
</style>
