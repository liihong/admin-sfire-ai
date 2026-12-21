<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessageBox } from 'element-plus'
import { CheckCircle2, CircleDashed, AlertCircle } from 'lucide-vue-next'
import { phaseProgress } from './model/flow'
import { backToFix, cancelPhase, getTask, retryFailed } from './model/store'

const route = useRoute()
const router = useRouter()
const now = ref(Date.now())
let timer = 0
let armed = false

const task = computed(() => getTask(String(route.params.taskId ?? '')))
const progress = computed(() => (task.value ? phaseProgress(task.value, now.value) : null))

onMounted(() => {
  armed = true
  timer = window.setInterval(() => {
    now.value = Date.now()
  }, 120)
})

onBeforeUnmount(() => {
  armed = false
  window.clearInterval(timer)
})

watch(() => task.value?.status, (status, previous) => {
  const current = task.value
  if (!armed || !current || !previous) return
  if (previous === 'analyzing' && status === 'awaiting_plan') {
    void router.replace(`/auto-edit/${current.id}/plan`)
  }
  if ((previous === 'analyzing' || previous === 'editing') && status === 'awaiting_review') {
    void router.replace(`/auto-edit/${current.id}/review`)
  }
  if (status === 'draft') {
    void router.replace({ path: '/auto-edit', query: { draft: current.id } })
  }
  if (previous === 'editing' && status === 'awaiting_plan') {
    void router.replace(`/auto-edit/${current.id}/plan`)
  }
})

async function cancel() {
  const current = task.value
  if (!current) return
  const phase = current.status
  try {
    await ElMessageBox.confirm(
      current.status === 'analyzing' ? '取消后回到草稿，已填内容保留。' : '取消后回到待确认，已选内容保留。',
      '取消这次模拟',
      { confirmButtonText: '取消处理', cancelButtonText: '继续等待' },
    )
    if (current.status === phase) cancelPhase(current)
  } catch {
    return
  }
}

function fix() {
  const current = task.value
  if (!current) return
  const next = backToFix(current)
  if (next === 'draft') void router.push({ path: '/auto-edit', query: { draft: current.id } })
  else void router.push(`/auto-edit/${current.id}/plan`)
}
</script>

<template>
  <div v-if="task && progress" class="ae-process">
    <div class="ae-between">
      <span class="ae-tag warm">{{ task.mode === 'director' ? '导演模式' : '一键剪辑' }} · 本地模拟</span>
      <span class="ae-muted">{{ task.draft.mains.length }} 条主视频</span>
    </div>
    <div class="ae-between">
      <h2 aria-live="polite">{{ progress.phase }}</h2>
      <strong class="ae-progress-num">{{ progress.percent }}%</strong>
    </div>
    <div class="ae-bar" role="progressbar" aria-label="处理进度" :aria-valuenow="progress.percent" aria-valuemin="0" aria-valuemax="100">
      <span :style="{ width: progress.percent + '%' }" />
    </div>
    <div class="ae-stages">
      <p v-for="item in progress.done" :key="item"><CheckCircle2 :size="17" /> {{ item }}</p>
      <p v-if="task.status === 'failed'" class="ae-error"><AlertCircle :size="17" /> {{ task.failReason }}</p>
      <p v-else-if="task.status === 'analyzing' || task.status === 'editing'" class="ae-current">
        <CircleDashed :size="17" /> {{ task.status === 'analyzing' ? '整理口播与候选开头' : progress.percent < 80 ? '按方案排列片段、对齐字幕' : '核对花字、进出音效与补镜时间' }}
      </p>
    </div>
    <p class="ae-muted" v-if="task.status === 'analyzing' || task.status === 'editing'">
      {{ task.status === 'analyzing' && task.mode === 'director' ? '分析后进入导演方案。' : '完成后直接进入审片。' }}可以先回任务列表，模拟会继续。
    </p>
    <p class="ae-muted">仅使用测试数据，不上传素材、不调用模型、不扣费。</p>
    <template v-if="task.status === 'failed'">
      <div class="ae-inline">
        <button type="button" class="ae-btn" @click="retryFailed(task)">重试</button>
        <button type="button" class="ae-btn-ghost" @click="fix">返回修改</button>
      </div>
    </template>
    <div class="ae-inline">
      <button type="button" class="ae-btn-ghost" @click="router.push('/auto-edit')">回任务列表</button>
      <button v-if="task.status === 'analyzing' || task.status === 'editing'" type="button" class="ae-btn-danger" @click="cancel">取消</button>
      <button v-if="task.status === 'awaiting_plan'" type="button" class="ae-btn" @click="router.push(`/auto-edit/${task.id}/plan`)">去确认方案</button>
      <button v-if="task.status === 'awaiting_review' || task.status === 'completed'" type="button" class="ae-btn" @click="router.push(`/auto-edit/${task.id}/review`)">进入审片</button>
    </div>
  </div>
</template>
