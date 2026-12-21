<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { Pause, Play, Repeat2, SkipBack, Volume2, VolumeX } from 'lucide-vue-next'
import {
  chapterAtCutTime,
  chapterByIndex,
  cutDuration,
  formatSampleClock,
  sampleFxSrc,
  sampleVideoSrc,
  sourceTimeOf,
} from '../model/samplePack'

const props = withDefaults(defineProps<{
  order: number[]
  excluded: number[]
  openingChapter: number
  playhead: number
  playing: boolean
  muted: boolean
  looping: boolean
  clean?: boolean
  fxOnly?: boolean
  overlaySrc?: string | null
  overlayOffset?: number
  badge: string
  title: string
  tag?: string
  showModeSwitch?: boolean
}>(), {
  clean: false,
  fxOnly: false,
  overlaySrc: null,
  overlayOffset: 0,
  tag: '',
  showModeSwitch: false,
})

const emit = defineEmits<{
  seek: [time: number]
  toggle: []
  skipStart: []
  toggleLoop: []
  toggleMute: []
  changeClean: [clean: boolean]
}>()

const videoRef = ref<HTMLVideoElement | null>(null)
const overlayRef = ref<HTMLVideoElement | null>(null)
const fxRef = ref<HTMLAudioElement | null>(null)
const mediaReady = ref(true)
const fxError = ref(false)
const dimensions = ref('')
function loaded() {
  const media = videoRef.value
  dimensions.value = media ? media.videoWidth + ' × ' + media.videoHeight : ''
  syncMedia()
}
watch(() => props.clean, () => { mediaReady.value = true })
const duration = computed(() => cutDuration(props.order, props.excluded, props.openingChapter))
const percent = computed(() => (duration.value <= 0 ? 0 : (props.playhead / duration.value) * 100))
const amb = computed(() => chapterByIndex(chapterAtCutTime(props.order, props.excluded, props.openingChapter, props.playhead), props.openingChapter).thumb)

function syncMedia() {
  const video = videoRef.value
  if (!video || !mediaReady.value) return
  const source = sourceTimeOf(props.order, props.excluded, props.openingChapter, props.playhead)
  if (Math.abs(video.currentTime - source) > (props.playing ? 0.12 : 0.002)) video.currentTime = source
  video.muted = props.muted || props.fxOnly
  if (props.playing && video.paused) void video.play().catch(() => undefined)
  else if (!props.playing) video.pause()
  const fx = fxRef.value
  if (fx) {
    fx.muted = props.muted
    if (props.fxOnly && props.playing) {
      if (Math.abs(fx.currentTime - source) > 0.12) fx.currentTime = source
      if (fx.paused) void fx.play().catch(() => undefined)
    } else {
      fx.pause()
    }
  }
  const overlay = overlayRef.value
  if (overlay && props.overlaySrc) {
    const local = Math.max(0, props.overlayOffset)
    if (Math.abs(overlay.currentTime - local) > 0.13) overlay.currentTime = local
    if (props.playing && !props.clean && overlay.paused) void overlay.play().catch(() => undefined)
    else if (!props.playing || props.clean) overlay.pause()
  }
}

watch(() => [props.playhead, props.playing, props.muted, props.clean, props.fxOnly, props.overlaySrc, props.overlayOffset, props.order, props.excluded, props.openingChapter], () => {
  syncMedia()
}, { flush: 'post' })

function onError() {
  mediaReady.value = false
}

onBeforeUnmount(() => {
  videoRef.value?.pause()
  overlayRef.value?.pause()
  fxRef.value?.pause()
})
</script>

<template>
  <div class="ae-cut-player">
    <div class="ae-cut-player-head">
      <h2>{{ title }}</h2>
      <div v-if="showModeSwitch" class="ae-seg">
        <button type="button" :class="{ on: !clean }" @click="emit('changeClean', false)">带字预览</button>
        <button type="button" :class="{ on: clean }" @click="emit('changeClean', true)">无字主轨</button>
      </div>
      <span v-else-if="tag" class="ae-tag">{{ tag }}</span>
    </div>
    <div class="ae-cut-screen">
      <div class="ae-cut-amb" :style="{ backgroundImage: `url(${amb})` }" />
      <div class="ae-cut-viewport">
        <video
          v-if="mediaReady"
          :key="sampleVideoSrc(clean)"
          ref="videoRef"
          :src="sampleVideoSrc(clean)"
          playsinline
          preload="auto"
          @click="emit('toggle')"
          @loadedmetadata="loaded"
          @error="onError"
        />
        <video
          v-if="overlaySrc && !clean"
          ref="overlayRef"
          class="ae-cut-overlay"
          @loadedmetadata="syncMedia"
          @click="emit('toggle')"
          :src="overlaySrc"
          muted
          playsinline
        />
        <p v-else-if="!mediaReady" class="ae-cut-fallback">示例画面暂不可用，当前仍按样片时间表预演。</p>
      </div>
      <div class="ae-cut-badge">{{ badge }}</div>
      <span v-if="mediaReady && dimensions" class="ae-proxy" title="压缩测试样片，仅用于核对内容与时间，无法代表成片清晰度">预览 {{ dimensions }}</span>
    </div>
    <input
      class="ae-cut-pos"
      type="range"
      min="0"
      :max="duration"
      step="0.01"
      :value="playhead"
      :style="{ '--pct': percent + '%' }"
      aria-label="播放位置"
      @input="emit('seek', Number(($event.target as HTMLInputElement).value))"
    >
    <div class="ae-cut-ctl">
      <button type="button" class="ae-cut-play" :aria-label="playing ? '暂停' : '播放'" @click="emit('toggle')">
        <Pause v-if="playing" :size="16" />
        <Play v-else :size="16" />
      </button>
      <button type="button" title="回到开头" @click="emit('skipStart')">
        <SkipBack :size="17" />
      </button>
      <small>{{ formatSampleClock(playhead) }} / {{ formatSampleClock(duration) }}</small>
      <span class="ae-cut-space" />
      <button type="button" title="循环当前段" :class="{ active: looping }" @click="emit('toggleLoop')">
        <Repeat2 :size="17" />
      </button>
      <button type="button" title="静音切换" @click="emit('toggleMute')">
        <VolumeX v-if="muted" :size="17" />
        <Volume2 v-else :size="17" />
      </button>
    </div>
    <p v-if="fxError && fxOnly" class="ae-error">音效样轨不可用，请切回混音。</p>
    <audio ref="fxRef" @error="fxError = true" :src="sampleFxSrc()" preload="auto" />
  </div>
</template>
