<template>
  <view class="seg">
    <view
      v-for="item in items"
      :key="item.id"
      class="item"
      :class="{ on: item.id === modelValue, down: downId === item.id }"
      @touchstart="downId = item.id"
      @touchend="downId = ''"
      @click="pick(item.id)"
    >
      <text>{{ item.label }}</text>
    </view>
  </view>
</template>

<script setup>
import { ref } from 'vue'

defineProps({
  items: { type: Array, default: () => [] },
  modelValue: { type: String, default: '' },
})

const emit = defineEmits(['update:modelValue'])
const downId = ref('')

function pick(id) {
  emit('update:modelValue', id)
}
</script>

<style scoped>
.seg {
  display: flex;
  gap: 8rpx;
  background: #F1F5F9;
  padding: 8rpx;
  border-radius: 20rpx;
}

.item {
  flex: 1;
  min-height: 88rpx;
  border-radius: 16rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 8rpx;
}

.item text {
  font-size: 24rpx;
  font-weight: 500;
  line-height: 1.2;
  color: #64748B;
  text-align: center;
}

.item.on {
  background: #FFFFFF;
  box-shadow: 0 4rpx 12rpx rgba(15, 23, 42, 0.06);
}

.item.on text {
  color: #0F172A;
  font-weight: 800;
}

.item.down {
  transform: scale(0.98);
}
</style>
