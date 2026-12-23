<template>
  <view class="page page-dock">
    <SubNav title="换店" />
    <view class="stack">
      <view
        v-for="item in state.stores"
        :key="item.id"
        class="card store"
        :class="{ on: item.id === state.currentId }"
        @click="pick(item.id)"
      >
        <view>
          <text class="name">{{ item.name }}</text>
          <text class="desc">{{ item.profile.category }} · 人均 ¥{{ moneyPlain(item.profile.avgPrice) }}</text>
        </view>
        <text v-if="item.id === state.currentId" class="check">✓</text>
      </view>
      <PressBtn type="text" soft block @click="openAdd">新增门店</PressBtn>
    </view>
  </view>
</template>

<script setup>
import SubNav from '../../components/SubNav.vue'
import PressBtn from '../../components/PressBtn.vue'
import { state, switchStore } from '../../store/index.js'
import { moneyPlain } from '../../utils/format.js'

function pick(id) {
  switchStore(id)
  uni.navigateBack()
}

function openAdd() {
  uni.navigateTo({ url: '/pages/store/add' })
}
</script>

<style scoped>
.store {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16rpx;
  min-height: 88rpx;
}

.store.on {
  border: 2rpx solid #EA580C;
  background: #FFF7ED;
}

.name {
  display: block;
  font-size: 26rpx;
  font-weight: 800;
  line-height: 1.35;
  color: #0F172A;
}

.desc {
  display: block;
  margin-top: 8rpx;
  font-size: 24rpx;
  font-weight: 500;
  line-height: 1.4;
  color: #64748B;
}

.check {
  color: #EA580C;
  font-size: 32rpx;
  font-weight: 800;
}
</style>
