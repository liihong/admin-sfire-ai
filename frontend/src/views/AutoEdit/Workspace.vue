<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { usePageHudHold } from '@/composables/usePageHud'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { DEMO_BADGE, projectById } from './model/library'
import { STEP_LABEL, hasPreview, preferredStep, stepAllowed } from './model/flow'
import { formatClock } from './model/timeline'
import {
  getTask,
  memoryWarning,
  rememberReviewStep,
  restoreVersion,
  saveNamedVersion,
} from './model/store'
import type { StepId } from './model/types'
import './style.css'

const route = useRoute()
const router = useRouter()
usePageHudHold(true)
const notice = ref('')
const historyOpen = ref(false)

const taskId = computed(() => String(route.params.taskId ?? ''))
const task = computed(() => getTask(taskId.value))
const step = computed(() => {
  const last = route.path.split('/').filter(Boolean).pop()
  return (last ?? '') as StepId
})

const navSteps: StepId[] = ['plan', 'review', 'cover', 'handoff']

function goStep(next: StepId) {
  const current = task.value
  if (!current) return
  const access = stepAllowed(current, next)
  if (!access.ok) {
    notice.value = access.reason
    return
  }
  void router.push({ path: `/auto-edit/${current.id}/${next}`, query: current.playheadMs ? { t: (current.playheadMs / 1000).toFixed(2) } : {} })
}

watch([task, step, taskId], () => {
  const current = task.value
  if (!current) return
  if (current.status === 'draft') {
    void router.replace({ path: '/auto-edit', query: { draft: current.id } })
    return
  }
  const known: StepId[] = ['plan', 'processing', 'review', 'cover', 'handoff']
  if (!known.includes(step.value)) {
    void router.replace(`/auto-edit/${current.id}/${preferredStep(current)}`)
    return
  }
  const access = stepAllowed(current, step.value)
  if (!access.ok) {
    const fallback = preferredStep(current)
    if (fallback !== step.value) {
      void router.replace({ path: `/auto-edit/${current.id}/${fallback}`, query: { reason: access.reason } })
    }
    return
  }
  if (step.value === 'review' || step.value === 'cover' || step.value === 'handoff') {
    rememberReviewStep(current, step.value)
  }
}, { immediate: true })

watch(() => route.query.reason, (reason) => {
  if (typeof reason !== 'string' || !reason) return
  notice.value = reason
  const query = { ...route.query }
  delete query.reason
  void router.replace({ path: route.path, query })
}, { immediate: true })

async function saveVersion() {
  const current = task.value
  if (!current) return
  try {
    const result = await ElMessageBox.prompt('给这一版起个名字', '保存版本', {
      confirmButtonText: '保存',
      cancelButtonText: '取消',
      inputValue: `版本 ${current.versions.length + 1}`,
    })
    saveNamedVersion(current, result.value)
    ElMessage.success('已保存版本，仍是演示数据')
  } catch {
    return
  }
}

async function restore(versionId: string) {
  const current = task.value
  if (!current) return
  try {
    await ElMessageBox.confirm('恢复前会先留下当前内容的快照。', '恢复历史版本', {
      confirmButtonText: '恢复',
      cancelButtonText: '取消',
    })
    restoreVersion(current, versionId)
    historyOpen.value = false
    ElMessage.success('已恢复，恢复前的内容留在历史版本里')
  } catch {
    return
  }
}

const saveText = computed(() => {
  if (!task.value) return ''
  if (memoryWarning()) return memoryWarning()
  return task.value.saveState === 'local-only' ? '本次仅在当前页面保留' : '已保存'
})
</script>

<template>
  <div class="ae-app ae-workspace">
    <div v-if="!task" class="ae-shell ae-missing">
      <p class="ae-title">找不到这个演示任务</p>
      <span class="ae-demo">{{ DEMO_BADGE }}</span>
      <button type="button" class="ae-btn" @click="router.push('/auto-edit')">回任务列表</button>
    </div>
    <div v-else class="ae-shell">
      <header class="ae-top">
        <button type="button" class="ae-btn-ghost" @click="router.push('/auto-edit')">← 任务列表</button>
        <div class="ae-top-name">
          <strong>{{ projectById(task.projectId)?.name }} / {{ task.name }}</strong>
          <span class="ae-muted">{{ saveText }} · {{ task.versions.length }} 个版本 · {{ formatClock(task.playheadMs) }}</span>
        </div>
        <span class="ae-demo">{{ DEMO_BADGE }}</span>
        <nav class="ae-nav" aria-label="剪辑步骤">
          <button
            v-for="item in navSteps"
            :key="item"
            type="button"
            :aria-current="step === item ? 'page' : undefined"
            :disabled="!stepAllowed(task, item).ok"
            :title="stepAllowed(task, item).ok ? STEP_LABEL[item] : stepAllowed(task, item).reason"
            @click="goStep(item)"
          >{{ STEP_LABEL[item] }}</button>
        </nav>
        <button v-if="hasPreview(task) || task.status === 'awaiting_plan'" type="button" class="ae-btn-ghost" @click="saveVersion">保存版本</button>
        <button v-if="task.versions.length" type="button" class="ae-btn-text" @click="historyOpen = true">历史版本</button>
      </header>
      <p v-if="notice" class="ae-notice">{{ notice }}</p>
      <div class="ae-body">
        <router-view />
      </div>
    </div>

    <el-drawer v-model="historyOpen" title="历史版本" size="min(420px, 100%)">
      <div class="ae-app ae-stack">
        <p class="ae-muted">草稿自动保存和命名版本分开。恢复前会留下当前快照。</p>
        <div v-for="item in task?.versions ?? []" :key="item.id" class="ae-media-row">
          <div style="flex: 1; min-width: 0">
            <p class="ae-card-title">{{ item.name }}</p>
            <p class="ae-muted">{{ new Date(item.createdAt).toLocaleString() }}</p>
          </div>
          <button type="button" class="ae-btn-ghost" @click="restore(item.id)">恢复</button>
        </div>
      </div>
    </el-drawer>
  </div>
</template>
