<template>
  <view
    class="chip"
    :class="{ on: selected, down }"
    @touchstart="down = true"
    @touchend="down = false"
    @touchcancel="down = false"
    @mousedown="down = true"
    @mouseup="down = false"
    @mouseleave="down = false"
    @click="$emit('pick')"
  >
    <view class="line">
      <text class="title">{{ title }}</text>
      <text v-if="extra" class="extra num">{{ extra }}</text>
    </view>
    <text v-if="desc" class="desc">{{ desc }}</text>
  </view>
</template>

<script setup>
import { ref } from 'vue'

defineProps({
  title: { type: String, default: '' },
  desc: { type: String, default: '' },
  extra: { type: String, default: '' },
  selected: { type: Boolean, default: false },
})

defineEmits(['pick'])
const down = ref(false)
</script>

<style scoped>
.chip {
  border: 2rpx solid #E2E8F0;
  background: #F1F5F9;
  border-radius: 20rpx;
  padding: 16rpx;
  min-height: 88rpx;
  box-sizing: border-box;
}

.chip.on {
  border-color: #EA580C;
  background: #FFF7ED;
}

.chip.down {
  transform: scale(0.98);
}

.line {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12rpx;
}

.title {
  font-size: 26rpx;
  font-weight: 500;
  line-height: 1.35;
  color: #64748B;
  text-align: left;
}

.chip.on .title {
  font-weight: 800;
  color: #0F172A;
}

.extra {
  font-size: 24rpx;
  font-weight: 800;
  color: #EA580C;
  flex-shrink: 0;
}

.desc {
  display: block;
  margin-top: 8rpx;
  font-size: 24rpx;
  font-weight: 500;
  line-height: 1.4;
  color: #64748B;
  text-align: left;
}
</style>
