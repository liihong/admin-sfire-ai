<template>
  <view class="page page-tab">
    <view class="white">
      <StatusGap />
      <text class="page-title">引流选品</text>
      <text class="sub">先看成本和活动价，再决定发什么</text>
      <view class="gap16">
        <Segment :items="CATALOG_TABS" :model-value="mode" @update:model-value="mode = $event" />
      </view>
    </view>

    <view class="stack">
      <view v-if="mode === 'store' && !list.length" class="card">
        <text class="empty">还没有本店的菜</text>
        <PressBtn type="text" soft @click="openWizard">去录入菜单</PressBtn>
      </view>
      <view v-for="item in list" :key="item.id" class="card">
        <view class="row">
          <text class="tag tag-orange">{{ item.badge }}</text>
        </view>
        <text class="name">{{ item.title }}</text>
        <text class="desc">{{ item.desc }}</text>
        <view class="facts">
          <view class="fact">
            <text class="fact-label">成本</text>
            <text class="fact-num num">¥{{ moneyPlain(item.cost) }}</text>
          </view>
          <view class="fact">
            <text class="fact-label">活动价</text>
            <text class="fact-num num hot">¥{{ moneyPlain(item.price) }}</text>
          </view>
          <view class="fact">
            <text class="fact-label">回款</text>
            <text class="fact-note">{{ item.mathTip }}</text>
          </view>
        </view>
        <view v-if="item.recipe" class="extra">
          <text class="extra-label">做法</text>
          <text class="extra-body">{{ item.recipe }}</text>
          <view class="row supply">
            <text class="extra-body">供货微信 {{ item.supplier }}</text>
            <PressBtn type="text" @click="copyText(item.supplier)">复制</PressBtn>
          </view>
        </view>
        <view class="pair">
          <view class="grow">
            <PressBtn type="dark" block :disabled="item.synced" @click="markSynced(item.id)">
              {{ item.synced ? '已记到本店清单' : '同步到商城' }}
            </PressBtn>
          </view>
          <view class="grow">
            <PressBtn type="text" soft block @click="openSell(item.id)">写发圈和海报</PressBtn>
          </view>
        </view>
      </view>
    </view>
    <TabBar current="catalog" />
  </view>
</template>

<script setup>
import { computed, ref } from 'vue'
import StatusGap from '../../components/StatusGap.vue'
import TabBar from '../../components/TabBar.vue'
import Segment from '../../components/Segment.vue'
import PressBtn from '../../components/PressBtn.vue'
import { CATALOG_TABS } from '../../data/options.js'
import { moneyPlain } from '../../utils/format.js'
import { copyText } from '../../utils/toast.js'
import { currentStore, markSynced, openSell } from '../../store/index.js'

const mode = ref('store')
const store = computed(() => currentStore())
const list = computed(() => (mode.value === 'store' ? store.value.storeDishes : store.value.platformHooks) || [])

function openWizard() {
  uni.navigateTo({ url: '/pages/wizard/index' })
}
</script>

<style scoped>
.white {
  background: #FFFFFF;
  border-bottom: 1rpx solid #E2E8F0;
  padding: 0 28rpx 24rpx;
}

.page-title {
  display: block;
  font-size: 34rpx;
  font-weight: 800;
  line-height: 1.25;
  color: #0F172A;
}

.sub {
  display: block;
  margin-top: 8rpx;
  font-size: 24rpx;
  font-weight: 500;
  line-height: 1.4;
  color: #64748B;
}

.name {
  display: block;
  margin-top: 16rpx;
  font-size: 30rpx;
  font-weight: 800;
  line-height: 1.3;
  color: #0F172A;
}

.desc,
.empty {
  display: block;
  margin-top: 8rpx;
  font-size: 26rpx;
  line-height: 1.5;
  color: #64748B;
}

.empty {
  margin-bottom: 12rpx;
}

.facts {
  display: flex;
  gap: 12rpx;
  margin: 16rpx 0 24rpx;
}

.fact {
  flex: 1;
  background: #F8F9FA;
  border-radius: 20rpx;
  padding: 16rpx;
}

.fact-label {
  display: block;
  font-size: 22rpx;
  font-weight: 700;
  line-height: 1.2;
  color: #64748B;
}

.fact-num {
  display: block;
  margin-top: 8rpx;
  font-size: 26rpx;
  font-weight: 800;
  line-height: 1.35;
  color: #0F172A;
}

.fact-num.hot {
  color: #EA580C;
}

.fact-note {
  display: block;
  margin-top: 8rpx;
  font-size: 22rpx;
  font-weight: 700;
  line-height: 1.2;
  color: #059669;
}

.extra {
  background: #F8F9FA;
  border-radius: 20rpx;
  padding: 16rpx;
  margin-bottom: 16rpx;
}

.extra-label {
  display: block;
  font-size: 24rpx;
  font-weight: 800;
  line-height: 1.4;
  color: #0F172A;
}

.extra-body {
  display: block;
  margin-top: 8rpx;
  font-size: 24rpx;
  font-weight: 500;
  line-height: 1.4;
  color: #64748B;
}

.supply {
  align-items: center;
}
</style>
