<template>
  <view class="nav">
    <StatusGap />
    <view class="bar">
      <view class="hit" @click="back">
        <text>{{ backText }}</text>
      </view>
      <text class="title">{{ title }}</text>
      <view class="hit end">
        <slot name="right" />
      </view>
    </view>
  </view>
</template>

<script setup>
import StatusGap from './StatusGap.vue'

defineProps({
  title: { type: String, default: '' },
  backText: { type: String, default: '返回' },
})

function back() {
  const pages = getCurrentPages()
  if (pages.length > 1) {
    uni.navigateBack()
    return
  }
  uni.switchTab({ url: '/pages/home/index' })
}
</script>

<style scoped>
.nav {
  background: #FFFFFF;
  border-bottom: 1rpx solid #E2E8F0;
}

.bar {
  min-height: 88rpx;
  padding: 0 12rpx;
  display: flex;
  align-items: center;
}

.hit {
  min-width: 120rpx;
  min-height: 88rpx;
  display: flex;
  align-items: center;
  padding: 0 16rpx;
}

.hit text,
.end {
  font-size: 26rpx;
  font-weight: 700;
  color: #0F172A;
}

.end {
  justify-content: flex-end;
  margin-left: auto;
}

.title {
  flex: 1;
  text-align: center;
  font-size: 34rpx;
  font-weight: 800;
  line-height: 1.25;
  color: #0F172A;
}
</style>
