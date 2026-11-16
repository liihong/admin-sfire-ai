<template>
  <div class="pricing-page">
    <div class="pricing-bg-blob pricing-bg-blob--top" />
    <div class="pricing-bg-blob pricing-bg-blob--bottom" />

    <div class="pricing-scroll">
      <!-- 头部标题 -->
      <div class="pricing-header">
        <span class="pricing-badge">Computing Power</span>
        <h1 class="pricing-title">充值算力包</h1>
        <p class="pricing-desc">灵活充值，即充即用。支持所有主流 AI 模型，额度永久有效。</p>
      </div>

      <!-- 算力包网格 -->
      <div v-if="packsLoading" class="packs-loading">加载中...</div>
      <div v-else-if="packsError" class="packs-error">{{ packsError }}</div>
      <div v-else class="packs-grid">
        <div
          v-for="pack in powerPacks"
          :key="pack.id"
          :class="['pack-card', { 'pack-active': selectedPackId === pack.id }]"
          @click="selectedPackId = pack.id"
        >
          <div class="pack-name">
            <el-icon v-if="pack.name === '爆款合伙人'" class="pack-name-trophy" :size="20"><Trophy /></el-icon>
            {{ pack.name }}
          </div>
          <p v-if="pack.description" class="pack-desc">{{ pack.description }}</p>
          <div class="pack-price-wrap">
            <div class="pack-price-row">
              <span class="pack-price">¥{{ pack.price }}</span>
              <span v-if="pack.original" class="pack-original">¥{{ pack.original }}</span>
            </div>
          </div>
          <div v-if="pack.tags && pack.tags.length > 0" class="pack-tags-wrap">
            <span
              v-for="(tag, ti) in pack.tags"
              :key="ti"
              class="pack-tag"
              :style="{ background: getTagColor(pack.id, ti).bg, color: getTagColor(pack.id, ti).color }"
            >{{ tag }}</span>
          </div>
          <div :class="['pack-btn', { active: selectedPackId === pack.id }]">
            <span class="pack-btn-amount">{{ pack.amount }} 算力</span>
            <!-- <span class="pack-btn-action">{{ selectedPackId === pack.id ? '立即购买' : '选择该包' }}</span> -->
          </div>
        </div>
      </div>

      <!-- 结算区域（有套餐数据时显示） -->
      <div v-if="!packsLoading && powerPacks.length > 0" class="checkout-section">
        <div class="checkout-methods">
          <div class="checkout-label">选择支付方式</div>
          <div class="checkout-btns">
            <button
              type="button"
              :class="['pay-method-btn', { 'pay-method-active': payMethod === 'alipay' }]"
              @click="payMethod = 'alipay'"
            >
              <el-icon :size="20"><Wallet /></el-icon>
              <span>支付宝支付</span>
            </button>
            <button
              type="button"
              :class="['pay-method-btn', { 'pay-method-active': payMethod === 'wechat' }]"
              @click="payMethod = 'wechat'"
            >
              <el-icon :size="20"><Cellphone /></el-icon>
              <span>微信支付</span>
            </button>
          </div>
        </div>
        <div class="checkout-total">
          <div class="total-wrap">
            <div class="total-label">实付款</div>
            <div class="total-value">
              <span class="total-currency">¥</span>
              {{ currentPrice }}
            </div>
          </div>
          <button type="button" class="checkout-btn">
            <span>去结算</span>
            <el-icon :size="20"><ArrowRight /></el-icon>
          </button>
        </div>
      </div>

      <!-- 信任背书 -->
      <div class="benefits-section">
        <div v-for="benefit in benefits" :key="benefit.title" class="benefit-item">
          <div class="benefit-icon">
            <el-icon :size="24"><component :is="benefit.icon" /></el-icon>
          </div>
          <h4 class="benefit-title">{{ benefit.title }}</h4>
          <p class="benefit-desc">{{ benefit.desc }}</p>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { getCoinPackages } from '@/api/coin'
import {
  Wallet,
  Cellphone,
  ArrowRight,
  Lightning,
  Grid,
  Lock,
  Trophy,
} from '@element-plus/icons-vue'

type PackItem = {
  id: string
  name: string
  description: string | null
  amount: string
  price: string
  original: string | null
  tags: string[]
}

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

function getTagColor(packId: string, tagIndex: number): { bg: string; color: string } {
  const hash = (packId + tagIndex).split('').reduce((acc, c) => acc + c.charCodeAt(0), 0)
  const idx = Math.abs(hash) % TAG_COLORS.length
  return TAG_COLORS[idx] ?? { bg: '#fff7ed', color: '#c2410c' }
}

const selectedPackId = ref<string>('')
const payMethod = ref<'alipay' | 'wechat'>('alipay')
const powerPacks = ref<PackItem[]>([])
const packsLoading = ref(true)
const packsError = ref<string | null>(null)

function formatAmount(n: number): string {
  return n.toLocaleString()
}

function normalizeToTags(raw: unknown): string[] {
  if (Array.isArray(raw)) {
    return raw.filter((v): v is string => typeof v === 'string' && v.length > 0)
  }
  if (typeof raw === 'string' && raw.length > 0) {
    return [raw]
  }
  return []
}

function mapApiPackToItem(raw: Record<string, unknown>, index: number): PackItem {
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
  const description = (raw.description as string) ?? null
  return { id, name, description: description?.trim() || null, amount, price, original, tags }
}

onMounted(async () => {
  packsLoading.value = true
  packsError.value = null
  try {
    const res = (await getCoinPackages()) as unknown
    const list = Array.isArray(res) ? res : (res as Record<string, unknown>)?.list ?? (res as Record<string, unknown>)?.data ?? []
    const mapped = (list as Record<string, unknown>[]).map((item, i) => mapApiPackToItem(item, i))
    powerPacks.value = mapped
    if (mapped.length > 0 && !selectedPackId.value) {
      const recommended = mapped.find((p) => p.name === '爆款合伙人') ?? mapped.find((p) => p.tags?.includes('爆款推'))
      const fallback = mapped[0]
      selectedPackId.value = (recommended ?? fallback)?.id ?? ''
    }
  } catch (e) {
    packsError.value = e instanceof Error ? e.message : '加载算力包失败'
    ElMessage.error(packsError.value)
    powerPacks.value = []
  } finally {
    packsLoading.value = false
  }
})

const benefits = [
  {
    title: '极速响应',
    icon: Lightning,
    desc: '采用专用加速通道，即便在高峰期也能秒级获得 AI 响应。',
  },
  {
    title: '全站通用',
    icon: Grid,
    desc: '充值额度可用于文本生成、图像绘画、音频翻译等全站 AI 功能',
  },
  {
    title: '安全合规',
    icon: Lock,
    desc: '遵循行业最高安全标准，您的账户资产及开票流程受全面保障。',
  },
]

const currentPrice = computed(() => {
  const pack = powerPacks.value.find((p) => p.id === selectedPackId.value)
  return pack ? pack.price : '0'
})
</script>

<style scoped>
.pricing-page {
  min-height: 100%;
  background: #f8fafc;
  position: relative;
  overflow: hidden;
}

.pricing-bg-blob {
  position: absolute;
  width: 500px;
  height: 500px;
  background: radial-gradient(
    circle,
    rgba(249, 115, 22, 0.05) 0%,
    rgba(249, 115, 22, 0) 70%
  );
  z-index: 0;
  pointer-events: none;
}

.pricing-bg-blob--top {
  top: -10%;
  right: -10%;
}

.pricing-bg-blob--bottom {
  bottom: -10%;
  left: -10%;
}

.pricing-scroll {
  position: relative;
  z-index: 10;
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 0 24px;
}

@media (min-width: 1024px) {
  .pricing-scroll {
    padding-left: 80px;
    padding-right: 80px;
  }
}

.pricing-header {
  width: 100%;
  max-width: 64rem;
  margin: 40px auto 40px;
  text-align: center;
}

.pricing-badge {
  display: inline-block;
  padding: 6px 16px;
  background: #fff7ed;
  color: #ea580c;
  border-radius: 9999px;
  font-size: 10px;
  font-weight: 800;
  text-transform: uppercase;
  letter-spacing: 0.15em;
  margin-bottom: 16px;
}

.pricing-title {
  font-size: 2.5rem;
  font-weight: 800;
  color: #0f172a;
  /* margin: 0 0 24px; */
  letter-spacing: -0.02em;
}

@media (min-width: 1024px) {
  .pricing-title {
    font-size: 3rem;
  }
}

.pricing-desc {
  font-size: 1.125rem;
  color: #64748b;
  max-width: 42rem;
  margin: 0 auto;
  line-height: 1.6;
}

.packs-loading {
  width: 100%;
  max-width: 72rem;
  margin: 0 auto 32px;
  padding: 48px;
  text-align: center;
  color: #64748b;
  font-size: 14px;
}

.packs-error {
  width: 100%;
  max-width: 72rem;
  margin: 0 auto 32px;
  padding: 48px;
  text-align: center;
  color: #ef4444;
  font-size: 14px;
}

.packs-grid {
  width: 100%;
  max-width: 72rem;
  margin: 0 auto 32px;
  display: grid;
  grid-template-columns: 1fr;
  gap: 24px;
}

@media (min-width: 768px) {
  .packs-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}

@media (min-width: 1024px) {
  .packs-grid {
    grid-template-columns: repeat(4, 1fr);
  }
}

.pack-card {
  background: #fff;
  border: 1px solid #e2e8f0;
  border-radius: 32px;
  padding: 24px;
  cursor: pointer;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  position: relative;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.pack-card:hover {
  transform: translateY(-6px);
  box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.05), 0 10px 10px -5px rgba(0, 0, 0, 0.02);
  border-color: #cbd5e1;
}

.pack-active {
  border-color: #f97316 !important;
  border-width: 2px !important;
  background: #fff7ed !important;
  box-shadow: 0 20px 25px -5px rgba(249, 115, 22, 0.1);
}

.pack-tags-wrap {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  align-items: center;
  margin-bottom: 16px;
}

.pack-tag {
  display: inline-flex;
  align-items: center;
  padding: 4px 10px;
  font-size: 10px;
  font-weight: 700;
  border-radius: 6px;
}

.pack-name {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 1rem;
  font-weight: 700;
  color: #0f172a;
  margin: 0 0 8px 0;
}

.pack-name-trophy {
  color: #f59e0b;
  flex-shrink: 0;
}

.pack-card.pack-active .pack-name-trophy {
  color: #fbbf24;
}

[data-theme='dark'] .pack-name-trophy {
  color: #fbbf24;
}

.pack-desc {
  font-size: 12px;
  color: #64748b;
  line-height: 1.5;
  margin: 0 0 12px 0;
}

[data-theme='dark'] .pack-name {
  color: #f1f5f9;
}

[data-theme='dark'] .pack-desc {
  color: #94a3b8;
}

.pack-price-wrap {
  margin-bottom: 10px;
}

.pack-price-row {
  display: flex;
  align-items: baseline;
  gap: 8px;
}

.pack-price {
  font-size: 2.25rem;
  font-weight: 800;
  color: #f97316;
  letter-spacing: -0.02em;
}

.pack-original {
  font-size: 14px;
  color: #cbd5e1;
  text-decoration: line-through;
}

.pack-btn {
  width: 100%;
  min-height: 56px;
  margin-top: auto;
  padding: 12px 16px;
  border-radius: 16px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 4px;
  transition: all 0.2s;
  border: none;
  cursor: pointer;
  background: #f1f5f9;
  color: #94a3b8;
}

.pack-btn-amount {
  font-size: 16px;
  font-weight: 800;
  color: inherit;
}

.pack-btn-action {
  font-size: 14px;
  font-weight: 700;
}

.pack-btn.active {
  background: #183dd0;
  color: #fff;
  box-shadow: 0 4px 14px rgba(249, 115, 22, 0.3);
}

.pack-btn.active .pack-btn-amount {
  color: #fff;
}

.pack-btn:active {
  transform: scale(0.98);
}

.checkout-section {
  width: 100%;
  max-width: 72rem;
  margin: 0 auto;
  background: #fff;
  border: 1px solid #e2e8f0;
  border-radius: 40px;
  padding: 32px 40px;
  display: flex;
  flex-direction: column;
  gap: 32px;
  box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05);
}

@media (min-width: 1024px) {
  .checkout-section {
    flex-direction: row;
    align-items: center;
    justify-content: space-between;
    padding: 40px;
  }
}

.checkout-methods {
  flex: 1;
}

.checkout-label {
  font-size: 11px;
  font-weight: 700;
  color: #94a3b8;
  text-transform: uppercase;
  letter-spacing: 0.1em;
  margin-bottom: 16px;
}

.checkout-btns {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
}

.pay-method-btn {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 16px 32px;
  border-radius: 16px;
  font-size: 14px;
  font-weight: 700;
  cursor: pointer;
  transition: all 0.2s;
  border: 1px solid #e2e8f0;
  background: #fff;
  color: #64748b;
}

.pay-method-btn:hover {
  border-color: #cbd5e1;
}

.pay-method-active {
  background: #0f172a !important;
  color: #fff !important;
  border-color: #0f172a !important;
}

.checkout-total {
  display: flex;
  align-items: center;
  gap: 40px;
  flex-wrap: wrap;
}

.total-wrap {
  text-align: right;
}

.total-label {
  font-size: 11px;
  font-weight: 700;
  color: #94a3b8;
  text-transform: uppercase;
  letter-spacing: 0.1em;
  margin-bottom: 4px;
}

.total-value {
  font-size: 2.25rem;
  font-weight: 800;
  color: #0f172a;
  letter-spacing: -0.02em;
}

.total-currency {
  font-size: 1.25rem;
  font-weight: 700;
  color: #f97316;
  font-style: italic;
  margin-right: 4px;
}

.checkout-btn {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 20px 48px;
  background: #0f172a;
  color: #fff;
  border: none;
  border-radius: 24px;
  font-size: 1.125rem;
  font-weight: 700;
  cursor: pointer;
  transition: all 0.2s;
  box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.1);
}

.checkout-btn:hover {
  background: #000;
}

.checkout-btn:active {
  transform: scale(0.98);
}

.benefits-section {
  width: 100%;
  max-width: 64rem;
  margin: 40px auto 0;
  /* padding-top: 64px; */
  border-top: 1px solid #f1f5f9;
  display: grid;
  grid-template-columns: 1fr;
  gap: 48px;
  text-align: center;
}

@media (min-width: 768px) {
  .benefits-section {
    grid-template-columns: repeat(3, 1fr);
  }
}

.benefit-item {
  display: flex;
  flex-direction: column;
  align-items: center;
}

.benefit-icon {
  width: 48px;
  height: 48px;
  background: #f8fafc;
  border: 1px solid #f1f5f9;
  border-radius: 16px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #94a3b8;
  margin-bottom: 16px;
}

.benefit-title {
  font-size: 14px;
  font-weight: 700;
  color: #0f172a;
  margin: 0 0 8px;
}

.benefit-desc {
  font-size: 11px;
  color: #94a3b8;
  line-height: 1.6;
  margin: 0;
}

[data-theme='dark'] .pricing-page {
  background: #12141a;
}

[data-theme='dark'] .pricing-title {
  color: #f1f5f9;
}

[data-theme='dark'] .pack-card {
  background: rgba(255, 255, 255, 0.04);
  border-color: rgba(255, 255, 255, 0.08);
}

[data-theme='dark'] .pack-card:hover {
  border-color: rgba(255, 255, 255, 0.15);
}

[data-theme='dark'] .pack-active {
  background: rgba(249, 115, 22, 0.15) !important;
  border-color: #f97316 !important;
}

[data-theme='dark'] .checkout-section {
  background: rgba(255, 255, 255, 0.04);
  border-color: rgba(255, 255, 255, 0.08);
}

[data-theme='dark'] .pay-method-btn {
  background: rgba(255, 255, 255, 0.06);
  border-color: rgba(255, 255, 255, 0.1);
  color: #94a3b8;
}

[data-theme='dark'] .total-value {
  color: #f1f5f9;
}

[data-theme='dark'] .benefit-icon {
  background: rgba(255, 255, 255, 0.06);
  border-color: rgba(255, 255, 255, 0.08);
  color: #94a3b8;
}

[data-theme='dark'] .benefit-title {
  color: #f1f5f9;
}
</style>
