<template>
  <view class="block" :class="tone">
    <view class="head">
      <text class="name">{{ title }}</text>
      <view class="hit" @click="$emit('copy')">
        <text>{{ action }}</text>
      </view>
    </view>
    <text class="body" selectable>{{ text }}</text>
  </view>
</template>

<script setup>
defineProps({
  title: { type: String, default: '' },
  action: { type: String, default: '复制' },
  text: { type: String, default: '' },
  tone: { type: String, default: 'plain' },
})

defineEmits(['copy'])
</script>

<style scoped>
.block {
  border-radius: 20rpx;
  padding: 24rpx;
}

.plain {
  background: #F8F9FA;
}

.warn {
  background: #FFFBEB;
}

.head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16rpx;
  margin-bottom: 16rpx;
}

.name {
  flex: 1;
  font-size: 24rpx;
  font-weight: 700;
  line-height: 1.4;
  color: #64748B;
}

.warn .name {
  color: #92400E;
}

.hit {
  min-height: 88rpx;
  display: flex;
  align-items: center;
  padding: 0 8rpx;
}

.hit text {
  font-size: 24rpx;
  font-weight: 800;
  line-height: 1.2;
  color: #EA580C;
}

.warn .hit text {
  color: #92400E;
}

.body {
  display: block;
  font-size: 26rpx;
  font-weight: 400;
  line-height: 1.5;
  color: #0F172A;
  white-space: pre-wrap;
}
</style>
