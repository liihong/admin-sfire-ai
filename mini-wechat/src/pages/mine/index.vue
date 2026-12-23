<template>
  <view class="page page-tab">
    <view class="dark">
      <StatusGap />
      <view class="row">
        <view class="who">
          <text class="name">{{ store.bossTitle }} · {{ store.name }}</text>
          <text class="cat">{{ profile.category }}</text>
        </view>
        <PressBtn type="ghost" @click="openAdd">新增门店</PressBtn>
      </view>
      <view class="metrics">
        <view class="metric">
          <text class="metric-label">私域增收</text>
          <text class="metric-num num">¥{{ moneyGrouped(store.totals.revenue) }}</text>
        </view>
        <view class="metric split">
          <text class="metric-label">省下的抽成</text>
          <text class="metric-num num gold">¥{{ moneyGrouped(store.totals.saved) }}</text>
        </view>
        <view class="metric split">
          <text class="metric-label">沉淀老客</text>
          <text class="metric-num num good">{{ people(store.totals.members) }}</text>
        </view>
      </view>
    </view>

    <view class="stack">
      <view class="card hot">
        <view class="row">
          <text class="card-title">熟客</text>
          <text class="tag" :class="store.wakeupCount ? 'tag-orange' : 'tag-gray'">
            {{ store.wakeupCount ? `${store.wakeupCount} 人` : '暂无' }}
          </text>
        </view>
        <text class="reason">
          {{ store.wakeupCount ? `${store.wakeupCount} 位老客${store.wakeupReason}。` : store.wakeupReason }}
        </text>
        <PressBtn type="dark" block @click="openWakeup">打开熟客话术</PressBtn>
      </view>

      <view class="card flush">
        <view class="list-row" @click="openWizard">
          <text class="row-title">编辑门店和菜单</text>
          <text class="arrow">›</text>
        </view>
        <view class="list-row" @click="openQr">
          <text class="row-title">进客码</text>
          <text class="arrow">›</text>
        </view>
        <view class="list-row" @click="openNote">
          <text class="row-title">数据说明</text>
          <text class="demo">演示数据</text>
        </view>
      </view>
    </view>

    <uni-popup ref="notePopup" type="bottom" background-color="transparent">
      <view class="sheet">
        <view class="row">
          <text class="sheet-title">数据说明</text>
          <view class="close" @click="closeNote"><text>关闭</text></view>
        </view>
        <text class="sheet-body">首页和这里的数字是演示数据，方便看页面怎么排。还没有接口。</text>
      </view>
    </uni-popup>
    <TabBar current="mine" />
  </view>
</template>

<script setup>
import { computed, ref } from 'vue'
import StatusGap from '../../components/StatusGap.vue'
import TabBar from '../../components/TabBar.vue'
import PressBtn from '../../components/PressBtn.vue'
import { currentStore } from '../../store/index.js'
import { moneyGrouped, people } from '../../utils/format.js'

const store = computed(() => currentStore())
const profile = computed(() => store.value.profile || {})
const notePopup = ref(null)

function openAdd() {
  uni.navigateTo({ url: '/pages/store/add' })
}

function openWizard() {
  uni.navigateTo({ url: '/pages/wizard/index' })
}

function openQr() {
  uni.navigateTo({ url: '/pages/qr/index' })
}

function openWakeup() {
  uni.navigateTo({ url: '/pages/wakeup/index' })
}

function openNote() {
  notePopup.value.open()
}

function closeNote() {
  notePopup.value.close()
}
</script>

<style scoped>
.dark {
  background: #16181D;
  border-bottom-left-radius: 48rpx;
  border-bottom-right-radius: 48rpx;
  padding: 0 28rpx 32rpx;
}

.who {
  flex: 1;
  min-width: 0;
  margin-right: 16rpx;
}

.name {
  display: block;
  color: #FFFFFF;
  font-size: 34rpx;
  font-weight: 800;
  line-height: 1.25;
}

.cat {
  display: block;
  margin-top: 8rpx;
  color: #94A3B8;
  font-size: 24rpx;
  font-weight: 500;
  line-height: 1.4;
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
  padding-left: 12rpx;
}

.metric-label {
  display: block;
  color: #94A3B8;
  font-size: 22rpx;
  font-weight: 700;
  line-height: 1.2;
}

.metric-num {
  display: block;
  margin-top: 8rpx;
  color: #FFFFFF;
  font-size: 30rpx;
  font-weight: 800;
  line-height: 1.3;
}

.gold {
  color: #FCD34D;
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

.reason {
  display: block;
  margin: 16rpx 0;
  font-size: 26rpx;
  line-height: 1.5;
  color: #64748B;
}

.row-title {
  flex: 1;
  font-size: 26rpx;
  font-weight: 800;
  line-height: 1.35;
  color: #0F172A;
}

.demo {
  font-size: 24rpx;
  font-weight: 500;
  color: #64748B;
}

.sheet {
  background: #FFFFFF;
  border-radius: 24rpx 24rpx 0 0;
  padding: 16rpx 28rpx calc(32rpx + env(safe-area-inset-bottom));
}

.sheet-title {
  font-size: 30rpx;
  font-weight: 800;
  line-height: 1.3;
  color: #0F172A;
}

.close {
  min-width: 88rpx;
  min-height: 88rpx;
  display: flex;
  align-items: center;
  justify-content: flex-end;
}

.close text {
  font-size: 26rpx;
  font-weight: 700;
  color: #EA580C;
}

.sheet-body {
  display: block;
  font-size: 26rpx;
  line-height: 1.5;
  color: #0F172A;
}
</style>
