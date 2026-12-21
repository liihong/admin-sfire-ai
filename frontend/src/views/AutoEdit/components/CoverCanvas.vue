<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'
import { usePhoto } from '../model/photos'
import { paintCover } from '../model/coverPaint'
import type { CoverCandidate } from '../model/types'

const props = withDefaults(defineProps<{
  candidate: CoverCandidate
  ratio: '3:4' | '9:16'
  scale?: number
  y?: number
  preview?: 'full' | 'plain' | 'title'
  photoId?: string
  placeholder?: boolean
}>(), {
  scale: 100,
  y: 69,
  preview: 'full',
  placeholder: false,
})

const canvasRef = ref<HTMLCanvasElement | null>(null)
const warning = ref('')

const { photo, error } = usePhoto(() => props.photoId)
let revision = 0

async function render(type: 'full' | 'plain' | 'title') {
  if (props.photoId && !photo.value && type !== 'title') throw new Error('请先加载封面照片')
  const canvas = document.createElement('canvas')
  await paintCover(canvas, {
    candidate: props.candidate, ratio: props.ratio, scale: props.scale, y: props.y,
    photo: photo.value, placeholder: props.placeholder, type,
  })
  return canvas
}

async function paint() {
  const request = ++revision
  const canvas = canvasRef.value
  if (!canvas) return
  warning.value = ''
  if (props.photoId && !photo.value) {
    canvas.width = 0
    if (error.value) warning.value = '照片不可用，请重新选择'
    return
  }
  try {
    const frame = await render(props.preview)
    if (request !== revision) return
    canvas.width = frame.width
    canvas.height = frame.height
    canvas.getContext('2d')?.drawImage(frame, 0, 0)
  } catch {
    if (request === revision) warning.value = '底图不可用，请更换照片'
  }
}

watch([props, photo, error], paint, { deep: true })
onMounted(paint)

defineExpose({
  warning,
  exportPng: async (type: 'full' | 'plain' | 'title') => {
    const canvas = await render(type)
    const link = document.createElement('a')
    const names = { full: '封面', plain: '无字底图', title: '透明标题' }
    link.download = `${names[type]}${props.ratio === '9:16' ? '9x16' : '3x4'}.png`
    link.href = canvas.toDataURL('image/png')
    link.click()
  },
})
</script>

<template>
  <div class="ae-cover-preview">
    <canvas ref="canvasRef" class="ae-cover-canvas-el" :data-ratio="ratio" />
    <p v-if="warning" class="ae-error">{{ warning }}</p>
  </div>
</template>
