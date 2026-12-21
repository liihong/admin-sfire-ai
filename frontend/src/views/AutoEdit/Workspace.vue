<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { usePageHudHold } from '@/composables/usePageHud'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { ArrowLeft, ArrowRight, Download } from 'lucide-vue-next'
import { DEMO_BADGE, projectById } from './model/library'
import { STEP_LABEL, hasPreview, preferredStep, stepAllowed } from './model/flow'
import { cutDuration, formatSampleClock } from './model/samplePack'
import {
  commitPlan,
  getTask,
  keptCount,
  memoryWarning,
  rememberReviewStep,
  restoreVersion,
  saveNamedVersion,
} from './model/store'
import type { StepId } from './model/types'
import CreateDialog from './components/CreateDialog.vue'
import './style.css'

const route = useRoute()
const router = useRouter()
usePageHudHold(true)
const notice = ref('')
const historyOpen = ref(false)
const moreOpen = ref(false)
const settings = ref(false)
const revision = ref(0)
const page = ref<{ chooseAndGo?: () => Promise<boolean>; exportNotes?: () => void } | null>(null)

const taskId = computed(() => String(route.params.taskId ?? ''))
const task = computed(() => getTask(taskId.value))
const step = computed(() => {
  const last = route.path.split('/').filter(Boolean).pop()
  return (last ?? '') as StepId
})

const navSteps: StepId[] = ['plan', 'review', 'cover', 'handoff']

const primaryLabel = computed(() => {
  if (step.value === 'plan') return task.value && hasPreview(task.value) ? '返回审片' : '确认方案，开始初剪'
  if (step.value === 'review') return '设计封面'
  if (step.value === 'cover') return '选用并交接'
  if (step.value === 'handoff') return '下载交接清单'
  return ''
})

function goStep(next: StepId) {
  const current = task.value
  if (!current) return
  moreOpen.value = false
  notice.value = ''
  const access = stepAllowed(current, next)
  if (!access.ok) {
    notice.value = access.reason
    return
  }
  void router.push(`/auto-edit/${current.id}/${next}`)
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
  if (current.status !== 'completed' && (step.value === 'review' || step.value === 'cover' || step.value === 'handoff')) {
    rememberReviewStep(current, step.value)
  }
}, { immediate: true })

watch(() => route.query.reason, (reason) => {
  if (typeof reason !== 'string' || !reason) return
  notice.value = reason
}, { immediate: true })

async function saveVersion() {
  const current = task.value
  if (!current) return
  moreOpen.value = false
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
    revision.value++
    void router.replace(`/auto-edit/${current.id}/${preferredStep(current)}`)
    ElMessage.success('已恢复，恢复前的内容留在历史版本里')
  } catch {
    return
  }
}

async function runPrimary() {
  const current = task.value
  if (!current) return
  if (step.value === 'plan') {
    if (hasPreview(current)) return goStep('review')
    if (current.status !== 'awaiting_plan') return
    if (keptCount(current) < 1) return ElMessage.warning('至少保留一个片段')
    commitPlan(current)
    void router.push(`/auto-edit/${current.id}/processing`)
    return
  }
  if (step.value === 'review') {
    goStep('cover')
    return
  }
  if (step.value === 'cover') {
    if (!await page.value?.chooseAndGo?.()) return
    goStep('handoff')
    return
  }
  if (step.value === 'handoff') {
    page.value?.exportNotes?.()
  }
}

const saveText = computed(() => {
  if (!task.value) return ''
  if (memoryWarning()) return memoryWarning()
  return task.value.saveState === 'local-only' ? '本次仅在当前页面保留' : '已保存'
})

const metaLine = computed(() => {
  const current = task.value
  if (!current) return ''
  const project = projectById(current.projectId)?.name ?? ''
  const duration = current.status !== 'analyzing' && current.sampleId === 'dingma-cut'
    ? formatSampleClock(cutDuration(current.chapterOrder, current.chapterExcluded, current.openingChapter))
    : ''
  const kind = current.sampleId ? '9:16 测试样片' : '图文演示'
  return [project, kind, duration, saveText.value].filter(Boolean).join(' · ')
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
        <div class="ae-top-left">
          <button type="button" class="ae-back" aria-label="任务列表" @click="router.push('/auto-edit')">
            <ArrowLeft :size="19" />
          </button>
          <div class="ae-top-name">
            <strong>{{ task.name }}</strong>
            <small>{{ metaLine }}</small>
          </div>
        </div>
        <nav class="ae-nav" aria-label="剪辑步骤">
          <button
            v-for="(item, index) in navSteps"
            :key="item"
            type="button"
            :aria-current="step === item ? 'page' : undefined"
            :disabled="!stepAllowed(task, item).ok"
            :title="stepAllowed(task, item).ok ? STEP_LABEL[item] : stepAllowed(task, item).reason"
            @click="goStep(item)"
          >
            <i>{{ index + 1 }}</i>{{ STEP_LABEL[item] }}
          </button>
        </nav>
        <div class="ae-top-end">
          <button v-if="step !== 'processing'" type="button" class="ae-more" @click="moreOpen = !moreOpen">更多</button>
          <div v-if="moreOpen" class="ae-more-menu">
            <p class="ae-muted">{{ saveText }} · {{ task.versions.length }} 个版本</p>
            <button v-if="hasPreview(task) || task.status === 'awaiting_plan'" type="button" @click="saveVersion">保存版本</button>
            <button v-if="task.versions.length" type="button" @click="historyOpen = true; moreOpen = false">历史版本</button>
            <button type="button" @click="settings = true; moreOpen = false">修改任务设置</button>
          </div>
          <button v-if="primaryLabel" type="button" class="ae-btn ae-primary-end" @click="runPrimary">
            {{ primaryLabel }}
            <Download v-if="step === 'handoff'" :size="16" />
            <ArrowRight v-else :size="16" />
          </button>
        </div>
      </header>
      <p v-if="notice" class="ae-notice">{{ notice }}</p>
      <div class="ae-body">
        <router-view v-slot="{ Component }">
          <component :is="Component" :key="task.id + revision" ref="page" />
        </router-view>
      </div>
    </div>

    <CreateDialog v-if="task" :visible="settings" :task-id="task.id" mode="settings" @close="settings = false; if (task.status === 'awaiting_plan') goStep('plan')" />
    <el-drawer v-model="historyOpen" title="历史版本" size="min(420px, 100%)">
      <div class="ae-app ae-stack">
        <p class="ae-muted">草稿自动保存和命名版本分开。恢复前会留下当前快照。</p>
        <div v-for="item in task?.versions ?? []" :key="item.id" class="ae-media-row">
          <div style="flex: 1; min-width: 0">
            <p class="ae-card-title">{{ item.name }}</p>
            <p class="ae-muted">{{ new Date(item.createdAt).toLocaleString() }}</p>
          </div>
          <details v-if="task?.sampleId && !item.segments.some(seg => seg.id === 'line-0')">
            <summary>查看旧版文稿</summary>
            <p class="ae-muted">旧稿没有逐句时间码，可复制文字到新版。</p>
            <p v-for="line in item.segments" :key="line.id">{{ line.text }}</p>
          </details>
          <button v-else type="button" class="ae-btn-ghost" @click="restore(item.id)">恢复</button>
        </div>
      </div>
    </el-drawer>
  </div>
</template>
