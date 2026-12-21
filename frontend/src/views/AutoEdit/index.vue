<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import CreateDialog from './components/CreateDialog.vue'
import CoverCanvas from './components/CoverCanvas.vue'
import StoryFrame from './components/StoryFrame.vue'
import { DEMO_BADGE, PROJECTS, projectById } from './model/library'
import { STATUS_LABEL, primaryAction } from './model/flow'
import { buildTimeline, formatClock, timelineDuration } from './model/timeline'
import {
  autoEditState,
  cancelPhase,
  clearDemoData,
  duplicateTask,
  listTasks,
  memoryWarning,
  removeTask,
  renameTask,
  restoreSeeds,
} from './model/store'
import type { Task, TaskStatus } from './model/types'
import './style.css'

const route = useRoute()
const router = useRouter()

const projectFilter = ref('')
const statusFilter = ref('')
const keyword = ref('')
const drawerId = ref<string | null>(null)
const dialogOpen = ref(false)
const dialogTaskId = ref<string | null>(null)
const dialogMode = ref<'create' | 'settings'>('create')

const tasks = computed(() => {
  void autoEditState.tasks.length
  void autoEditState.tasks.map((task) => task.updatedAt).join(',')
  return listTasks().filter((task) => {
    if (projectFilter.value && task.projectId !== projectFilter.value) return false
    if (statusFilter.value && task.status !== statusFilter.value) return false
    if (keyword.value.trim() && !task.name.includes(keyword.value.trim())) return false
    return true
  })
})

const drawerTask = computed(() => listTasks().find((task) => task.id === drawerId.value) ?? null)

const statusOptions: { id: '' | TaskStatus; label: string }[] = [
  { id: '', label: '全部状态' },
  { id: 'draft', label: '草稿' },
  { id: 'analyzing', label: '分析中' },
  { id: 'awaiting_plan', label: '待确认' },
  { id: 'editing', label: '剪辑中' },
  { id: 'awaiting_review', label: '待审片' },
  { id: 'completed', label: '已完成' },
  { id: 'failed', label: '失败' },
]

function durationText(task: Task): string {
  if (task.editOrder.length === 0) return '待定'
  return formatClock(timelineDuration(buildTimeline(task)))
}

function ratioText(task: Task): string {
  if (task.cover.selected) return `${task.cover.ratio} · 封面`
  if (!task.draft.ratio || task.draft.ratio === '自动判断') return '9:16 示例'
  return `${task.draft.ratio} · 示例仍为竖版`
}

function whenText(ts: number): string {
  const diff = Date.now() - ts
  if (diff < 60_000) return '刚刚'
  if (diff < 3_600_000) return `${Math.floor(diff / 60_000)} 分钟前`
  const date = new Date(ts)
  return `${date.getMonth() + 1}/${date.getDate()} ${String(date.getHours()).padStart(2, '0')}:${String(date.getMinutes()).padStart(2, '0')}`
}

function openCreate(taskId: string | null = null) {
  dialogTaskId.value = taskId
  dialogMode.value = 'create'
  dialogOpen.value = true
}

function goPrimary(task: Task) {
  const action = primaryAction(task)
  if (action.step === 'draft') {
    openCreate(task.id)
    return
  }
  void router.push(`/auto-edit/${task.id}/${action.step}`)
}

function clearFilters() {
  projectFilter.value = ''
  statusFilter.value = ''
  keyword.value = ''
}

async function onMenu(task: Task, command: string) {
  if (command === 'rename') {
    try {
      const result = await ElMessageBox.prompt('新的任务名', '重命名', {
        inputValue: task.name,
        confirmButtonText: '保存',
        cancelButtonText: '取消',
      })
      renameTask(task, result.value)
    } catch {
      return
    }
    return
  }
  if (command === 'copy') {
    duplicateTask(task)
    ElMessage.success('已复制一份，状态各自独立')
    return
  }
  if (command === 'delete') {
    const busy = task.status === 'analyzing' || task.status === 'editing'
    try {
      await ElMessageBox.confirm(
        busy ? '这个任务还在处理。需要先取消，再删除。' : '删除后不能从列表找回，除非它是示例并且你点恢复示例。',
        '删除演示任务',
        { confirmButtonText: busy ? '取消并删除' : '删除', cancelButtonText: '留下', type: 'warning' },
      )
      if (busy) cancelPhase(task)
      removeTask(task)
      if (drawerId.value === task.id) drawerId.value = null
    } catch {
      return
    }
  }
}

async function clearAll() {
  try {
    await ElMessageBox.confirm('只清除自动剪辑的演示数据，不影响登录和其他页面。', '清除本模块演示数据', {
      confirmButtonText: '清除',
      cancelButtonText: '取消',
      type: 'warning',
    })
    clearDemoData()
  } catch {
    return
  }
}

watch(() => route.query.draft, (draft) => {
  if (typeof draft === 'string' && draft) openCreate(draft)
}, { immediate: true })

const missingId = computed(() => (typeof route.query.missing === 'string' ? route.query.missing : ''))
</script>

<template>
  <div class="ae-app">
    <div class="ae-head">
      <div class="ae-head-titles">
        <p class="ae-title">自动剪辑</p>
        <span class="ae-demo">{{ DEMO_BADGE }}</span>
        <p v-if="memoryWarning()" class="ae-muted">{{ memoryWarning() }}</p>
        <p v-if="missingId" class="ae-error">找不到这个演示任务</p>
      </div>
      <button type="button" class="ae-btn" @click="openCreate()">＋ 新建剪辑</button>
    </div>

    <div class="ae-filters">
      <label class="ae-field">
        <span>项目</span>
        <select v-model="projectFilter" class="ae-input">
          <option value="">全部项目</option>
          <option v-for="item in PROJECTS" :key="item.id" :value="item.id">{{ item.name }}</option>
        </select>
      </label>
      <label class="ae-field">
        <span>状态</span>
        <select v-model="statusFilter" class="ae-input">
          <option v-for="item in statusOptions" :key="item.label" :value="item.id">{{ item.label }}</option>
        </select>
      </label>
      <label class="ae-field">
        <span>任务名称</span>
        <input v-model="keyword" class="ae-input ae-search" />
      </label>
    </div>

    <div v-if="tasks.length" class="ae-list">
      <article v-for="task in tasks" :key="task.id" class="ae-row" @click="drawerId = task.id">
        <div class="ae-thumb">
          <CoverCanvas
            v-if="task.cover.selected"
            :candidate="task.cover.candidates.find((item) => item.id === task.cover.selected) || task.cover.candidates[0]"
            :ratio="task.cover.ratio"
          />
          <StoryFrame v-else :segment="task.segments[0] ?? null" compact />
        </div>
        <div style="min-width: 0">
          <p class="ae-row-title" :title="task.name">{{ task.name }}</p>
          <p class="ae-row-meta">{{ projectById(task.projectId)?.name }} · {{ ratioText(task) }} · {{ durationText(task) }} · {{ whenText(task.updatedAt) }}</p>
        </div>
        <span class="ae-pill" :data-status="task.status">{{ STATUS_LABEL[task.status] }}</span>
        <button type="button" class="ae-btn" @click.stop="goPrimary(task)">{{ primaryAction(task).label }}</button>
        <el-dropdown class="ae-more" trigger="click" @command="(command: string) => onMenu(task, command)">
          <button type="button" class="ae-icon-btn" aria-label="更多" @click.stop>…</button>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="rename">重命名</el-dropdown-item>
              <el-dropdown-item command="copy">复制为草稿</el-dropdown-item>
              <el-dropdown-item command="delete">删除演示任务</el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </article>
    </div>

    <div v-else class="ae-list ae-empty">
      <p class="ae-section-title">{{ listTasks().length ? '没有符合筛选的任务' : '还没有演示任务' }}</p>
      <button v-if="listTasks().length" type="button" class="ae-btn-ghost" @click="clearFilters">清空筛选</button>
      <template v-else>
        <button type="button" class="ae-btn" @click="openCreate()">新建剪辑</button>
        <button type="button" class="ae-btn-ghost" @click="restoreSeeds()">恢复示例</button>
      </template>
    </div>

    <div class="ae-foot-actions">
      <button type="button" class="ae-btn-text" @click="clearAll">清除本模块演示数据</button>
    </div>

    <el-drawer :model-value="!!drawerTask" title="任务详情" size="min(420px, 100%)" @close="drawerId = null">
      <div v-if="drawerTask" class="ae-app ae-stack">
        <span class="ae-demo">{{ DEMO_BADGE }}</span>
        <p class="ae-section-title">{{ drawerTask.name }}</p>
        <p class="ae-muted">{{ projectById(drawerTask.projectId)?.name }} · {{ STATUS_LABEL[drawerTask.status] }}</p>
        <p class="ae-muted">{{ drawerTask.draft.audience }}</p>
        <p class="ae-muted">{{ drawerTask.understood.point }}</p>
        <button type="button" class="ae-btn" @click="goPrimary(drawerTask)">{{ primaryAction(drawerTask).label }}</button>
      </div>
    </el-drawer>

    <CreateDialog
      :visible="dialogOpen"
      :task-id="dialogTaskId"
      :mode="dialogMode"
      :preset-project-id="projectFilter"
      @close="dialogOpen = false"
      @submitted="(id) => { dialogOpen = false; router.push(`/auto-edit/${id}/processing`) }"
    />
  </div>
</template>
