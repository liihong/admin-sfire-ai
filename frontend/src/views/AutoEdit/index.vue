<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { usePageHudHold } from '@/composables/usePageHud'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import CreateDialog from './components/CreateDialog.vue'
import CoverCanvas from './components/CoverCanvas.vue'
import { Film } from 'lucide-vue-next'
import { chapterByIndex } from './model/samplePack'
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
usePageHudHold(true)

const PAGE_SIZE = 12

const projectFilter = ref('')
const statusFilter = ref('')
const pageNum = ref(1)
const jumpInput = ref('1')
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
    return true
  })
})

const total = computed(() => tasks.value.length)
const totalPages = computed(() => Math.max(1, Math.ceil(total.value / PAGE_SIZE)))
const pageTasks = computed(() => {
  const start = (pageNum.value - 1) * PAGE_SIZE
  return tasks.value.slice(start, start + PAGE_SIZE)
})
const pageNumbers = computed(() => {
  const pages = totalPages.value
  const current = pageNum.value
  if (pages <= 7) return Array.from({ length: pages }, (_, index) => index + 1)
  if (current <= 4) return [1, 2, 3, 4, 5, -1, pages]
  if (current >= pages - 3) return [1, -1, pages - 4, pages - 3, pages - 2, pages - 1, pages]
  return [1, -1, current - 1, current, current + 1, -1, pages]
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
  if (!['awaiting_review', 'completed'].includes(task.status) || task.editOrder.length === 0) return '待定'
  return formatClock(timelineDuration(buildTimeline(task)))
}

function ratioText(task: Task): string {
  return task.draft.ratio && task.draft.ratio !== '自动判断' ? task.draft.ratio : '9:16'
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
}

function goPage(page: number) {
  const next = Math.min(totalPages.value, Math.max(1, Math.trunc(page)))
  pageNum.value = next
  jumpInput.value = String(next)
}

function onJump() {
  const raw = Number(jumpInput.value)
  if (!Number.isFinite(raw)) {
    jumpInput.value = String(pageNum.value)
    return
  }
  goPage(raw)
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
    ElMessage.success('已复制为独立草稿')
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

watch([projectFilter, statusFilter], () => {
  pageNum.value = 1
  jumpInput.value = '1'
})

watch(totalPages, (pages) => {
  if (pageNum.value > pages) goPage(pages)
})

watch(() => route.query.draft, (draft) => {
  if (typeof draft !== 'string' || !draft) return
  const target = listTasks().find(item => item.id === draft)
  if (target?.status === 'draft') openCreate(draft)
}, { immediate: true })

const missingId = computed(() => (typeof route.query.missing === 'string' ? route.query.missing : ''))
</script>

<template>
  <div class="ae-app ae-list-page">
    <header class="ae-page-head">
      <div class="ae-page-head-row">
        <div class="ae-title-block">
          <h1 class="ae-page-title">自动剪辑</h1>
          <span class="ae-title-pill">Auto Edit</span>
        </div>
        <div class="ae-page-divider" role="presentation" />
        <div class="ae-page-desc">
          <span>先选定项目和素材，再确认方案、审片和封面。</span>
          <span>{{ DEMO_BADGE }}</span>
        </div>
      </div>
      <p v-if="memoryWarning()" class="ae-muted">{{ memoryWarning() }}</p>
      <p v-if="missingId" class="ae-error">找不到这个演示任务</p>
    </header>

    <div class="ae-toolbar">
      <h2 class="ae-section-title">任务列表</h2>
      <div class="ae-toolbar-actions">
        <label class="ae-inline-field">
          <span>项目</span>
          <select v-model="projectFilter" class="ae-input">
            <option value="">全部项目</option>
            <option v-for="item in PROJECTS" :key="item.id" :value="item.id">{{ item.name }}</option>
          </select>
        </label>
        <label class="ae-inline-field">
          <span>状态</span>
          <select v-model="statusFilter" class="ae-input">
            <option v-for="item in statusOptions" :key="item.label" :value="item.id">{{ item.label }}</option>
          </select>
        </label>
        <button type="button" class="ae-btn" @click="openCreate()">新建剪辑</button>
      </div>
    </div>

    <div class="ae-list-scroll">
      <div v-if="pageTasks.length" class="ae-list ae-table">
        <div class="ae-table-head">
          <span>序号</span>
          <span>画面</span>
          <span>任务</span>
          <span>项目</span>
          <span>目标比例</span>
          <span>成片时长</span>
          <span>更新</span>
          <span>状态</span>
          <span>操作</span>
        </div>
        <article v-for="(task, index) in pageTasks" :key="task.id" class="ae-row" @click="drawerId = task.id">
          <span class="ae-index">{{ String((pageNum - 1) * PAGE_SIZE + index + 1).padStart(2, '0') }}</span>
          <div class="ae-thumb">
            <CoverCanvas
              v-if="task.cover.selected"
              :candidate="task.cover.candidates.find((item) => item.id === task.cover.selected) || task.cover.candidates[0]!"
              :scale="task.cover.scale"
              :y="task.cover.ratio === '9:16' ? task.cover.y916 : task.cover.y34"
              :photo-id="task.cover.photoId"
              :placeholder="!task.sampleId"
              :ratio="task.cover.ratio"
            />
            <img v-else-if="task.sampleId && task.status !== 'draft'" :src="chapterByIndex(task.openingChapter, task.openingChapter).thumb" alt="">
            <Film v-else :size="18" />
          </div>
          <p class="ae-row-title" :title="task.name">{{ task.name }}</p>
          <p class="ae-cell">{{ projectById(task.projectId)?.name }}</p>
          <p class="ae-cell">{{ ratioText(task) }}</p>
          <p class="ae-cell">{{ durationText(task) }}</p>
          <p class="ae-cell">{{ whenText(task.updatedAt) }}</p>
          <span class="ae-pill" :data-status="task.status">{{ STATUS_LABEL[task.status] }}</span>
          <div class="ae-row-actions" @click.stop>
            <button type="button" class="ae-btn-ghost" @click="goPrimary(task)">{{ primaryAction(task).label }}</button>
            <el-dropdown class="ae-more" trigger="click" @command="(command: string) => onMenu(task, command)">
              <button type="button" class="ae-icon-btn" aria-label="更多">…</button>
              <template #dropdown>
                <el-dropdown-menu>
                  <el-dropdown-item command="rename">重命名</el-dropdown-item>
                  <el-dropdown-item command="copy">复制为草稿</el-dropdown-item>
                  <el-dropdown-item command="delete">删除演示任务</el-dropdown-item>
                </el-dropdown-menu>
              </template>
            </el-dropdown>
          </div>
        </article>
      </div>
      <div v-else class="ae-list ae-empty">
        <p class="ae-section-title">{{ listTasks().length ? '没有符合筛选的任务' : '还没有演示任务' }}</p>
        <button v-if="listTasks().length" type="button" class="ae-btn-ghost" @click="clearFilters">清空筛选</button>
        <template v-else>
          <button type="button" class="ae-btn-ghost" @click="restoreSeeds()">恢复示例</button>
        </template>
      </div>
    </div>

    <footer class="ae-pager">
      <div class="ae-pager-side">
        <p>共记 {{ total }} 记录</p>
        <button type="button" class="ae-btn-text" @click="clearAll">清除本模块演示数据</button>
      </div>
      <div class="ae-pager-pages">
        <button type="button" class="ae-page-btn" :disabled="pageNum <= 1" @click="goPage(pageNum - 1)">‹</button>
        <template v-for="page in pageNumbers" :key="`${page}-${pageNum}`">
          <span v-if="page === -1" class="ae-page-dots">...</span>
          <button v-else type="button" class="ae-page-btn" :class="{ active: page === pageNum }" @click="goPage(page)">{{ page }}</button>
        </template>
        <button type="button" class="ae-page-btn" :disabled="pageNum >= totalPages" @click="goPage(pageNum + 1)">›</button>
      </div>
      <div class="ae-pager-jump">
        跳至
        <input v-model="jumpInput" type="text" inputmode="numeric" aria-label="跳转页码" @keyup.enter="onJump" @blur="onJump">
        页
      </div>
    </footer>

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
