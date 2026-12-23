<template>
  <view class="tabbar">
    <view
      v-for="item in tabs"
      :key="item.key"
      class="tab"
      :class="{ on: item.key === current, down: downKey === item.key }"
      @touchstart="downKey = item.key"
      @touchend="downKey = ''"
      @touchcancel="downKey = ''"
      @click="go(item)"
    >
      <IconMark :name="item.icon" :color="item.key === current ? '#EA580C' : '#94A3B8'" />
      <text>{{ item.text }}</text>
    </view>
  </view>
</template>

<script setup>
import { ref } from 'vue'
import IconMark from './IconMark.vue'

defineProps({
  current: { type: String, default: 'home' },
})

const downKey = ref('')

const tabs = [
  { key: 'home', text: 'AI营销台', icon: 'spark', url: '/pages/home/index' },
  { key: 'moments', text: 'AI发圈', icon: 'camera', url: '/pages/moments/index' },
  { key: 'community', text: '社群运营', icon: 'people', url: '/pages/community/index' },
  { key: 'catalog', text: '引流选品', icon: 'bag', url: '/pages/catalog/index' },
  { key: 'mine', text: '战绩/我的', icon: 'medal', url: '/pages/mine/index' },
]

function go(item) {
  uni.switchTab({ url: item.url })
}
</script>

<style scoped>
.tabbar {
  position: fixed;
  left: 0;
  right: 0;
  bottom: 0;
  z-index: 30;
  display: flex;
  background: #FFFFFF;
  border-top: 1rpx solid #E2E8F0;
  padding-bottom: env(safe-area-inset-bottom);
}

.tab {
  flex: 1;
  height: 112rpx;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  color: #94A3B8;
}

.tab text {
  margin-top: 8rpx;
  font-size: 22rpx;
  font-weight: 500;
  line-height: 1.2;
  color: inherit;
}

.tab.on {
  color: #EA580C;
}

.tab.on text {
  font-weight: 700;
}

.tab.down {
  transform: scale(0.98);
}
</style>
