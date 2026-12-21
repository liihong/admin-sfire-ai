<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessageBox } from 'element-plus'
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
  try {
    await ElMessageBox.confirm(
      current.status === 'analyzing' ? '取消后回到草稿，已填内容保留。' : '取消后回到待确认，已选内容保留。',
      '取消这次模拟',
      { confirmButtonText: '取消处理', cancelButtonText: '继续等待' },
    )
    cancelPhase(current)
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
    <p class="ae-section-title">{{ progress.phase }}</p>
    <p class="ae-muted">这是本地模拟，没有上传，也没有调用模型。</p>
    <div class="ae-bar" role="progressbar" :aria-valuenow="progress.percent" aria-valuemin="0" aria-valuemax="100">
      <span :style="{ width: progress.percent + '%' }" />
    </div>
    <p class="ae-muted">总进度 {{ progress.percent }}%</p>
    <ul>
      <li v-for="item in progress.done" :key="item">{{ item }}</li>
    </ul>
    <template v-if="task.status === 'failed'">
      <p class="ae-error">失败阶段：{{ task.failStage === 'analyzing' ? '分析' : '模拟初剪' }}</p>
      <p>{{ task.failReason }}</p>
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
