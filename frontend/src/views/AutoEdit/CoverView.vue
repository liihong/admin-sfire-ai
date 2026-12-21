<script setup lang="ts">
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import CoverCanvas from './components/CoverCanvas.vue'
import { cloneCoverCandidate } from './model/library'
import { getTask, updateCover } from './model/store'
import type { CoverLine } from './model/types'

const route = useRoute()
const router = useRouter()
const preview = ref<'full' | 'plain' | 'title'>('full')
const task = computed(() => getTask(String(route.params.taskId ?? '')))
const candidate = computed(() => task.value?.cover.candidates.find((item) => item.id === task.value?.cover.active) ?? null)

function patchLine(which: 'line1' | 'line2', patch: Partial<CoverLine>, substantive = true) {
  const current = task.value
  if (!current) return
  updateCover(current, (cover) => {
    const item = cover.candidates.find((entry) => entry.id === cover.active)
    if (!item) return
    item[which] = { ...item[which], ...patch }
  }, substantive)
}

function move(which: 'line1' | 'line2', x: number, y: number) {
  patchLine(which, { x, y })
}

function nudge(which: 'line1' | 'line2', dx: number, dy: number) {
  const line = candidate.value?.[which]
  if (!line) return
  patchLine(which, { x: Math.min(92, Math.max(8, line.x + dx)), y: Math.min(92, Math.max(8, line.y + dy)) })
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

function setBlur(value: number) {
  const current = task.value
  if (!current || !candidate.value?.layered) return
  updateCover(current, (cover) => {
    const item = cover.candidates.find((entry) => entry.id === cover.active)
    if (item) item.blur = value
  }, true)
}

function restore() {
  const current = task.value
  if (!current || !candidate.value) return
  const fresh = cloneCoverCandidate(candidate.value.id)
  updateCover(current, (cover) => {
    const index = cover.candidates.findIndex((entry) => entry.id === fresh.id)
    if (index >= 0) cover.candidates[index] = fresh
  }, true)
}

function choose() {
  const current = task.value
  if (!current) return
  updateCover(current, (cover) => {
    cover.selected = cover.active
  }, true)
  ElMessage.success('已选为封面，列表和交接会用这一版')
}
</script>

<template>
  <div v-if="task && candidate" class="ae-cover-layout">
    <div class="ae-stack">
      <button
        v-for="item in task.cover.candidates"
        :key="item.id"
        type="button"
        class="ae-choice"
        :aria-pressed="task.cover.active === item.id"
        @click="setActive(item.id)"
      >
        <span class="ae-card-title">{{ item.id }} {{ item.name }}</span>
        <span class="ae-muted">{{ item.line1.text }} / {{ item.line2.text }}</span>
      </button>
      <button type="button" class="ae-btn-ghost" @click="router.push({ path: `/auto-edit/${task.id}/review`, query: { t: (task.playheadMs / 1000).toFixed(2) } })">返回同一时间点</button>
    </div>
    <div class="ae-stage-wrap">
      <CoverCanvas :candidate="candidate" :ratio="task.cover.ratio" :preview="preview" interactive @move="move" />
      <div class="ae-inline">
        <button type="button" class="ae-btn-ghost" :aria-pressed="preview === 'full'" @click="preview = 'full'">完整封面</button>
        <button type="button" class="ae-btn-ghost" :aria-pressed="preview === 'plain'" @click="preview = 'plain'">无字底图</button>
        <button type="button" class="ae-btn-ghost" :aria-pressed="preview === 'title'" @click="preview = 'title'">透明标题</button>
      </div>
    </div>
    <div class="ae-stack">
      <div class="ae-inline">
        <button type="button" class="ae-btn-ghost" :aria-pressed="task.cover.ratio === '3:4'" @click="setRatio('3:4')">3∶4</button>
        <button type="button" class="ae-btn-ghost" :aria-pressed="task.cover.ratio === '9:16'" @click="setRatio('9:16')">9∶16</button>
      </div>
      <label class="ae-field">第一行
        <input class="ae-input" :value="candidate.line1.text" @input="patchLine('line1', { text: ($event.target as HTMLInputElement).value })" />
      </label>
      <label class="ae-field">第二行
        <input class="ae-input" :value="candidate.line2.text" @input="patchLine('line2', { text: ($event.target as HTMLInputElement).value })" />
      </label>
      <div class="ae-inline">
        <button type="button" class="ae-btn-ghost" @click="patchLine('line1', { color: '#ffffff' })">第一行白色</button>
        <button type="button" class="ae-btn-ghost" @click="patchLine('line1', { color: '#f6c453' })">第一行暖黄</button>
        <button type="button" class="ae-btn-ghost" @click="patchLine('line2', { color: '#b9d4ff' })">第二行浅蓝</button>
      </div>
      <label class="ae-field">第一行字号
        <input class="ae-input" type="number" min="16" max="48" :value="candidate.line1.size" @change="patchLine('line1', { size: Number(($event.target as HTMLInputElement).value) })" />
      </label>
      <label class="ae-field">第二行字号
        <input class="ae-input" type="number" min="16" max="48" :value="candidate.line2.size" @change="patchLine('line2', { size: Number(($event.target as HTMLInputElement).value) })" />
      </label>
      <div class="ae-inline">
        <button type="button" class="ae-icon-btn" aria-label="第一行上移" @click="nudge('line1', 0, -2)">↑</button>
        <button type="button" class="ae-icon-btn" aria-label="第一行下移" @click="nudge('line1', 0, 2)">↓</button>
        <button type="button" class="ae-icon-btn" aria-label="第一行左移" @click="nudge('line1', -2, 0)">←</button>
        <button type="button" class="ae-icon-btn" aria-label="第一行右移" @click="nudge('line1', 2, 0)">→</button>
      </div>
      <label class="ae-field">第一行位置 {{ candidate.line1.x }} , {{ candidate.line1.y }}
        <input class="ae-input" type="number" :value="candidate.line1.x" @change="patchLine('line1', { x: Number(($event.target as HTMLInputElement).value) })" />
      </label>
      <label class="ae-field">背景虚化
        <input class="ae-input" type="range" min="0" max="12" :disabled="!candidate.layered" :value="candidate.blur" @input="setBlur(Number(($event.target as HTMLInputElement).value))" />
      </label>
      <p class="ae-muted">{{ candidate.layered ? '只虚化背景层，人物和文字不描边。' : '这一版是整张人物图，背景分层不可用，所以不能全图模糊。' }}</p>
      <div style="width: 120px">
        <CoverCanvas :candidate="candidate" :ratio="task.cover.ratio" preview="full" />
      </div>
      <button type="button" class="ae-btn-ghost" @click="restore">还原本版</button>
      <button type="button" class="ae-btn" @click="choose">选为封面</button>
      <p class="ae-muted">本轮不写文件。</p>
    </div>
  </div>
</template>
