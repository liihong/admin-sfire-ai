<script setup lang="ts">
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import type { CoverCandidate } from '../model/types'

const props = withDefaults(defineProps<{
  candidate: CoverCandidate
  ratio: '3:4' | '9:16'
  preview?: 'full' | 'plain' | 'title'
  interactive?: boolean
}>(), {
  preview: 'full',
  interactive: false,
})

const emit = defineEmits<{
  move: [which: 'line1' | 'line2', x: number, y: number]
}>()

const canvasRef = ref<HTMLElement | null>(null)
const line1Ref = ref<HTMLElement | null>(null)
const line2Ref = ref<HTMLElement | null>(null)
const warning = ref('')

const showPhoto = computed(() => props.preview !== 'title')
const showText = computed(() => props.preview !== 'plain')

function clamp(value: number): number {
  return Math.min(92, Math.max(8, value))
}

function onPointerDown(which: 'line1' | 'line2', event: PointerEvent) {
  if (!props.interactive || !canvasRef.value) return
  const canvas = canvasRef.value
  const target = event.currentTarget as HTMLElement
  target.setPointerCapture(event.pointerId)
  const move = (ev: PointerEvent) => {
    const rect = canvas.getBoundingClientRect()
    const x = clamp(((ev.clientX - rect.left) / rect.width) * 100)
    const y = clamp(((ev.clientY - rect.top) / rect.height) * 100)
    emit('move', which, Math.round(x), Math.round(y))
  }
  const up = () => {
    target.removeEventListener('pointermove', move)
    target.removeEventListener('pointerup', up)
  }
  target.addEventListener('pointermove', move)
  target.addEventListener('pointerup', up)
}

function measure() {
  const canvas = canvasRef.value?.getBoundingClientRect()
  const a = line1Ref.value?.getBoundingClientRect()
  const b = line2Ref.value?.getBoundingClientRect()
  // 缩略图和侧栏小预览不提示裁切，只检查正在编辑的那张封面
  if (!props.interactive || !canvas || !showText.value) {
    warning.value = ''
    return
  }
  const boxes = [a, b].filter((item): item is DOMRect => !!item)
  const overflow = boxes.some((box) => box.left < canvas.left - 1 || box.right > canvas.right + 1 || box.top < canvas.top - 1 || box.bottom > canvas.bottom + 1)
  let overlap = false
  if (a && b) {
    const width = Math.min(a.right, b.right) - Math.max(a.left, b.left)
    const height = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top)
    if (width > 0 && height > 0) {
      const area = width * height
      const minArea = Math.min(a.width * a.height, b.width * b.height)
      overlap = minArea > 0 && area / minArea > 0.45
    }
  }
  if (overflow && overlap) warning.value = '文字超出裁切区，并且两行叠在一起了。'
  else if (overflow) warning.value = '有文字超出裁切区。'
  else if (overlap) warning.value = '两行字叠在一起了。'
  else warning.value = ''
}

watch(() => [props.candidate, props.ratio, props.preview], () => {
  void nextTick(measure)
}, { deep: true })

onMounted(() => {
  void nextTick(measure)
})

defineExpose({ warning })
</script>

<template>
  <div class="ae-cover-preview">
    <div
      ref="canvasRef"
      class="ae-cover-canvas"
      :data-ratio="ratio"
      :style="preview === 'title' ? { background: 'repeating-conic-gradient(#d0d5dd 0% 25%, #f4f6f8 0% 50%) 0 0 / 16px 16px' } : undefined"
    >
      <div
        v-if="showPhoto"
        class="ae-cover-bg"
        :style="{ filter: candidate.layered ? `blur(${candidate.blur}px)` : 'none', background: candidate.bg === 'price' ? '#3d4c63' : candidate.bg === 'face' ? '#6d5344' : '#c4b09a' }"
      />
      <div v-if="showPhoto && candidate.bg !== 'face'" class="ae-cover-subject">
        <div class="ae-person" aria-hidden="true" />
      </div>
      <div v-if="showPhoto && candidate.bg === 'face'" class="ae-person" aria-hidden="true" />
      <div
        v-if="showText"
        ref="line1Ref"
        class="ae-cover-line"
        :style="{ left: candidate.line1.x + '%', top: candidate.line1.y + '%', color: candidate.line1.color, fontSize: candidate.line1.size + 'px' }"
        @pointerdown="onPointerDown('line1', $event)"
      >{{ candidate.line1.text }}</div>
      <div
        v-if="showText"
        ref="line2Ref"
        class="ae-cover-line"
        :style="{ left: candidate.line2.x + '%', top: candidate.line2.y + '%', color: candidate.line2.color, fontSize: candidate.line2.size + 'px' }"
        @pointerdown="onPointerDown('line2', $event)"
      >{{ candidate.line2.text }}</div>
    </div>
    <p v-if="warning" class="ae-error">{{ warning }}</p>
  </div>
</template>
