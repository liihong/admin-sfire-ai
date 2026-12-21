<script setup lang="ts">
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import CreateDialog from './components/CreateDialog.vue'
import StoryFrame from './components/StoryFrame.vue'
import { formatClock } from './model/timeline'
import {
  commitPlan,
  getTask,
  keptCount,
  movePlan,
  setOpening,
  toggleKeep,
} from './model/store'
import type { Segment } from './model/types'

const route = useRoute()
const router = useRouter()
const selectedId = ref('seg-open-a')
const settingsOpen = ref(false)

const task = computed(() => getTask(String(route.params.taskId ?? '')))

const selected = computed(() => task.value?.segments.find((segment) => segment.id === selectedId.value) ?? task.value?.segments[0] ?? null)

const opening = computed(() => task.value?.openings.find((item) => item.segmentId === task.value?.openingId) ?? null)

const ordered = computed(() => {
  const current = task.value
  if (!current) return []
  const openingSegment = current.segments.find((segment) => segment.id === current.openingId)
  const body = current.plan
    .map((item) => ({ item, segment: current.segments.find((segment) => segment.id === item.segmentId) }))
    .filter((entry): entry is { item: { segmentId: string; keep: boolean }; segment: Segment } => !!entry.segment)
  return { openingSegment, body }
})

function select(segment: Segment) {
  selectedId.value = segment.id
}

async function confirm() {
  const current = task.value
  if (!current) return
  if (keptCount(current) < 1) {
    ElMessage.warning('至少保留一个片段')
    return
  }
  if (current.lockedCut) {
    try {
      await ElMessageBox.confirm('再改方案会生成一个新版本，刚才的审片修改会留在历史版本里。', '确认方案', {
        confirmButtonText: '生成新版本并模拟初剪',
        cancelButtonText: '先不改',
      })
    } catch {
      return
    }
  }
  commitPlan(current)
  void router.push(`/auto-edit/${current.id}/processing`)
}

function saveDraft() {
  ElMessage.success('方案已留在待确认，没有退回新建')
}
</script>

<template>
  <div v-if="task" class="ae-body">
    <div class="ae-plan">
      <div class="ae-panel">
        <p class="ae-section-title">原话</p>
        <button
          v-for="segment in [...task.segments].sort((a, b) => a.sourceOrder - b.sourceOrder)"
          :key="segment.id"
          type="button"
          class="ae-line"
          :aria-current="selectedId === segment.id ? 'true' : undefined"
          @click="select(segment)"
        >
          <span class="ae-muted">{{ formatClock(segment.sourceStartMs) }}</span>
          <span>{{ segment.text }}</span>
        </button>
      </div>
      <div class="ae-panel">
        <div style="height: 280px">
          <StoryFrame :segment="selected" :playhead-ms="0" />
        </div>
        <p class="ae-muted">原片 {{ selected ? formatClock(selected.sourceStartMs) : '' }} · 示例画面</p>

        <section class="ae-stack">
          <p class="ae-section-title">我看懂了什么</p>
          <p>核心观点：{{ task.understood.point }}</p>
          <p>观众疑问：{{ task.understood.question }}</p>
          <p>能支撑的原话：{{ task.understood.quote }}</p>
        </section>

        <section class="ae-stack">
          <p class="ae-section-title">开头二选一</p>
          <button
            v-for="item in task.openings"
            :key="item.id"
            type="button"
            class="ae-choice"
            :aria-pressed="task.openingId === item.segmentId"
            @click="setOpening(task, item.segmentId); selectedId = item.segmentId"
          >
            <span class="ae-card-title">{{ item.id === 'open-a' ? 'A' : 'B' }} {{ item.title }}</span>
            <span class="ae-muted">{{ item.reason }}</span>
            <span class="ae-muted">对应片段：{{ item.preview }}</span>
          </button>
          <p v-if="opening" class="ae-muted">当前开头：{{ opening.preview }}</p>
        </section>

        <section class="ae-stack">
          <p class="ae-section-title">段落与情绪</p>
          <div v-if="ordered.openingSegment" class="ae-media-row">
            <div style="flex: 1; min-width: 0">
              <p class="ae-card-title">1. {{ ordered.openingSegment.roleLabel }} · 已选开头，固定第一</p>
              <p class="ae-muted">{{ ordered.openingSegment.text }} · {{ ordered.openingSegment.emotion }} · {{ ordered.openingSegment.shot }} · {{ ordered.openingSegment.musicNote }}</p>
            </div>
          </div>
          <div v-for="(entry, index) in ordered.body" :key="entry.segment.id" class="ae-media-row">
            <div style="flex: 1; min-width: 0">
              <p class="ae-card-title">{{ index + 2 }}. {{ entry.segment.roleLabel }} · {{ entry.item.keep ? '保留' : '去掉' }}</p>
              <p class="ae-muted">{{ entry.segment.text }} · {{ entry.segment.emotion }} · {{ entry.segment.shot }} · {{ entry.segment.musicNote }}</p>
            </div>
            <button type="button" class="ae-btn-text" @click="movePlan(task, entry.segment.id, -1)">上移</button>
            <button type="button" class="ae-btn-text" @click="movePlan(task, entry.segment.id, 1)">下移</button>
            <button type="button" class="ae-btn-text" @click="toggleKeep(task, entry.segment.id)">{{ entry.item.keep ? '去掉' : '保留' }}</button>
          </div>
        </section>

        <section class="ae-stack">
          <p class="ae-section-title">补镜与重点</p>
          <button
            v-for="segment in task.segments"
            :key="segment.id"
            type="button"
            class="ae-line"
            @click="select(segment)"
          >
            <span class="ae-card-title">{{ segment.text }}</span>
            <span class="ae-muted">{{ segment.brollHint }}</span>
            <input
              class="ae-input"
              :value="segment.note"
              placeholder="备注"
              @click.stop
              @input="segment.note = ($event.target as HTMLInputElement).value"
            />
          </button>
        </section>
      </div>
    </div>
    <div class="ae-plan-foot">
      <button type="button" class="ae-btn-ghost" @click="settingsOpen = true">返回修改设置</button>
      <div class="ae-inline">
        <button type="button" class="ae-btn-ghost" @click="saveDraft">保存草稿</button>
        <button type="button" class="ae-btn" @click="confirm">确认方案，模拟初剪</button>
      </div>
    </div>
    <CreateDialog
      :visible="settingsOpen"
      :task-id="task.id"
      mode="settings"
      @close="settingsOpen = false"
    />
  </div>
</template>
