<template>
  <view class="qr" :style="{ width: size }">
    <view class="grid">
      <view v-for="(on, index) in cells" :key="index" class="cell" :class="{ on }" />
    </view>
    <text class="cap">占位</text>
  </view>
</template>

<script setup>
defineProps({
  size: { type: String, default: '144rpx' },
})

const pattern = [
  1, 0, 1, 0, 1, 1, 0,
  0, 1, 1, 0, 0, 1, 1,
  1, 1, 0, 1, 0, 0, 1,
  0, 0, 1, 1, 1, 0, 0,
  1, 0, 0, 1, 0, 1, 1,
  1, 1, 0, 0, 1, 0, 1,
  0, 1, 1, 0, 1, 1, 0,
]
const cells = pattern
</script>

<style scoped>
.qr {
  background: #FFFFFF;
  border-radius: 16rpx;
  padding: 12rpx;
  box-sizing: border-box;
}

.grid {
  width: 100%;
  aspect-ratio: 1;
  display: flex;
  flex-wrap: wrap;
}

.cell {
  width: 14.28%;
  height: 14.28%;
  background: transparent;
}

.cell.on {
  background: #0F172A;
}

.cap {
  display: block;
  margin-top: 8rpx;
  text-align: center;
  font-size: 22rpx;
  font-weight: 700;
  line-height: 1.2;
  color: #64748B;
}
</style>
