<template>
  <view class="page page-tab">
    <view class="white">
      <StatusGap />
      <view class="row">
        <view>
          <text class="page-title">AI发圈</text>
          <text class="sub">像老板自己随手发的，不写硬广</text>
        </view>
        <text class="tag tag-dark">去AI味</text>
      </view>
      <view class="gap16">
        <Segment :items="MOMENT_TABS" :model-value="state.bridge.momentsMode" @update:model-value="setMomentsMode" />
      </view>
    </view>

    <view class="stack">
      <view class="card">
        <text class="block-title">口吻</text>
        <view class="grid3">
          <Chip
            v-for="item in PERSONAS"
            :key="item.id"
            :title="item.label"
            :selected="state.bridge.persona === item.id"
            @pick="setPersona(item.id)"
          />
        </view>
      </view>

      <view class="card">
        <view class="row">
          <text class="block-title">{{ state.bridge.momentsMode === 'daily' ? '选一个画面' : '选一个商品' }}</text>
          <PressBtn type="text" @click="swapPhoto(body, comment)">换一张实拍图</PressBtn>
        </view>
        <view v-if="state.bridge.momentsMode === 'daily'" class="grid2">
          <Chip
            v-for="item in DAILY_TOPICS"
            :key="item.id"
            :title="item.title"
            :desc="item.desc"
            :selected="state.bridge.dailyTopic === item.id"
            @pick="setDailyTopic(item.id)"
          />
        </view>
        <view v-else-if="goods.length" class="list">
          <Chip
            v-for="item in goods"
            :key="item.id"
            :title="item.title"
            :desc="item.mathTip"
            :extra="`¥${moneyPlain(item.price)}`"
            :selected="product && product.id === item.id"
            @pick="pickSellProduct(item.id)"
          />
        </view>
        <view v-else>
          <text class="empty">还没有菜。先把菜单写上，再来推。</text>
          <PressBtn type="text" soft @click="openWizard">去录入菜单</PressBtn>
        </view>
      </view>

      <view class="card">
        <view class="row">
          <text class="block-title">文案</text>
          <PressBtn type="text" @click="regenerateMoments(body, comment)">换一种说法</PressBtn>
        </view>
        <CopyBlock title="朋友圈正文" action="复制正文" :text="body" @copy="copyText(body)" />
        <view class="gap16">
          <CopyBlock tone="warn" title="首评" action="复制首评" :text="comment" @copy="copyText(comment)" />
        </view>
        <view v-if="state.bridge.momentsMode === 'sell' && product" class="gap24">
          <PosterCard
            :boss="store.bossTitle"
            :photo-name="product.title"
            :title="product.posterTitle || product.title"
            :price="product.price"
            :orig="product.orig"
            :limit="product.limitText"
          />
        </view>
        <text class="count num">累计发圈 {{ channelCount('moments') }} 次</text>
        <PressBtn type="dark" block :disabled="!body" @click="checkIn('moments', body)">复制文案并打卡</PressBtn>
      </view>
    </view>
    <TabBar current="moments" />
  </view>
</template>

<script setup>
import { computed } from 'vue'
import StatusGap from '../../components/StatusGap.vue'
import TabBar from '../../components/TabBar.vue'
import Segment from '../../components/Segment.vue'
import Chip from '../../components/Chip.vue'
import PressBtn from '../../components/PressBtn.vue'
import CopyBlock from '../../components/CopyBlock.vue'
import PosterCard from '../../components/PosterCard.vue'
import { MOMENT_TABS, PERSONAS, DAILY_TOPICS } from '../../data/options.js'
import { dailyCopy, sellCopy } from '../../data/copy.js'
import { moneyPlain } from '../../utils/format.js'
import { copyText } from '../../utils/toast.js'
import {
  state,
  currentStore,
  allGoods,
  channelCount,
  setMomentsMode,
  setPersona,
  setDailyTopic,
  pickSellProduct,
  regenerateMoments,
  swapPhoto,
  checkIn,
} from '../../store/index.js'

const store = computed(() => currentStore())
const goods = computed(() => allGoods())
const product = computed(() => goods.value.find((item) => item.id === state.bridge.sellProductId) || goods.value[0] || null)

const copy = computed(() => {
  if (state.bridge.overrideMoments) {
    return {
      body: state.bridge.overrideMoments.body,
      comment: state.bridge.overrideMoments.comment,
    }
  }
  if (state.bridge.momentsMode === 'daily') {
    return dailyCopy(state.bridge.dailyTopic, state.bridge.persona)
  }
  return sellCopy(state.bridge.persona, product.value)
})

const body = computed(() => copy.value.body || '')
const comment = computed(() => copy.value.comment || '')

function openWizard() {
  uni.navigateTo({ url: '/pages/wizard/index' })
}
</script>

<style scoped>
.white {
  background: #FFFFFF;
  border-bottom: 1rpx solid #E2E8F0;
  padding: 0 28rpx 24rpx;
}

.page-title {
  display: block;
  font-size: 34rpx;
  font-weight: 800;
  line-height: 1.25;
  color: #0F172A;
}

.sub {
  display: block;
  margin-top: 8rpx;
  font-size: 24rpx;
  font-weight: 500;
  line-height: 1.4;
  color: #64748B;
}

.block-title {
  display: block;
  margin-bottom: 16rpx;
  font-size: 26rpx;
  font-weight: 800;
  line-height: 1.35;
  color: #0F172A;
}

.grid3,
.grid2,
.list {
  display: flex;
  flex-wrap: wrap;
  gap: 16rpx;
}

.grid3 .chip,
.grid2 .chip,
.list .chip {
  box-sizing: border-box;
}

.grid3 > :deep(view),
.grid2 > :deep(view),
.list > :deep(view) {
  box-sizing: border-box;
}

.grid3 {
  display: grid;
  grid-template-columns: 1fr 1fr 1fr;
}

.grid2 {
  display: grid;
  grid-template-columns: 1fr 1fr;
}

.list {
  display: flex;
  flex-direction: column;
}

.empty {
  display: block;
  margin-bottom: 12rpx;
  font-size: 26rpx;
  line-height: 1.5;
  color: #64748B;
}

.count {
  display: block;
  margin: 16rpx 0;
  font-size: 24rpx;
  font-weight: 500;
  color: #64748B;
}
</style>
