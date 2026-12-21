<script setup lang="ts">
import { computed } from 'vue'
import { brollName } from '../model/library'
import type { Segment, TimelineKeyword } from '../model/types'

const props = withDefaults(defineProps<{
  segment: Segment | null
  playheadMs?: number
  clipStartMs?: number
  showCaption?: boolean
  showFx?: boolean
  mainOnly?: boolean
  keywords?: TimelineKeyword[]
  compact?: boolean
}>(), {
  playheadMs: 0,
  clipStartMs: 0,
  showCaption: true,
  showFx: true,
  mainOnly: false,
  keywords: () => [],
  compact: false,
})

const brollId = computed(() => (props.mainOnly ? null : props.segment?.brollId ?? null))

const scene = computed(() => {
  if (brollId.value === 'check') return 'check'
  if (brollId.value === 'box') return 'box'
  if (brollId.value === 'pick') return 'pick'
  return props.segment?.scene ?? 'talk'
})

const caption = computed(() => {
  const text = props.segment?.text ?? ''
  if (!props.segment || props.segment.id !== 'seg-open-a' || props.compact) return text
  const tokens = text.split(/(?<=[。？，])/).filter((item) => item.length > 0)
  if (tokens.length === 0) return text
  const span = Math.max(1, props.segment.durationMs)
  const local = Math.min(span, Math.max(0, props.playheadMs - props.clipStartMs))
  const count = Math.min(tokens.length, Math.floor((local / span) * tokens.length) + 1)
  return tokens.slice(0, count).join('')
})

const activeKeywords = computed(() => {
  if (props.mainOnly || !props.showFx) return []
  return props.keywords.filter((item) => props.playheadMs >= item.startMs && props.playheadMs < item.endMs)
})

const showSpeaker = computed(() => scene.value === 'talk' || scene.value === 'question' || scene.value === 'end' || scene.value === 'price')
</script>

<template>
  <div class="ae-frame" :class="{ compact }">
    <span class="ae-frame-badge">示例画面</span>
    <div v-if="showSpeaker" class="ae-person" aria-hidden="true" />
    <div v-else-if="scene === 'orders'" class="ae-scene-orders">
      <span class="ae-chip-fake">示意订单</span>
      <span class="ae-chip-fake">已核对</span>
    </div>
    <div v-else-if="scene === 'check'" class="ae-scene-check">
      <span class="ae-chip-fake">尺码</span>
      <span class="ae-chip-fake">转账</span>
      <span class="ae-chip-fake">地址</span>
    </div>
    <div v-else-if="scene === 'pick'" class="ae-scene-pick">
      <span class="ae-chip-fake">款 A</span>
      <span class="ae-chip-fake">款 B</span>
    </div>
    <div v-else-if="scene === 'box'" class="ae-scene-box">
      <div class="ae-box" aria-hidden="true" />
      <span class="ae-chip-fake">封箱</span>
    </div>
    <div v-if="brollId" class="ae-frame-badge" style="left: auto; right: 8px">{{ brollName(brollId) }}</div>
    <p v-if="showCaption && !mainOnly && !compact" class="ae-caption">{{ caption }}</p>
    <span
      v-for="item in activeKeywords"
      :key="item.id"
      class="ae-fx"
      :data-pos="item.position"
      :style="{ color: item.color }"
    >{{ item.text }}</span>
  </div>
</template>
