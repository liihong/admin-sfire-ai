<template>
  <Teleport to="body">
    <Transition name="recharge-modal">
      <div v-if="visible" class="recharge-modal-overlay" @click.self="onClose">
        <!-- 遮罩层 -->
        <div class="recharge-modal-backdrop" aria-hidden="true" @click="onClose" />

        <!-- 弹窗主体 -->
        <div class="recharge-modal-container" :class="{ 'recharge-animate-in': visible }">
          <!-- 头部 -->
          <div class="recharge-modal-header">
            <button type="button" class="recharge-modal-close" @click="onClose" aria-label="关闭">
              <el-icon :size="20"><Close /></el-icon>
            </button>
            <span class="recharge-modal-badge">Computing Power</span>
            <h2 class="recharge-modal-title">充值算力包</h2>
            <p class="recharge-modal-subtitle">灵活充值，即充即用。支持所有主流 AI 模型，额度永久有效。</p>
          </div>

          <!-- 套餐卡片 -->
          <div class="recharge-modal-packs">
            <div v-if="packsLoading" class="recharge-modal-loading">加载中...</div>
            <div v-else-if="packsError" class="recharge-modal-error">{{ packsError }}</div>
            <div v-else class="recharge-modal-grid">
              <div
                v-for="(pack, index) in powerPacks"
                :key="pack.id"
                :class="['recharge-pack-card', { 'recharge-pack-active': selectedPackId === pack.id }]"
                @click="selectPack(pack.id)"
              >
                <!-- 推荐标志 -->
                <div v-if="pack.isHot" class="recharge-pack-badges">
                  <span class="recharge-pack-badge recharge-pack-badge-blue">最划算</span>
                  <span class="recharge-pack-badge recharge-pack-badge-pink">80%用户选择</span>
                </div>

                <div class="recharge-pack-body">
                  <h3 :class="['recharge-pack-name', { 'recharge-pack-name-active': selectedPackId === pack.id }]">
                    <el-icon v-if="pack.isHot" class="recharge-pack-trophy"><Trophy /></el-icon>
                    {{ pack.name }}
                  </h3>
                  <p class="recharge-pack-desc">{{ pack.description || '' }}</p>
                  <div class="recharge-pack-price-wrap">
                    <span class="recharge-pack-currency">¥</span>
                    <span class="recharge-pack-price">{{ pack.price }}</span>
                  </div>
                  <div v-if="pack.tags && pack.tags.length" class="recharge-pack-tags">
                    <span
                      v-for="(tag, ti) in pack.tags"
                      :key="ti"
                      class="recharge-pack-tag"
                      :style="{ background: getTagStyle(pack.id, ti).bg, color: getTagStyle(pack.id, ti).color }"
                    >
                      {{ tag }}
                    </span>
                  </div>
                </div>

                <div :class="['recharge-pack-btn', { 'recharge-pack-btn-active': selectedPackId === pack.id, 'recharge-pack-btn-hot': pack.isHot && selectedPackId === pack.id }]">
                  {{ pack.amount }} 算力
                </div>
              </div>
            </div>
          </div>

          <!-- 结算区 -->
          <div v-if="!packsLoading && powerPacks.length > 0" class="recharge-modal-checkout">
            <div class="recharge-checkout-methods">
              <span class="recharge-checkout-label">选择支付方式</span>
              <div class="recharge-checkout-btns">
                <button
                  type="button"
                  :class="['recharge-pay-btn', 'recharge-pay-alipay', { 'recharge-pay-active': payMethod === 'alipay' }]"
                  @click="payMethod = 'alipay'"
                >
                  <el-icon :size="18"><Wallet /></el-icon>
                  <span>支付宝支付</span>
                </button>
                <button
                  type="button"
                  :class="['recharge-pay-btn', 'recharge-pay-wechat', { 'recharge-pay-active': payMethod === 'wechat' }]"
                  @click="payMethod = 'wechat'"
                >
                  <el-icon :size="18"><Cellphone /></el-icon>
                  <span>微信支付</span>
                </button>
              </div>
            </div>
            <div class="recharge-checkout-total">
              <div class="recharge-total-wrap">
                <span class="recharge-total-label">实付款</span>
                <div class="recharge-total-value">
                  <span class="recharge-total-currency">¥</span>
                  {{ currentPrice }}
                </div>
              </div>
              <button type="button" class="recharge-checkout-btn" @click="handleCheckout">
                <span>去结算</span>
                <el-icon :size="18"><Right /></el-icon>
              </button>
            </div>
          </div>

          <!-- 底部保障 -->
          <div class="recharge-modal-footer">
            <div class="recharge-benefit">
              <el-icon :size="20" class="recharge-benefit-icon"><Lightning /></el-icon>
              <h4 class="recharge-benefit-title">极速响应</h4>
              <p class="recharge-benefit-desc">采用专用加速通道，即便在高峰期也能秒级获得 AI 响应。</p>
            </div>
            <div class="recharge-benefit">
              <el-icon :size="20" class="recharge-benefit-icon"><Grid /></el-icon>
              <h4 class="recharge-benefit-title">全站通用</h4>
              <p class="recharge-benefit-desc">充值额度可用于文本生成、图像绘画、音频翻译等全站 AI 功能。</p>
            </div>
            <div class="recharge-benefit">
              <el-icon :size="20" class="recharge-benefit-icon"><Lock /></el-icon>
              <h4 class="recharge-benefit-title">安全合规</h4>
              <p class="recharge-benefit-desc">遵循行业最高安全标准，您的账户资产及开票流程受全面保障。</p>
            </div>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { getCoinPackages } from '@/api/coin'
import {
  Close,
  Wallet,
  Cellphone,
  Right,
  Lightning,
  Grid,
  Lock,
  Trophy,
} from '@element-plus/icons-vue'

const props = defineProps<{
  modelValue: boolean
}>()

const emit = defineEmits<{
  'update:modelValue': [value: boolean]
}>()

const visible = computed({
  get: () => props.modelValue,
  set: (v) => emit('update:modelValue', v),
})

const TAG_STYLES = [
  { bg: '#fef3c7', color: '#b45309' },
  { bg: '#fce7f3', color: '#be185d' },
  { bg: '#e0e7ff', color: '#4338ca' },
]

function getTagStyle(packId: string, tagIndex: number) {
  const hash = (packId + tagIndex).split('').reduce((acc, c) => acc + c.charCodeAt(0), 0)
  const idx = Math.abs(hash) % TAG_STYLES.length
  return TAG_STYLES[idx] ?? TAG_STYLES[0]
}

type PackItem = {
  id: string
  name: string
  description: string | null
  amount: string
  price: string
  original: string | null
  tags: string[]
  isHot: boolean
}

const selectedPackId = ref<string>('')
const payMethod = ref<'alipay' | 'wechat'>('alipay')
const powerPacks = ref<PackItem[]>([])
const packsLoading = ref(false)
const packsError = ref<string | null>(null)

function formatAmount(n: number): string {
  return n.toLocaleString()
}

function normalizeToTags(raw: unknown): string[] {
  if (Array.isArray(raw)) return raw.filter((v): v is string => typeof v === 'string' && v.length > 0)
  if (typeof raw === 'string' && raw.length > 0) return [raw]
  return []
}

function mapApiPack(raw: Record<string, unknown>, index: number): PackItem {
  const id = String(raw.id ?? raw.packageId ?? `pack-${index + 1}`)
  const name = String(raw.name ?? raw.packageName ?? '算力包')
  const amountNum = Number(raw.power_amount ?? raw.amount ?? raw.coins ?? raw.quota ?? 0)
  const amount = formatAmount(Math.floor(amountNum))
  const priceNum = Number(raw.price ?? raw.salePrice ?? 0)
  const price = priceNum % 1 === 0 ? String(priceNum) : priceNum.toFixed(2)
  const originalNum = raw.originalPrice ?? raw.original_price ?? raw.listPrice
  const original = originalNum != null ? String(originalNum) : null
  const tagsRaw = raw.tags ?? raw.badges ?? raw.badge ?? raw.tag ?? raw.badgeSub ?? raw.badge_sub
  const tags = normalizeToTags(tagsRaw)
  const desc = (raw.description as string) ?? null
  const description = desc?.trim() || null
  const isHot = name === '爆款合伙人'
  return { id, name, description, amount, price, original, tags, isHot }
}

async function loadPacks() {
  packsLoading.value = true
  packsError.value = null
  try {
    const res = (await getCoinPackages()) as unknown
    const list = Array.isArray(res) ? res : (res as Record<string, unknown>)?.list ?? (res as Record<string, unknown>)?.data ?? []
    const mapped = (list as Record<string, unknown>[]).map((item, i) => mapApiPack(item, i))
    powerPacks.value = mapped
    if (mapped.length > 0 && !selectedPackId.value) {
      const recommended = mapped.find((p) => p.name === '爆款合伙人') ?? mapped.find((p) => p.tags?.includes('爆款推'))
      selectedPackId.value = (recommended ?? mapped[0])?.id ?? ''
    }
  } catch (e) {
    packsError.value = e instanceof Error ? e.message : '加载算力包失败'
    ElMessage.error(packsError.value)
    powerPacks.value = []
  } finally {
    packsLoading.value = false
  }
}

function selectPack(id: string) {
  selectedPackId.value = id
}

function onClose() {
  visible.value = false
}

function handleCheckout() {
  const pack = powerPacks.value.find((p) => p.id === selectedPackId.value)
  if (!pack) return
  ElMessage.info(`正在使用${payMethod.value === 'alipay' ? '支付宝' : '微信'}支付 ¥${pack.price}`)
  onClose()
}

const currentPrice = computed(() => {
  const pack = powerPacks.value.find((p) => p.id === selectedPackId.value)
  return pack ? pack.price : '0'
})

watch(
  () => props.modelValue,
  (v) => {
    if (v) loadPacks()
  }
)
</script>

<style scoped>
.recharge-modal-overlay {
  position: fixed;
  inset: 0;
  z-index: 2000;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 16px 24px;
  box-sizing: border-box;
}

.recharge-modal-backdrop {
  position: absolute;
  inset: 0;
  background: rgba(15, 23, 42, 0.4);
  backdrop-filter: blur(4px);
}

.recharge-modal-container {
  position: relative;
  width: 100%;
  max-width: 1000px;
  max-height: calc(100vh - 32px);
  background: #fcfdfe;
  border-radius: 24px;
  box-shadow: 0 25px 50px -12px rgba(0, 0, 0, 0.25);
  border: 1px solid rgba(255, 255, 255, 0.8);
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

/* 过渡动画 */
.recharge-modal-enter-active,
.recharge-modal-leave-active {
  transition: opacity 0.3s ease;
}

.recharge-modal-enter-from,
.recharge-modal-leave-to {
  opacity: 0;
}

.recharge-modal-enter-active .recharge-modal-container,
.recharge-modal-leave-active .recharge-modal-container {
  transition: transform 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

.recharge-modal-enter-from .recharge-modal-container,
.recharge-modal-leave-to .recharge-modal-container {
  transform: scale(0.95) translateY(10px);
}

/* 弹窗打开时套餐卡片与价格动画 */
.recharge-animate-in .recharge-pack-card {
  animation: recharge-card-in 0.45s cubic-bezier(0.34, 1.56, 0.64, 1) both;
}

.recharge-animate-in .recharge-pack-card:nth-child(1) { animation-delay: 0.08s; }
.recharge-animate-in .recharge-pack-card:nth-child(2) { animation-delay: 0.14s; }
.recharge-animate-in .recharge-pack-card:nth-child(3) { animation-delay: 0.2s; }
.recharge-animate-in .recharge-pack-card:nth-child(4) { animation-delay: 0.26s; }

.recharge-animate-in .recharge-pack-price-wrap {
  animation: recharge-price-pop 0.5s cubic-bezier(0.34, 1.56, 0.64, 1) 0.25s both;
}

@keyframes recharge-card-in {
  from {
    opacity: 0;
    transform: translateY(12px) scale(0.96);
  }
  to {
    opacity: 1;
    transform: translateY(0) scale(1);
  }
}

@keyframes recharge-price-pop {
  from {
    opacity: 0;
    transform: scale(0.9);
  }
  to {
    opacity: 1;
    transform: scale(1);
  }
}

/* 头部 */
.recharge-modal-header {
  position: relative;
  padding: 40px 32px 24px;
  text-align: center;
  flex-shrink: 0;
}

.recharge-modal-close {
  position: absolute;
  right: 24px;
  top: 24px;
  width: 36px;
  height: 36px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #94a3b8;
  background: transparent;
  border: none;
  border-radius: 50%;
  cursor: pointer;
  transition: color 0.2s, background 0.2s;
}

.recharge-modal-close:hover {
  color: #64748b;
  background: #f1f5f9;
}

.recharge-modal-badge {
  display: inline-block;
  padding: 4px 12px;
  background: #fff7ed;
  color: #ff6b3d;
  font-size: 10px;
  font-weight: 800;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  border-radius: 9999px;
  margin-bottom: 12px;
}

.recharge-modal-title {
  font-size: 28px;
  font-weight: 800;
  color: #0f172a;
  margin: 0 0 8px;
  letter-spacing: -0.02em;
}

.recharge-modal-subtitle {
  font-size: 14px;
  color: #64748b;
  margin: 0;
}

/* 套餐区域 */
.recharge-modal-packs {
  padding: 0 32px 24px;
  flex: 1;
  min-height: 0;
  overflow-y: auto;
}

.recharge-modal-loading,
.recharge-modal-error {
  padding: 48px;
  text-align: center;
  color: #64748b;
  font-size: 14px;
}

.recharge-modal-error {
  color: #ef4444;
}

.recharge-modal-grid {
  display: grid;
  grid-template-columns: repeat(1, 1fr);
  gap: 20px;
  padding-top: 28px; /* 为顶部推荐标签留出空间，避免被裁剪 */
}

@media (min-width: 768px) {
  .recharge-modal-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}

@media (min-width: 1024px) {
  .recharge-modal-grid {
    grid-template-columns: repeat(4, 1fr);
  }
}

.recharge-pack-card {
  position: relative;
  background: #fff;
  border: 2px solid #f1f5f9;
  border-radius: 16px;
  padding: 24px;
  padding-top: 28px; /* 为顶部推荐标签留出空间 */
  cursor: pointer;
  transition: all 0.3s ease;
  display: flex;
  flex-direction: column;
  min-height: 200px;
  overflow: visible;
}

.recharge-pack-card:hover {
  border-color: #e2e8f0;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.06);
}

.recharge-pack-active {
  border-color: #ff6b3d !important;
  box-shadow: 0 8px 24px rgba(255, 107, 61, 0.12);
  transform: scale(1.02);
  z-index: 1;
}

/* 动画结束后保持 transform，避免与选中态冲突 */
.recharge-animate-in .recharge-pack-card.recharge-pack-active {
  transform: scale(1.02);
}

.recharge-pack-badges {
  position: absolute;
  top: -12px;
  left: 50%;
  transform: translateX(-50%);
  display: flex;
  gap: 4px;
  flex-wrap: wrap;
  justify-content: center;
  z-index: 2;
  pointer-events: none;
}

.recharge-pack-badge {
  font-size: 10px;
  font-weight: 700;
  padding: 2px 8px;
  border-radius: 4px;
  color: #fff;
}

.recharge-pack-badge-blue {
  background: linear-gradient(90deg, #3b82f6, #6366f1);
}

.recharge-pack-badge-pink {
  background: linear-gradient(90deg, #ec4899, #f43f5e);
}

.recharge-pack-body {
  flex: 1;
  display: flex;
  flex-direction: column;
}

.recharge-pack-name {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 16px;
  font-weight: 700;
  color: #0f172a;
  margin: 0 0 8px;
}

.recharge-pack-name-active {
  color: #ff6b3d;
}

.recharge-pack-trophy {
  color: #ff6b3d;
  flex-shrink: 0;
}

.recharge-pack-desc {
  font-size: 11px;
  color: #94a3b8;
  line-height: 1.5;
  margin: 0 0 16px;
  min-height: 32px;
}

.recharge-pack-price-wrap {
  display: flex;
  align-items: baseline;
  margin-bottom: 8px;
  transform-origin: left center;
}

.recharge-pack-currency {
  font-size: 18px;
  font-weight: 700;
  color: #ff6b3d;
  margin-right: 2px;
}

.recharge-pack-price {
  font-size: 36px;
  font-weight: 800;
  color: #ff6b3d;
  letter-spacing: -0.02em;
}

.recharge-pack-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  min-height: 20px;
}

.recharge-pack-tag {
  font-size: 10px;
  font-weight: 700;
  padding: 2px 6px;
  border-radius: 4px;
}

.recharge-pack-btn {
  margin-top: 24px;
  padding: 10px 16px;
  border-radius: 12px;
  font-size: 14px;
  font-weight: 700;
  text-align: center;
  background: #f1f5f9;
  color: #94a3b8;
  transition: all 0.2s;
}

.recharge-pack-btn-active {
  background: #1e293b;
  color: #fff;
  box-shadow: 0 4px 12px rgba(30, 41, 59, 0.3);
}

.recharge-pack-btn-hot.recharge-pack-btn-active {
  background: #2563eb;
  box-shadow: 0 4px 12px rgba(37, 99, 235, 0.3);
}

/* 结算区 */
.recharge-modal-checkout {
  margin: 0 32px 32px;
  padding: 20px 24px;
  background: #fff;
  border: 1px solid #e2e8f0;
  border-radius: 16px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
  display: flex;
  flex-direction: column;
  gap: 20px;
  flex-shrink: 0;
}

@media (min-width: 640px) {
  .recharge-modal-checkout {
    flex-direction: row;
    align-items: center;
    justify-content: space-between;
    padding: 24px 32px;
  }
}

.recharge-checkout-methods {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.recharge-checkout-label {
  font-size: 11px;
  font-weight: 600;
  color: #94a3b8;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

.recharge-checkout-btns {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
}

.recharge-pay-btn {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 16px;
  border-radius: 12px;
  border: 2px solid #f1f5f9;
  background: #fff;
  color: #64748b;
  font-size: 14px;
  font-weight: 700;
  cursor: pointer;
  transition: all 0.2s;
}

.recharge-pay-btn:hover {
  border-color: #e2e8f0;
}

.recharge-pay-alipay.recharge-pay-active {
  background: #1e293b !important;
  border-color: #1e293b !important;
  color: #fff !important;
}

.recharge-pay-wechat.recharge-pay-active {
  background: #07c160 !important;
  border-color: #07c160 !important;
  color: #fff !important;
}

.recharge-checkout-total {
  display: flex;
  align-items: center;
  gap: 24px;
  flex-wrap: wrap;
}

.recharge-total-wrap {
  text-align: right;
}

.recharge-total-label {
  display: block;
  font-size: 11px;
  font-weight: 600;
  color: #94a3b8;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  margin-bottom: 2px;
}

.recharge-total-value {
  font-size: 28px;
  font-weight: 800;
  color: #ff6b3d;
  letter-spacing: -0.02em;
}

.recharge-total-currency {
  font-size: 16px;
  font-weight: 700;
  margin-right: 2px;
}

.recharge-checkout-btn {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 14px 32px;
  background: #0f172a;
  color: #fff;
  border: none;
  border-radius: 12px;
  font-size: 16px;
  font-weight: 700;
  cursor: pointer;
  box-shadow: 0 4px 14px rgba(15, 23, 42, 0.25);
  transition: all 0.2s;
}

.recharge-checkout-btn:hover {
  background: #000;
}

.recharge-checkout-btn:active {
  transform: scale(0.98);
}

/* 底部保障 */
.recharge-modal-footer {
  padding: 20px 32px 24px;
  background: #f8fafc;
  border-top: 1px solid #f1f5f9;
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 32px 48px;
  flex-shrink: 0;
}

.recharge-benefit {
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  max-width: 200px;
}

.recharge-benefit-icon {
  color: #94a3b8;
  margin-bottom: 6px;
}

.recharge-benefit-title {
  font-size: 12px;
  font-weight: 700;
  color: #334155;
  margin: 0 0 4px;
}

.recharge-benefit-desc {
  font-size: 10px;
  color: #94a3b8;
  line-height: 1.5;
  margin: 0;
}
</style>
