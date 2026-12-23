<template>
  <view class="ico" :class="name" :style="{ color }">
    <view v-if="name === 'spark'" class="spark">
      <view class="bar v" />
      <view class="bar h" />
      <view class="pip a" />
      <view class="pip b" />
    </view>
    <view v-else-if="name === 'camera'" class="camera">
      <view class="bump" />
      <view class="body"><view class="lens" /></view>
    </view>
    <view v-else-if="name === 'people'" class="people">
      <view class="head one" />
      <view class="head two" />
      <view class="shoulder" />
    </view>
    <view v-else-if="name === 'bag'" class="bag">
      <view class="handle" />
      <view class="sack" />
    </view>
    <view v-else class="medal">
      <view class="ring" />
      <view class="tail" />
    </view>
  </view>
</template>

<script setup>
defineProps({
  name: { type: String, default: 'spark' },
  color: { type: String, default: 'currentColor' },
})
</script>

<style scoped>
.ico {
  width: 40rpx;
  height: 40rpx;
  position: relative;
  color: inherit;
}

.bar,
.pip,
.bump,
.body,
.lens,
.head,
.shoulder,
.handle,
.sack,
.ring,
.tail {
  position: absolute;
  background: currentColor;
  box-sizing: border-box;
}

.spark .bar.v {
  width: 4rpx;
  height: 28rpx;
  left: 18rpx;
  top: 6rpx;
  border-radius: 4rpx;
}

.spark .bar.h {
  width: 28rpx;
  height: 4rpx;
  left: 6rpx;
  top: 18rpx;
  border-radius: 4rpx;
}

.spark .pip {
  width: 6rpx;
  height: 6rpx;
  border-radius: 6rpx;
}

.spark .pip.a { left: 4rpx; top: 6rpx; }
.spark .pip.b { right: 4rpx; bottom: 6rpx; }

.camera .bump {
  width: 12rpx;
  height: 6rpx;
  left: 8rpx;
  top: 8rpx;
  border-radius: 4rpx 4rpx 0 0;
  background: transparent;
  border: 3rpx solid currentColor;
  border-bottom: none;
}

.camera .body {
  width: 32rpx;
  height: 22rpx;
  left: 4rpx;
  top: 14rpx;
  border-radius: 6rpx;
  background: transparent;
  border: 3rpx solid currentColor;
}

.camera .lens {
  width: 10rpx;
  height: 10rpx;
  left: 8rpx;
  top: 4rpx;
  border-radius: 10rpx;
  background: transparent;
  border: 3rpx solid currentColor;
}

.people .head {
  width: 10rpx;
  height: 10rpx;
  border-radius: 10rpx;
  top: 4rpx;
}

.people .head.one { left: 4rpx; }
.people .head.two { right: 6rpx; }

.people .shoulder {
  width: 32rpx;
  height: 14rpx;
  left: 4rpx;
  bottom: 4rpx;
  border-radius: 14rpx 14rpx 6rpx 6rpx;
}

.bag .handle {
  width: 16rpx;
  height: 10rpx;
  left: 12rpx;
  top: 4rpx;
  background: transparent;
  border: 3rpx solid currentColor;
  border-bottom: none;
  border-radius: 10rpx 10rpx 0 0;
}

.bag .sack {
  width: 28rpx;
  height: 20rpx;
  left: 6rpx;
  top: 14rpx;
  border-radius: 6rpx;
  background: transparent;
  border: 3rpx solid currentColor;
}

.medal .ring {
  width: 18rpx;
  height: 18rpx;
  left: 11rpx;
  top: 2rpx;
  border-radius: 18rpx;
  background: transparent;
  border: 3rpx solid currentColor;
}

.medal .tail {
  width: 16rpx;
  height: 12rpx;
  left: 12rpx;
  bottom: 4rpx;
  border-radius: 0 0 4rpx 4rpx;
}
</style>
