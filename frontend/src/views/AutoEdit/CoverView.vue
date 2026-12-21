<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Download, Eye, ImagePlus, Play } from 'lucide-vue-next'
import CoverCanvas from './components/CoverCanvas.vue'
import { savePhoto, usePhoto } from './model/photos'
import { buildTimeline } from './model/timeline'
import { coverDataUrl } from './model/coverPaint'
import { DINGMA_COVERS, cutOffset, keptChapterIndexes } from './model/samplePack'
import { getTask, updateCover } from './model/store'
import type { CoverCandidate } from './model/types'

const route = useRoute()
const router = useRouter()
const task = computed(() => getTask(String(route.params.taskId ?? '')))
const { photo, error: photoError } = usePhoto(() => task.value?.cover.photoId)
const loadingPhoto = ref(false)
const tinyOpen = ref(false)
const thumbs = ref<Record<string, string>>({})
const canvasRef = ref<{ exportPng: (type: 'full' | 'plain' | 'title') => Promise<void> } | null>(null)
const colors = ['#ffda72', '#acddff', '#ffffff']

const candidate = computed(() => task.value?.cover.candidates.find((item) => item.id === task.value?.cover.active) ?? null)
const kept = computed(() => task.value ? keptChapterIndexes(task.value.chapterOrder, task.value.chapterExcluded) : [])
const options = computed(() => task.value?.sampleId ? DINGMA_COVERS : [
  { id: 'A' as const, name: '步骤', quote: '早餐要热，步骤要少。', chapterIndex: 0 },
  { id: 'B' as const, name: '技巧', quote: '锅热了再放蛋，不要一起倒进去。', chapterIndex: 1 },
  { id: 'C' as const, name: '时间', quote: '十分钟之内端上桌就行。', chapterIndex: 3 },
])
const activeMeta = computed(() => options.value.find(item => item.id === task.value?.cover.active) ?? options.value[0]!)
function hasQuote(index: number) {
  if (!task.value) return false
  if (task.value.sampleId) return kept.value.includes(index)
  return buildTimeline(task.value).some(clip => clip.segment.sourceOrder === index)
}
const quoteReady = computed(() => hasQuote(activeMeta.value.chapterIndex))
const coverY = computed(() => (task.value?.cover.ratio === '9:16' ? task.value.cover.y916 : task.value?.cover.y34) ?? 69)

function patchCandidate(recipe: (item: CoverCandidate) => void) {
  const current = task.value
  if (!current) return
  updateCover(current, (cover) => {
    const item = cover.candidates.find((entry) => entry.id === cover.active)
    if (item) recipe(item)
  }, true)
}

function setActive(id: 'A' | 'B' | 'C') {
  const current = task.value
  if (!current) return
  updateCover(current, (cover) => {
    cover.active = id
  }, false)
}

function setRatio(ratio: '3:4' | '9:16') {
  const current = task.value
  if (!current) return
  updateCover(current, (cover) => {
    cover.ratio = ratio
  }, true)
}

function setColor(color: string) {
  patchCandidate((item) => {
    item.line2.color = color
  })
}

function setScale(scale: number) {
  const current = task.value
  if (!current) return
  updateCover(current, (cover) => {
    cover.scale = scale
  }, true)
}

function setY(y: number) {
  const current = task.value
  if (!current) return
  updateCover(current, (cover) => {
    if (cover.ratio === '9:16') cover.y916 = y
    else cover.y34 = y
  }, true)
}

async function onPhoto(event: Event) {
  const current = task.value
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  input.value = ''
  if (!file || !current || loadingPhoto.value) return
  loadingPhoto.value = true
  try {
    const id = await savePhoto(file)
    updateCover(current, cover => { cover.photoId = id }, true)
  } catch {
    ElMessage.error('照片读取或本机保存失败，请重新选择')
  } finally {
    loadingPhoto.value = false
  }
}

let generation = 0
async function refreshThumbs() {
  const current = task.value
  if (!current) return
  const request = ++generation
  const next: Record<string, string> = {}
  for (const item of current.cover.candidates) {
    next[item.id] = await coverDataUrl({
      candidate: item,
      ratio: '3:4',
      scale: current.cover.scale,
      y: current.cover.y34,
      photo: photo.value,
      placeholder: !current.sampleId,
    })
  }
  if (request === generation) thumbs.value = next
}

async function exportPic(type: 'full' | 'plain' | 'title') {
  try {
    await canvasRef.value?.exportPng(type)
  } catch {
    ElMessage.error('请确认底图可用后再导出')
  }
}

function replay() {
  const current = task.value
  if (!current) return
  const index = activeMeta.value.chapterIndex
  const delta = current.cover.active === 'B' && current.openingChapter !== 2 ? 1.47 : current.cover.active === 'C' ? 2.772 : 0
  const time = current.sampleId
    ? cutOffset(current.chapterOrder, current.chapterExcluded, current.openingChapter, index) + delta
    : (buildTimeline(current).find(clip => clip.segment.sourceOrder === index)?.startMs ?? 0) / 1000
  void router.push({ path: `/auto-edit/${current.id}/review`, query: { t: time.toFixed(3) } })
}

async function chooseAndGo() {
  const current = task.value
  if (!current) return
  if (loadingPhoto.value || photoError.value || (current.cover.photoId && !photo.value)) {
    ElMessage.warning('请确认照片已加载，或恢复原底图')
    return false
  }
  if (!candidate.value?.line1.text.trim() && !candidate.value?.line2.text.trim()) {
    ElMessage.warning('请填写至少一行标题，也可从顶部直接跳到剪映交接')
    return false
  }
  if (!quoteReady.value) {
    try {
      await ElMessageBox.confirm('这版封面的依据已删掉。请检查新标题在片中是否还有对应原话。', '封面依据', {
        confirmButtonText: '我已核对，继续交接',
        cancelButtonText: '返回修改',
      })
    } catch {
      return
    }
  }
  updateCover(current, (cover) => {
    cover.selected = cover.active
  }, true)
  return true
}

watch([() => task.value?.cover, photo], (_, __, cleanup) => {
  const timer = window.setTimeout(() => {
    void refreshThumbs().catch(() => { thumbs.value = {} })
  }, 100)
  cleanup(() => window.clearTimeout(timer))
}, { deep: true, immediate: true })

defineExpose({ chooseAndGo })
</script>

<template>
  <div v-if="task && candidate" class="ae-cover-page">
    <div class="ae-cover-left">
      <h2 class="ae-hrow">封面方向</h2>
      <div class="ae-covertray">
        <button
          v-for="item in options"
          :key="item.id"
          type="button"
          class="ae-candidate"
          :class="{ chosen: task.cover.active === item.id }"
          @click="setActive(item.id)"
        >
          <img v-if="thumbs[item.id]" :src="thumbs[item.id]" alt="">
          <div>
            <small>方向 {{ item.id }}</small>
            <b>{{ item.name }}</b>
            <small>{{ hasQuote(item.chapterIndex) ? '有对应原话' : '原话已去掉' }}</small>
          </div>
        </button>
      </div>
      <div class="ae-proof">
        <b>标题依据</b>
        「{{ activeMeta.quote }}」<br>
        <button v-if="quoteReady" type="button" class="ae-mini" @click="replay"><Play :size="12" />回看片段</button>
        <span v-else>对应内容已移除，建议换标题。</span>
        <div class="ae-muted">改字后请再核对原意。</div>
      </div>
    </div>
    <div class="ae-art">
      <div class="ae-seg">
        <button type="button" :class="{ on: task.cover.ratio === '3:4' }" @click="setRatio('3:4')">3:4 列表封面</button>
        <button type="button" :class="{ on: task.cover.ratio === '9:16' }" @click="setRatio('9:16')">9:16 竖屏</button>
      </div>
      <div class="ae-canvaswrap">
        <CoverCanvas ref="canvasRef" :candidate="candidate" :ratio="task.cover.ratio" :scale="task.cover.scale" :y="coverY" :photo-id="task.cover.photoId" :placeholder="!task.sampleId" />
      </div>
      <button type="button" class="ae-mini ae-outline" @click="tinyOpen = true"><Eye :size="15" />查看手机缩略图</button>
    </div>
    <div class="ae-cover-form">
      <h2>调整封面</h2>
      <label>第一行<input :value="candidate.line1.text" @input="patchCandidate((item) => { item.line1.text = ($event.target as HTMLInputElement).value })"></label>
      <label>第二行<input :value="candidate.line2.text" @input="patchCandidate((item) => { item.line2.text = ($event.target as HTMLInputElement).value })"></label>
      <label>重点色</label>
      <div class="ae-inline">
        <button
          v-for="(color, index) in colors"
          :key="color"
          type="button"
          class="ae-swatch"
          :class="{ chosen: candidate.line2.color === color }"
          :title="['暖黄', '浅蓝', '白色'][index]"
          :style="{ background: color }"
          @click="setColor(color)"
        />
      </div>
      <label>字的大小<input type="range" min="65" max="120" :value="task.cover.scale" @input="setScale(Number(($event.target as HTMLInputElement).value))"></label>
      <label>上下位置 · 分比例调整<input type="range" min="13" max="81" :value="coverY" @input="setY(Number(($event.target as HTMLInputElement).value))"></label>
      <hr>
      <div class="ae-inline">
        <label class="ae-btn-ghost ae-mini-btn"><ImagePlus :size="15" />换照片<input type="file" accept="image/*" hidden @change="onPhoto"></label>
        <button v-if="task.cover.photoId" type="button" class="ae-mini" @click="updateCover(task, cover => { delete cover.photoId }, true)">恢复底图</button>
      </div>
      <hr>
      <p class="ae-muted">照片仅保存在当前浏览器。{{ task.sampleId ? '' : '教学样例使用示意底图。' }}</p>
      <h3>导出当前比例</h3>
      <div class="ae-inline">
        <button type="button" class="ae-btn-ghost" @click="exportPic('full')"><Download :size="14" />封面图</button>
        <button type="button" class="ae-btn-ghost" @click="exportPic('plain')"><Download :size="14" />无字底图</button>
        <button type="button" class="ae-btn-ghost" @click="exportPic('title')"><Download :size="14" />透明标题</button>
      </div>
    </div>
    <el-dialog v-model="tinyOpen" title="手机列表 · 160 像素" width="280px">
      <div style="width: 160px; margin: 0 auto">
        <CoverCanvas :candidate="candidate" :ratio="task.cover.ratio" :scale="task.cover.scale" :y="coverY" :photo-id="task.cover.photoId" :placeholder="!task.sampleId" />
      </div>
    </el-dialog>
  </div>
</template>
