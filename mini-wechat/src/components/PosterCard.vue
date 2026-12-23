<template>
  <view class="poster">
    <view class="photo">
      <text class="boss">{{ boss }} · 专享</text>
      <text class="dish">{{ photoName }}</text>
      <view class="shade">
        <text class="headline">{{ title }}</text>
      </view>
    </view>
    <view class="foot">
      <view class="price-col">
        <view class="price-row">
          <text class="yen">¥</text>
          <text class="price num">{{ priceText }}</text>
          <text class="orig num">¥{{ origText }}</text>
        </view>
        <text class="limit">{{ limit }}</text>
      </view>
      <view class="code">
        <QrMark size="112rpx" />
      </view>
    </view>
  </view>
</template>

<script setup>
import { computed } from 'vue'
import { moneyPlain } from '../utils/format.js'
import QrMark from './QrMark.vue'

const props = defineProps({
  boss: { type: String, default: '老板' },
  photoName: { type: String, default: '' },
  title: { type: String, default: '' },
  price: { type: [Number, String], default: 0 },
  orig: { type: [Number, String], default: 0 },
  limit: { type: String, default: '' },
})

const priceText = computed(() => moneyPlain(props.price))
const origText = computed(() => moneyPlain(props.orig))
</script>

<style scoped>
.poster {
  border-radius: 24rpx;
  overflow: hidden;
  background: #D9381E;
}

.photo {
  position: relative;
  height: 280rpx;
  background: #16181D;
}

.boss {
  position: absolute;
  top: 16rpx;
  left: 16rpx;
  background: #FFFFFF;
  color: #0F172A;
  font-size: 22rpx;
  font-weight: 700;
  line-height: 1.2;
  padding: 4rpx 12rpx;
  border-radius: 8rpx;
  z-index: 2;
}

.dish {
  position: absolute;
  left: 28rpx;
  right: 28rpx;
  top: 88rpx;
  color: #FFFFFF;
  font-size: 30rpx;
  font-weight: 800;
  line-height: 1.3;
}

.shade {
  position: absolute;
  left: 0;
  right: 0;
  bottom: 0;
  height: 140rpx;
  padding: 28rpx;
  display: flex;
  align-items: flex-end;
  background: linear-gradient(to top, rgba(22, 24, 29, 0.92), rgba(22, 24, 29, 0));
}

.headline {
  color: #FFFFFF;
  font-size: 30rpx;
  font-weight: 800;
  line-height: 1.3;
}

.foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16rpx;
  padding: 24rpx;
}

.price-row {
  display: flex;
  align-items: flex-end;
  gap: 8rpx;
}

.yen,
.price {
  color: #FCD34D;
  font-weight: 900;
  line-height: 1;
}

.yen {
  font-size: 24rpx;
}

.price {
  font-size: 40rpx;
}

.orig {
  color: #FFFFFF;
  font-size: 24rpx;
  font-weight: 500;
  line-height: 1.2;
  text-decoration: line-through;
}

.limit {
  display: block;
  margin-top: 8rpx;
  color: #FFFFFF;
  font-size: 24rpx;
  font-weight: 500;
  line-height: 1.4;
}

.code {
  background: #FFFFFF;
  border-radius: 16rpx;
  padding: 8rpx;
}
</style>
