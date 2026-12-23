<template>
  <view
    class="btn"
    :class="[type, { block, disabled, down, soft }]"
    @touchstart="press(true)"
    @touchend="press(false)"
    @touchcancel="press(false)"
    @mousedown="press(true)"
    @mouseup="press(false)"
    @mouseleave="press(false)"
    @click="onClick"
  >
    <text class="label"><slot /></text>
  </view>
</template>

<script setup>
import { ref } from 'vue'

const props = defineProps({
  type: { type: String, default: 'primary' },
  block: { type: Boolean, default: false },
  disabled: { type: Boolean, default: false },
  soft: { type: Boolean, default: false },
})

const emit = defineEmits(['click'])
const down = ref(false)

function press(value) {
  if (props.disabled) return
  down.value = value
}

function onClick() {
  if (props.disabled) return
  emit('click')
}
</script>

<style scoped>
.btn {
  min-height: 88rpx;
  padding: 16rpx 24rpx;
  border-radius: 24rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  box-sizing: border-box;
}

.btn.block {
  width: 100%;
}

.label {
  font-size: 24rpx;
  font-weight: 800;
  line-height: 1.2;
  text-align: center;
}

.primary {
  background: #EA580C;
}

.primary .label {
  color: #FFFFFF;
}

.primary.down {
  background: #C2410C;
  transform: scale(0.98);
}

.dark {
  background: #16181D;
}

.dark .label {
  color: #FFFFFF;
}

.dark.down {
  background: #0F172A;
  transform: scale(0.98);
}

.text {
  background: transparent;
  border-radius: 20rpx;
}

.text .label {
  color: #EA580C;
}

.text.soft {
  background: #FFF7ED;
}

.text.down,
.ghost.down {
  transform: scale(0.98);
}

.ghost {
  background: #FFFFFF;
  border: 1rpx solid #E2E8F0;
}

.ghost .label {
  color: #0F172A;
}

.disabled {
  background: #E2E8F0 !important;
  border-color: transparent !important;
}

.disabled .label {
  color: #94A3B8 !important;
}
</style>
