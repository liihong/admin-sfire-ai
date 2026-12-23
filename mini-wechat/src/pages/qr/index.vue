<template>
  <view class="page page-dock">
    <SubNav title="进客码" />
    <view class="stack">
      <view class="card step1">
        <text class="tag tag-orange">第 1 步</text>
        <text class="title">先扫商城码领券</text>
        <text class="body">{{ store.qrGift }}。顾客扫这个码领券，访问和新会员记在营销台顶部。</text>
        <view class="code">
          <QrMark size="220rpx" />
        </view>
      </view>
      <view class="card step2">
        <text class="tag tag-dark">第 2 步</text>
        <text class="title light">领完券，再加老板微信或老客群</text>
        <text class="body dim">领到券之后再弹出老板微信或老客群。人就留下来了。</text>
        <view class="code">
          <QrMark size="220rpx" />
        </view>
      </view>
    </view>
    <view class="dock">
      <PressBtn type="dark" block @click="toast('演示页，先不下载')">保存这张桌贴</PressBtn>
    </view>
  </view>
</template>

<script setup>
import { computed } from 'vue'
import SubNav from '../../components/SubNav.vue'
import QrMark from '../../components/QrMark.vue'
import PressBtn from '../../components/PressBtn.vue'
import { currentStore } from '../../store/index.js'
import { toast } from '../../utils/toast.js'

const store = computed(() => currentStore())
</script>

<style scoped>
.step1 {
  background: #FFF7ED;
  border-color: #FED7AA;
}

.step2 {
  background: #16181D;
  border-color: #16181D;
}

.tag {
  display: inline-block;
}

.title {
  display: block;
  margin-top: 16rpx;
  font-size: 30rpx;
  font-weight: 800;
  line-height: 1.3;
  color: #0F172A;
}

.title.light {
  color: #FFFFFF;
}

.body {
  display: block;
  margin-top: 12rpx;
  font-size: 26rpx;
  line-height: 1.5;
  color: #0F172A;
}

.body.dim {
  color: #94A3B8;
}

.code {
  margin-top: 24rpx;
  display: flex;
  justify-content: center;
}
</style>
