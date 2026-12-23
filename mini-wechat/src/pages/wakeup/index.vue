<template>
  <view class="page page-dock">
    <SubNav title="熟客话术" />
    <view class="stack">
      <text class="lead">用老板自己的微信单独发，不要群发。口吻跟现在这家店的老板一致。</text>
      <view class="card">
        <CopyBlock title="私聊稿" action="复制" :text="store.wakeupScript" @copy="copyText(store.wakeupScript)" />
      </view>
    </view>
    <view class="dock">
      <PressBtn type="primary" block @click="copyText(store.wakeupScript)">复制话术</PressBtn>
    </view>
  </view>
</template>

<script setup>
import { computed } from 'vue'
import SubNav from '../../components/SubNav.vue'
import CopyBlock from '../../components/CopyBlock.vue'
import PressBtn from '../../components/PressBtn.vue'
import { currentStore } from '../../store/index.js'
import { copyText } from '../../utils/toast.js'

const store = computed(() => currentStore())
</script>

<style scoped>
.lead {
  display: block;
  margin-bottom: 28rpx;
  font-size: 24rpx;
  font-weight: 500;
  line-height: 1.4;
  color: #64748B;
}
</style>
