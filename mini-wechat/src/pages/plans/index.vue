<template>
  <view class="page page-dock">
    <SubNav title="三套方案">
      <template #right>
        <text class="edit" @click="openWizard">改档案</text>
      </template>
    </SubNav>
    <view class="stack">
      <view class="banner">
        <text class="banner-text">基于 {{ profile.storeName }} · 引流菜「{{ profile.hookDish }}」+ 增项「{{ profile.retailItem }}」</text>
        <text class="tag tag-dark">已出 3 套</text>
      </view>
      <view class="tabs">
        <view
          v-for="(item, index) in state.plans"
          :key="item.name"
          class="tab"
          :class="{ on: state.planIndex === index }"
          @click="state.planIndex = index"
        >
          <text>{{ item.name }}</text>
        </view>
      </view>
      <view v-if="plan" class="card">
        <view class="row">
          <text class="tag tag-soft">{{ plan.styleTag }}</text>
        </view>
        <text class="roi num">{{ plan.roi }}</text>
        <text class="title">{{ plan.title }}</text>
        <text class="body">{{ plan.mechanism }}</text>
        <view class="math">
          <text class="math-label">防亏算账</text>
          <text class="math-body">{{ plan.math }}</text>
        </view>
      </view>
      <view v-if="plan" class="card">
        <text class="block-title">海报预览</text>
        <PosterCard
          :boss="store.bossTitle"
          :photo-name="plan.photoName"
          :title="plan.posterTitle"
          :price="plan.price"
          :orig="plan.orig"
          :limit="plan.limit"
        />
      </view>
      <view v-if="plan" class="card">
        <text class="block-title">首日发圈文案</text>
        <CopyBlock title="朋友圈正文" action="复制正文" :text="plan.moments" @copy="copyText(plan.moments)" />
        <view class="gap16">
          <CopyBlock tone="warn" title="首评" action="复制首评" :text="plan.comment" @copy="copyText(plan.comment)" />
        </view>
      </view>
    </view>
    <view class="dock">
      <PressBtn type="primary" block :disabled="!plan" @click="adoptPlan(state.planIndex)">用这套，开始 14 天</PressBtn>
    </view>
  </view>
</template>

<script setup>
import { computed } from 'vue'
import { onShow } from '@dcloudio/uni-app'
import SubNav from '../../components/SubNav.vue'
import PressBtn from '../../components/PressBtn.vue'
import PosterCard from '../../components/PosterCard.vue'
import CopyBlock from '../../components/CopyBlock.vue'
import { state, currentStore, adoptPlan } from '../../store/index.js'
import { buildPlans } from '../../store/plans.js'
import { copyText } from '../../utils/toast.js'

const store = computed(() => currentStore())
const profile = computed(() => store.value.profile || {})
const plan = computed(() => state.plans[state.planIndex] || null)

onShow(() => {
  if (!state.plans.length) {
    state.plans = buildPlans(profile.value, store.value)
    state.planIndex = 0
  }
})

function openWizard() {
  uni.navigateTo({ url: '/pages/wizard/index' })
}
</script>

<style scoped>
.edit {
  color: #EA580C;
  font-size: 26rpx;
  font-weight: 800;
}

.banner {
  background: #16181D;
  border-radius: 20rpx;
  padding: 24rpx;
  margin-bottom: 28rpx;
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16rpx;
}

.banner-text {
  flex: 1;
  color: #94A3B8;
  font-size: 24rpx;
  font-weight: 500;
  line-height: 1.4;
}

.tabs {
  display: flex;
  gap: 12rpx;
  margin-bottom: 28rpx;
}

.tab {
  flex: 1;
  min-height: 88rpx;
  border-radius: 20rpx;
  background: #F1F5F9;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 12rpx;
}

.tab text {
  font-size: 24rpx;
  font-weight: 500;
  line-height: 1.2;
  color: #64748B;
  text-align: center;
}

.tab.on {
  background: #EA580C;
}

.tab.on text {
  color: #FFFFFF;
  font-weight: 800;
}

.roi {
  display: block;
  margin-top: 12rpx;
  font-size: 24rpx;
  font-weight: 700;
  line-height: 1.4;
  color: #059669;
}

.title {
  display: block;
  margin-top: 12rpx;
  font-size: 30rpx;
  font-weight: 800;
  line-height: 1.3;
  color: #0F172A;
}

.body {
  display: block;
  margin-top: 12rpx;
  font-size: 26rpx;
  line-height: 1.5;
  color: #0F172A;
}

.math {
  margin-top: 16rpx;
  background: rgba(5, 150, 105, 0.1);
  border-radius: 20rpx;
  padding: 16rpx;
}

.math-label,
.block-title {
  display: block;
  font-size: 26rpx;
  font-weight: 800;
  line-height: 1.35;
  color: #059669;
}

.block-title {
  color: #0F172A;
  margin-bottom: 16rpx;
}

.math-body {
  display: block;
  margin-top: 8rpx;
  font-size: 24rpx;
  font-weight: 500;
  line-height: 1.4;
  color: #059669;
}
</style>
