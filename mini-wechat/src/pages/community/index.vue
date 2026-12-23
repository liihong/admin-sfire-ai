<template>
  <view class="page page-tab">
    <view class="white">
      <StatusGap />
      <view class="row">
        <view>
          <text class="page-title">社群运营</text>
          <text class="sub">一天三个时段，接龙、播报、迎新</text>
        </view>
        <text class="tag tag-gray">已有 {{ store.groups }} 个群</text>
      </view>
      <view class="gap16">
        <Segment :items="COMMUNITY_TABS" :model-value="state.bridge.communityTab" @update:model-value="setCommunity" />
      </view>
    </view>

    <view class="stack">
      <view class="card">
        <text class="block-title">时段</text>
        <view class="grid3">
          <Chip
            v-for="item in SLOTS"
            :key="item.id"
            :title="item.title"
            :desc="item.desc"
            :selected="state.bridge.slot === item.id"
            @pick="setCommunity(item.tab)"
          />
        </view>
      </view>

      <view v-if="state.bridge.communityTab === 'solitaire'" class="card">
        <text class="block-title">这次接龙推什么</text>
        <view v-if="goods.length" class="list">
          <Chip
            v-for="item in goods"
            :key="item.id"
            :title="item.title"
            :extra="`¥${moneyPlain(item.price)}`"
            :selected="product && product.id === item.id"
            @pick="pickCommProduct(item.id)"
          />
        </view>
        <text v-else class="empty">还没有菜，接龙会先用一句通用的。</text>
      </view>

      <view class="card">
        <CopyBlock title="群话术" action="复制" :text="text" @copy="copyText(text)" />
        <view class="tip gap16">{{ COMMUNITY_TIPS[state.bridge.communityTab] }}</view>
        <text class="count num">累计发群 {{ channelCount('community') }} 次</text>
        <PressBtn type="primary" block @click="checkIn('community', text)">复制群文案并打卡</PressBtn>
      </view>
    </view>
    <TabBar current="community" />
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
import { COMMUNITY_TABS, SLOTS } from '../../data/options.js'
import { communityCopy, COMMUNITY_TIPS } from '../../data/copy.js'
import { moneyPlain } from '../../utils/format.js'
import { copyText } from '../../utils/toast.js'
import {
  state,
  currentStore,
  allGoods,
  channelCount,
  setCommunity,
  pickCommProduct,
  checkIn,
} from '../../store/index.js'

const store = computed(() => currentStore())
const goods = computed(() => allGoods())
const product = computed(() => goods.value.find((item) => item.id === state.bridge.commProductId) || goods.value[0] || null)
const text = computed(() => communityCopy(
  store.value,
  state.bridge.communityTab,
  product.value,
  state.bridge.overrideCommunity,
))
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

.grid3 {
  display: grid;
  grid-template-columns: 1fr 1fr 1fr;
  gap: 16rpx;
}

.list {
  display: flex;
  flex-direction: column;
  gap: 16rpx;
}

.empty,
.count {
  display: block;
  font-size: 24rpx;
  font-weight: 500;
  line-height: 1.4;
  color: #64748B;
}

.count {
  margin: 16rpx 0;
}
</style>
