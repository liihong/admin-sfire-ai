<template>
  <div class="login-page">
    <div id="canvas-container" class="canvas-container">
      <UniverseBackground />
    </div>

    <div class="glow-orange" />
    <div class="glow-blue" />

    <div class="main-wrap">
      <!-- 左侧品牌展示区 -->
      <div class="left-brand">
        <div class="brand-row">
          <img :src="brandLogoUrl" alt="SourceFire AI" class="logo-img" />
          <h2 class="brand-name">SourceFire AI</h2>
        </div>

        <div class="slogan-block">
          <div class="slogan-inner">
            <h3 class="slogan-title">
              星星之火<br />
              <span class="text-gradient">可以燎原</span>
            </h3>
            <div class="slogan-underline" />
          </div>

          <div class="desc-wrap">
            <p class="desc-p">
              SourceFire 汇聚每一个细微的运营灵感，<br />
              通过 <span class="desc-ai">AI 矩阵</span> 引爆全网声量。
            </p>
          </div>
        </div>
      </div>

      <!-- 右侧登录卡片 -->
      <div class="right-card-wrap">
        <div class="glass-card">
          <!-- Tab：账号 / 扫码（仅本地开发；线上 production 构建不展示） -->
          <div v-if="!isProductionBuild" class="tabs-row">
            <button
              type="button"
              class="tab-btn"
              :class="{ 'tab-active': activeTab === 'account' }"
              @click="activeTab = 'account'"
            >
              账号登录
            </button>
            <button
              type="button"
              class="tab-btn"
              :class="{ 'tab-active': activeTab === 'qrcode' }"
              @click="activeTab = 'qrcode'"
            >
              二维码登录
            </button>
          </div>

          <!-- 账号登录表单（仅本地开发且选中「账号登录」；线上不出现） -->
          <div
            v-if="!isProductionBuild && activeTab === 'account'"
            class="account-form"
            @keydown.enter.prevent="handleLogin"
          >
            <div class="field">
              <label class="field-label">{{ accountFieldLabel }}</label>
              <input
                v-model="account"
                type="text"
                :placeholder="accountFieldPlaceholder"
                class="input-dark"
                :maxlength="accountFieldMaxLen"
                autocomplete="username"
              />
            </div>

            <div class="field">
              <div class="field-label-row">
                <label class="field-label">密码</label>
                <button type="button" class="link-forgot">找回密码?</button>
              </div>
              <input
                v-model="password"
                type="password"
                placeholder="请输入密码"
                class="input-dark"
                autocomplete="current-password"
              />
            </div>

            <button
              type="button"
              class="submit-btn"
              :disabled="loading"
              @click="handleLogin"
            >
              {{ loading ? '登录中...' : '进入工作空间' }}
            </button>
          </div>

          <!-- 二维码登录：线上 production 仅此；本地开发需在「二维码登录」Tab -->
          <div v-if="isProductionBuild || activeTab === 'qrcode'" class="qrcode-section">
            <div class="qr-placeholder">
              <div class="qr-inner">
                <template v-if="qrcodeLoading">
                  <span class="qr-text">加载中...</span>
                </template>
                <template v-else-if="qrcodeExpired">
                  <div class="qr-expired">
                    <span class="qr-expired-text">二维码已过期</span>
                    <button type="button" class="qr-refresh-btn" @click="loadQrcode">点击刷新</button>
                  </div>
                </template>
                <template v-else-if="qrcodeImageUrl">
                  <img :src="qrcodeImageUrl" alt="扫码登录" class="qr-img" />
                </template>
                <template v-else>
                  <span class="qr-text">Scan to Login</span>
                </template>
              </div>
            </div>
            <p class="qr-desc">
              使用 <span class="qr-highlight">SourceFire App</span> 扫码<br />
              或微信扫一扫快捷登入
            </p>
          </div>
        </div>
      </div>
    </div>

    <!-- 底部版权 -->
    <div class="footer-copy">
      <p>© 2026 SourceFire AI Matrix System. All Rights Reserved.</p>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, watch, onMounted, onBeforeUnmount } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import md5 from 'js-md5'
import { useAuth } from '@/composables/useAuth'
import { clientAccountLogin, generateQrcode, checkQrcodeStatus } from '@/api/auth'
import { brandLogoUrl } from '@/assets/brand/logoUrl'
import UniverseBackground from '@/components/UniverseBackground.vue'

const router = useRouter()
const route = useRoute()
const { setToken, setUserInfo } = useAuth()

/**
 * 线上：`vite build` 产出为 true，登录页只渲染二维码（无账号/密码、无 Tab）。
 * 本地：`npm run dev` 为 false，可切换账号登录与二维码登录。
 */
const isProductionBuild = import.meta.env.PROD
const activeTab = ref<'account' | 'qrcode'>(isProductionBuild ? 'qrcode' : 'account')
const account = ref('')
const password = ref('')
const loading = ref(false)

/** 开发环境密码登录表单独用：与线上扫码区分，文案统一为「账号」，避免误显「手机号」 */
const accountFieldLabel = '账号'
const accountFieldPlaceholder = '请输入账号'
const accountFieldMaxLen = 64

// 二维码登录
const qrcodeTicket = ref<string | null>(null)
const qrcodeImageUrl = ref<string>('')
const qrcodeLoading = ref(false)
const qrcodeExpired = ref(false)
let pollTimer: ReturnType<typeof setInterval> | null = null
let expireTimer: ReturnType<typeof setTimeout> | null = null
const DEFAULT_QRCODE_TTL_SECONDS = 600

async function loadQrcode() {
  qrcodeTicket.value = null
  qrcodeImageUrl.value = ''
  qrcodeExpired.value = false
  qrcodeLoading.value = true
  stopPolling()
  try {
    const res = await generateQrcode()
    const sceneStr = res?.scene_str
    if (!sceneStr) {
      ElMessage.error('获取二维码失败')
      return
    }
    qrcodeTicket.value = sceneStr
    if (res?.qrcode_url) {
      qrcodeImageUrl.value = res.qrcode_url
    } else {
      ElMessage.error('二维码数据异常')
      return
    }
    const ttlSec = Number(res?.expires_in ?? DEFAULT_QRCODE_TTL_SECONDS)
    startPolling()
    startExpireTimer(Number.isFinite(ttlSec) && ttlSec > 0 ? ttlSec : DEFAULT_QRCODE_TTL_SECONDS)
  } catch (e: unknown) {
    const msg = (e as Error)?.message || '获取二维码失败'
    ElMessage.error(msg)
  } finally {
    qrcodeLoading.value = false
  }
}

function stopPolling() {
  if (pollTimer) {
    clearInterval(pollTimer)
    pollTimer = null
  }
  if (expireTimer) {
    clearTimeout(expireTimer)
    expireTimer = null
  }
}

function startExpireTimer(ttlSec: number) {
  if (expireTimer) {
    clearTimeout(expireTimer)
    expireTimer = null
  }
  expireTimer = setTimeout(() => {
    stopPolling()
    qrcodeExpired.value = true
  }, ttlSec * 1000)
}

function startPolling() {
  if (pollTimer) {
    clearInterval(pollTimer)
    pollTimer = null
  }

  const pollOnce = async () => {
    if (!qrcodeTicket.value) return
    try {
      const res = await checkQrcodeStatus(qrcodeTicket.value)
      const isAuthorized = res?.status === 'confirmed' || res?.status === 'authorized'
      if (isAuthorized && res?.token) {
        stopPolling()
        setToken(res.token)
        if (res.userInfo) setUserInfo(res.userInfo as Record<string, unknown>)
        if (res.refreshToken) {
          localStorage.setItem('sf_refresh_token', res.refreshToken)
        }
        const nickname = res.userInfo?.nickname
        ElMessage.success(nickname ? `登录成功，欢迎回来 ${nickname}` : '登录成功，欢迎回来')
        const redirect = (route.query.redirect as string) || '/asset-center'
        router.replace(redirect)
      } else if (res?.status === 'expired' || res?.status === 'cancelled') {
        stopPolling()
        qrcodeExpired.value = true
      }
    } catch (_) {
      // 轮询失败不提示，继续下一次
    }
  }

  // 立即查一次，避免 setInterval 先空等 2 秒
  void pollOnce()
  pollTimer = setInterval(pollOnce, 2000)
}

watch(activeTab, (tab) => {
  if (isProductionBuild) return
  if (tab === 'qrcode') {
    loadQrcode()
  } else {
    stopPolling()
  }
})

onMounted(() => {
  if (isProductionBuild || activeTab.value === 'qrcode') {
    loadQrcode()
  }
})

onBeforeUnmount(() => {
  stopPolling()
})

async function handleLogin() {
  const phone = account.value.trim()
  if (!phone) {
    ElMessage.warning('请输入账号')
    return
  }
  if (!password.value) {
    ElMessage.warning('请输入密码')
    return
  }
  loading.value = true
  try {
    const data = await clientAccountLogin({
      phone,
      password: md5(password.value),
    })
    setToken(data.token)
    if (data.userInfo) setUserInfo(data.userInfo as Record<string, unknown>)
    if (data.refreshToken) {
      localStorage.setItem('sf_refresh_token', data.refreshToken)
    }
    const nickname = data.userInfo?.nickname
    ElMessage.success(nickname ? `登录成功，欢迎回来 ${nickname}` : '登录成功，欢迎回来')
    const redirect = (route.query.redirect as string) || '/asset-center'
    router.replace(redirect)
  } catch {
    // 错误提示由 request 拦截器统一为「账号或密码错误」，此处不再重复弹窗
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-page {
  position: relative;
  width: 100vw;
  height: 100vh;
  overflow: hidden;
  background: #020617;
}

.canvas-container {
  position: absolute;
  inset: 0;
  z-index: 0;
}

.canvas-container :deep(.universe-container) {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
}

.glow-orange {
  position: absolute;
  top: -10%;
  right: -5%;
  width: 600px;
  height: 600px;
  background: rgba(234, 88, 12, 0.1);
  border-radius: 50%;
  filter: blur(120px);
  pointer-events: none;
}

.glow-blue {
  position: absolute;
  bottom: -10%;
  left: -5%;
  width: 600px;
  height: 600px;
  background: rgba(37, 99, 235, 0.05);
  border-radius: 50%;
  filter: blur(120px);
  pointer-events: none;
}

.main-wrap {
  position: relative;
  z-index: 10;
  width: 100%;
  height: 100%;
  max-width: 1600px;
  margin: 0 auto;
  display: flex;
  align-items: center;
  padding: 0 48px;
}

@media (min-width: 1024px) {
  .main-wrap {
    padding: 0 80px;
  }
}

@media (min-width: 1280px) {
  .main-wrap {
    padding: 0 96px;
  }
}

/* 左侧品牌 */
.left-brand {
  display: none;
  flex-direction: column;
  width: 60%;
  padding-right: 96px;
  flex-shrink: 0;
}

@media (min-width: 1024px) {
  .left-brand {
    display: flex;
  }
}

@media (min-width: 1280px) {
  .left-brand {
    padding-right: 128px;
  }
}

.brand-row {
  display: flex;
  align-items: center;
  gap: 16px;
  margin-bottom: 80px;
}

.logo-img {
  width: 56px;
  height: 56px;
  object-fit: contain;
  display: block;
  background: transparent;
}

.brand-name {
  font-size: 24px;
  font-weight: 700;
  color: #fff;
  letter-spacing: 0.2em;
  text-transform: uppercase;
  opacity: 0.9;
  margin: 0;
}

.slogan-block {
  display: flex;
  flex-direction: column;
  gap: 48px;
}

.slogan-inner {
  position: relative;
}

.slogan-title {
  font-size: 84px;
  line-height: 1.05;
  letter-spacing: -0.05em;
  white-space: nowrap;
  color: #fff;
  font-weight: 800;
  margin: 0;
}

@media (min-width: 1280px) {
  .slogan-title {
    font-size: 96px;
  }
}

@media (min-width: 1536px) {
  .slogan-title {
    font-size: 110px;
  }
}

.text-gradient {
  display: block;
  background: linear-gradient(to right, #fb923c, #ef4444);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
  font-style: italic;
}

.slogan-underline {
  height: 8px;
  width: 160px;
  background: #f97316;
  border-radius: 9999px;
  margin-top: 40px;
  box-shadow: 0 0 25px rgba(249, 115, 22, 0.7);
}

.desc-wrap {
  max-width: 36rem;
}

.desc-p {
  color: #cbd5e1;
  font-size: 30px;
  font-weight: 300;
  line-height: 1.6;
  margin: 0;
}

.desc-ai {
  color: #fff;
  font-weight: 700;
  border-bottom: 4px solid rgba(249, 115, 22, 0.5);
  padding-bottom: 4px;
}

/* 右侧卡片 */
.right-card-wrap {
  width: 100%;
  display: flex;
  justify-content: center;
}

@media (min-width: 1024px) {
  .right-card-wrap {
    width: 40%;
    justify-content: flex-end;
  }
}

.glass-card {
  width: 100%;
  max-width: 480px;
  background: rgba(255, 255, 255, 0.04);
  backdrop-filter: blur(50px);
  -webkit-backdrop-filter: blur(50px);
  border: 1px solid rgba(255, 255, 255, 0.12);
  border-radius: 48px;
  padding: 48px;
  box-shadow: 0 50px 100px -20px rgba(0, 0, 0, 0.5);
}

@media (min-width: 1024px) {
  .glass-card {
    padding: 56px;
  }
}

@media (min-width: 1280px) {
  .glass-card {
    padding: 64px;
  }
}

.tabs-row {
  display: flex;
  gap: 40px;
  margin-bottom: 56px;
  padding-bottom: 24px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.05);
}

.tab-btn {
  font-size: 20px;
  font-weight: 700;
  color: #94a3b8;
  background: none;
  border: none;
  cursor: pointer;
  padding: 0;
  transition: color 0.2s;
}

.tab-btn:hover {
  color: #fff;
}

.tab-btn.tab-active {
  color: #fff;
  position: relative;
}

.tab-btn.tab-active::after {
  content: '';
  position: absolute;
  bottom: -8px;
  left: 50%;
  transform: translateX(-50%);
  width: 24px;
  height: 4px;
  background: #f97316;
  border-radius: 2px;
  box-shadow: 0 0 10px #f97316;
}

.account-form {
  display: flex;
  flex-direction: column;
  gap: 32px;
}

.field {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.field-label-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-left: 8px;
}

.field-label {
  font-size: 12px;
  font-weight: 800;
  color: #64748b;
  text-transform: uppercase;
  letter-spacing: 0.2em;
  margin-left: 8px;
  font-style: italic;
}

.link-forgot {
  font-size: 12px;
  font-weight: 700;
  color: rgba(249, 115, 22, 0.8);
  background: none;
  border: none;
  cursor: pointer;
  padding: 0;
}

.link-forgot:hover {
  color: #fb923c;
}

.input-dark {
  width: 100%;
  padding: 20px 32px;
  background: rgba(15, 23, 42, 0.7);
  border: 1px solid rgba(255, 255, 255, 0.15);
  border-radius: 24px;
  font-size: 16px;
  color: #f8fafc;
  outline: none;
  transition: border-color 0.2s, background 0.2s, box-shadow 0.2s;
}

.input-dark::placeholder {
  color: #94a3b8;
}

.input-dark:focus {
  border-color: #f97316;
  background: rgba(15, 23, 42, 0.85);
  box-shadow: 0 0 15px rgba(249, 115, 22, 0.2);
}

.submit-btn {
  width: 100%;
  padding: 24px;
  margin-top: 16px;
  background: linear-gradient(to right, #f97316, #ea580c);
  color: #fff;
  border: none;
  border-radius: 24px;
  font-weight: 800;
  font-size: 18px;
  letter-spacing: 0.2em;
  box-shadow: 0 25px 50px -12px rgba(249, 115, 22, 0.3);
  cursor: pointer;
  transition: transform 0.2s;
}

.submit-btn:hover {
  transform: translateY(-4px);
}

.submit-btn:active {
  transform: scale(0.98);
}

.submit-btn:disabled {
  opacity: 0.7;
  cursor: not-allowed;
  transform: none;
}

/* 二维码区域 */
.qrcode-section {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 24px 0;
}

.qr-placeholder {
  background: #fff;
  padding: 12px;
  border-radius: 24px;
  box-shadow: 0 0 30px rgba(255, 255, 255, 0.1);
  margin-bottom: 32px;
}

.qr-inner {
  width: 208px;
  height: 208px;
  background: #f1f5f9;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 12px;
  overflow: hidden;
  position: relative;
}

.qr-mock {
  position: absolute;
  inset: 0;
  padding: 16px;
  opacity: 0.1;
}

.qr-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 8px;
  height: 100%;
  width: 100%;
}

.qr-cell {
  background: #000;
  border-radius: 4px;
}

.qr-cell.qr-w {
  background: #fff;
}

.qr-text {
  position: relative;
  z-index: 10;
  color: #94a3b8;
  font-size: 12px;
  font-weight: 700;
  letter-spacing: 0.2em;
  text-transform: uppercase;
}

.qr-img {
  width: 100%;
  height: 100%;
  object-fit: contain;
  display: block;
}

.qr-expired {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 12px;
}

.qr-expired-text {
  color: #64748b;
  font-size: 14px;
  font-weight: 600;
}

.qr-refresh-btn {
  padding: 8px 16px;
  background: #f97316;
  color: #fff;
  border: none;
  border-radius: 8px;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.2s;
}

.qr-refresh-btn:hover {
  background: #ea580c;
}

.qr-desc {
  color: #cbd5e1;
  font-size: 14px;
  text-align: center;
  line-height: 1.6;
  margin: 0;
}

.qr-highlight {
  color: #f97316;
  font-weight: 700;
}

/* 底部版权 */
.footer-copy {
  position: absolute;
  bottom: 40px;
  left: 0;
  width: 100%;
  text-align: center;
  pointer-events: none;
  opacity: 0.2;
  padding: 0 16px;
}

.footer-copy p {
  font-size: 12px;
  font-weight: 500;
  color: #fff;
  text-transform: uppercase;
  letter-spacing: 0.6em;
  margin: 0;
}
</style>
