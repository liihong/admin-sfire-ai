<template>
  <view class="page page-tab">
    <view class="dark">
      <StatusGap />
      <view class="store" @click="openSwitch">
        <view class="dot" />
        <text class="store-name">{{ store.name }}</text>
        <text class="store-tag">{{ store.tag }}</text>
      </view>
      <view class="hero-top">
        <text class="hero-label">私域实收</text>
        <text class="save num">免美团抽成省 ¥{{ moneyGrouped(store.saved) }}</text>
      </view>
      <view class="hero-row">
        <text class="yen">¥</text>
        <text class="hero num">{{ moneyFixed(store.revenue) }}</text>
      </view>
      <view class="metrics">
        <view class="metric">
          <text class="metric-label">商城访问</text>
          <text class="metric-num num">{{ people(store.scans) }}</text>
        </view>
        <view class="metric split">
          <text class="metric-label">新授权会员</text>
          <text class="metric-num num good">{{ people(store.newFans, true) }}</text>
        </view>
        <view class="metric split">
          <text class="metric-label">到店核销转化</text>
          <text class="metric-num num">{{ percent(store.rate) }}</text>
        </view>
      </view>
    </view>

    <view class="stack">
      <view v-if="!hasPlan" class="card hot">
        <view class="row">
          <text class="card-title">按档案出方案</text>
          <PressBtn type="text" soft @click="openWizard">修改档案</PressBtn>
        </view>
        <view class="summary">
          <view class="row">
            <text class="sum-name">{{ profile.storeName }} · {{ profile.category }}</text>
            <text class="sum-price num">人均 ¥{{ moneyPlain(profile.avgPrice) }}</text>
          </view>
          <view class="pills">
            <text class="pill">招牌：{{ profile.signatureDish || '还没写' }} ¥{{ moneyPlain(profile.signaturePrice) }}</text>
            <text class="pill">引流菜：{{ profile.hookDish || '还没写' }} 成本 ¥{{ moneyPlain(profile.hookCost) }}</text>
            <text class="pill">增项：{{ profile.retailItem || '还没写' }} ¥{{ moneyPlain(profile.retailPrice) }}</text>
          </view>
          <view class="row pain">
            <text class="pain-text">现状：{{ painText }}</text>
            <text class="goal">目标：{{ goalShort(profile.goal) }}</text>
          </view>
        </view>
        <text v-if="state.ui.generating" class="hint gap16">{{ state.ui.hint }}</text>
        <view class="pair gap16">
          <view class="grow3">
            <PressBtn type="dark" block @click="openWizard">录入信息定制方案</PressBtn>
          </view>
          <view class="grow2">
            <PressBtn type="primary" block :disabled="state.ui.generating" @click="beginGenerate">
              {{ state.ui.generating ? '正在出方案' : '直接出方案' }}
            </PressBtn>
          </view>
        </view>
      </view>

      <view v-else class="card">
        <view class="row">
          <view class="title-line">
            <view v-if="hasRunning" class="live" />
            <text class="card-title">14 天追踪</text>
          </view>
          <text class="tag tag-gray">14天持续运营</text>
        </view>
        <view v-for="item in store.campaigns" :key="item.id" class="track">
          <view class="row">
            <text class="track-title">{{ item.title }}</text>
            <text v-if="item.status !== 'running'" class="tag tag-gray">未开始</text>
            <text v-else class="day num">第 {{ item.currentDay }} 天 / 共 {{ item.totalDays }} 天</text>
          </view>
          <text class="stage">{{ item.stageName }}</text>
          <view v-if="item.status === 'running'" class="bars">
            <view
              v-for="day in item.totalDays"
              :key="day"
              class="bar"
              :class="barClass(item, day)"
            />
          </view>
          <text class="count num">累计发圈 {{ item.momentsCount }} 次 · 累计发群 {{ item.communityCount }} 次</text>
          <text class="angle">{{ angleOf(item).angleTitle }}</text>
          <text class="photo">配图建议：{{ angleOf(item).photoTip }}</text>
          <view class="pair gap16">
            <view class="grow">
              <PressBtn type="dark" block @click="useAngle(item.id, 'moments')">用这个角度发圈</PressBtn>
            </view>
            <view class="grow">
              <PressBtn type="text" soft block @click="useAngle(item.id, 'community')">用这个角度发群</PressBtn>
            </view>
          </view>
        </view>
      </view>

      <view class="card qr" @click="openQr">
        <view class="qr-icon">码</view>
        <view class="qr-copy">
          <view class="title-line">
            <text class="list-title">进客码</text>
            <text class="tag tag-orange">数据可追踪</text>
          </view>
          <text class="qr-desc">先扫商城码领券，领券后再加老板微信或老客群</text>
        </view>
        <text class="arrow">›</text>
      </view>
    </view>
    <TabBar current="home" />
  </view>
</template>

<script setup>
import { computed } from 'vue'
import StatusGap from '../../components/StatusGap.vue'
import TabBar from '../../components/TabBar.vue'
import PressBtn from '../../components/PressBtn.vue'
import { state, currentStore, beginGenerate, useAngle } from '../../store/index.js'
import { goalShort } from '../../data/options.js'
import { moneyFixed, moneyGrouped, moneyPlain, people, percent } from '../../utils/format.js'

const store = computed(() => currentStore())
const profile = computed(() => store.value.profile || {})
const painText = computed(() => (profile.value.painPoints || []).join(' · ') || '还没写')
const hasPlan = computed(() => (store.value.campaigns || []).length > 0)
const hasRunning = computed(() => (store.value.campaigns || []).some((item) => item.status === 'running'))

function angleOf(item) {
  const list = item.dailyAngles || []
  return list[item.angleIndex % Math.max(list.length, 1)] || {
    angleTitle: '先把今天要说的事说清楚',
    photoTip: '拍刚出锅的菜，比海报自然',
  }
}

function barClass(item, day) {
  if (day < item.currentDay) return 'done'
  if (day === item.currentDay) return 'now'
  return ''
}

function openSwitch() {
  uni.navigateTo({ url: '/pages/store/switch' })
}

function openWizard() {
  uni.navigateTo({ url: '/pages/wizard/index' })
}

function openQr() {
  uni.navigateTo({ url: '/pages/qr/index' })
}
</script>

<style scoped>
.dark {
  background: #16181D;
  border-bottom-left-radius: 48rpx;
  border-bottom-right-radius: 48rpx;
  padding: 0 28rpx 32rpx;
}

.store {
  min-height: 88rpx;
  padding: 0 24rpx;
  border-radius: 999rpx;
  background: rgba(255, 255, 255, 0.1);
  display: inline-flex;
  align-items: center;
  gap: 12rpx;
}

.dot {
  width: 16rpx;
  height: 16rpx;
  border-radius: 16rpx;
  background: #34D399;
}

.store-name {
  color: #FFFFFF;
  font-size: 30rpx;
  font-weight: 800;
  line-height: 1.3;
}

.store-tag {
  color: #94A3B8;
  font-size: 22rpx;
  font-weight: 700;
  line-height: 1.2;
  background: rgba(255, 255, 255, 0.1);
  padding: 4rpx 12rpx;
  border-radius: 8rpx;
}

.hero-top {
  margin-top: 24rpx;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12rpx;
}

.hero-label {
  color: #94A3B8;
  font-size: 24rpx;
  font-weight: 500;
  line-height: 1.4;
}

.save {
  color: #FCD34D;
  font-size: 22rpx;
  font-weight: 700;
  line-height: 1.2;
  background: rgba(252, 211, 77, 0.15);
  padding: 4rpx 12rpx;
  border-radius: 999rpx;
}

.hero-row {
  margin-top: 12rpx;
  display: flex;
  align-items: flex-end;
  gap: 8rpx;
}

.yen {
  color: #FFFFFF;
  font-size: 32rpx;
  font-weight: 800;
  line-height: 1;
}

.hero {
  color: #FFFFFF;
  font-size: 64rpx;
  font-weight: 900;
  line-height: 1;
}

.metrics {
  margin-top: 24rpx;
  padding-top: 24rpx;
  border-top: 1rpx solid rgba(255, 255, 255, 0.1);
  display: flex;
}

.metric {
  flex: 1;
}

.metric.split {
  border-left: 1rpx solid rgba(255, 255, 255, 0.1);
  padding-left: 16rpx;
}

.metric-label {
  display: block;
  color: #94A3B8;
  font-size: 24rpx;
  font-weight: 500;
  line-height: 1.4;
}

.metric-num {
  display: block;
  margin-top: 8rpx;
  color: #FFFFFF;
  font-size: 30rpx;
  font-weight: 800;
  line-height: 1.3;
}

.good {
  color: #34D399;
}

.card-title {
  font-size: 30rpx;
  font-weight: 800;
  line-height: 1.3;
  color: #0F172A;
}

.summary {
  margin-top: 16rpx;
  background: #F8F9FA;
  border-radius: 20rpx;
  padding: 24rpx;
}

.sum-name {
  font-size: 26rpx;
  font-weight: 800;
  line-height: 1.35;
  color: #0F172A;
}

.sum-price {
  font-size: 24rpx;
  font-weight: 700;
  color: #64748B;
}

.pills {
  display: flex;
  flex-wrap: wrap;
  gap: 12rpx;
  margin-top: 16rpx;
}

.pill {
  background: #FFFFFF;
  border: 1rpx solid #E2E8F0;
  border-radius: 8rpx;
  padding: 4rpx 12rpx;
  font-size: 22rpx;
  font-weight: 700;
  line-height: 1.2;
  color: #0F172A;
}

.pain {
  margin-top: 16rpx;
  padding-top: 16rpx;
  border-top: 1rpx solid #E2E8F0;
  align-items: flex-start;
  gap: 12rpx;
}

.pain-text {
  flex: 1;
  font-size: 24rpx;
  font-weight: 500;
  line-height: 1.4;
  color: #64748B;
}

.goal {
  font-size: 24rpx;
  font-weight: 800;
  line-height: 1.4;
  color: #EA580C;
}

.title-line {
  display: flex;
  align-items: center;
  gap: 12rpx;
}

.live {
  width: 16rpx;
  height: 16rpx;
  border-radius: 16rpx;
  background: #34D399;
}

.track {
  margin-top: 24rpx;
  padding-top: 24rpx;
  border-top: 1rpx solid #E2E8F0;
}

.track-title {
  flex: 1;
  font-size: 26rpx;
  font-weight: 800;
  line-height: 1.35;
  color: #0F172A;
  margin-right: 12rpx;
}

.day {
  font-size: 22rpx;
  font-weight: 700;
  color: #64748B;
}

.stage,
.count,
.photo {
  display: block;
  margin-top: 12rpx;
  font-size: 24rpx;
  font-weight: 500;
  line-height: 1.4;
}

.stage {
  color: #EA580C;
  font-weight: 700;
}

.count,
.photo {
  color: #64748B;
}

.angle {
  display: block;
  margin-top: 16rpx;
  font-size: 26rpx;
  font-weight: 800;
  line-height: 1.35;
  color: #0F172A;
}

.bars {
  display: flex;
  gap: 8rpx;
  margin-top: 16rpx;
}

.bar {
  flex: 1;
  height: 8rpx;
  border-radius: 8rpx;
  background: #E2E8F0;
}

.bar.done {
  background: #059669;
}

.bar.now {
  background: #EA580C;
}

.qr {
  display: flex;
  align-items: center;
  gap: 16rpx;
}

.qr-icon {
  width: 80rpx;
  height: 80rpx;
  border-radius: 16rpx;
  background: #FFF7ED;
  color: #EA580C;
  font-size: 26rpx;
  font-weight: 800;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.qr-copy {
  flex: 1;
  min-width: 0;
}

.list-title {
  font-size: 26rpx;
  font-weight: 800;
  line-height: 1.35;
  color: #0F172A;
}

.qr-desc {
  display: block;
  margin-top: 8rpx;
  font-size: 24rpx;
  font-weight: 500;
  line-height: 1.4;
  color: #64748B;
}
</style>
