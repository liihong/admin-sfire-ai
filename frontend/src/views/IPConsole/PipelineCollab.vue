<script setup lang="ts">
/**
 * 协作者排产页：仅任务列表 + 状态/档期更新（不进完整 Workspace）
 */
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { ArrowLeft } from 'lucide-vue-next'
import {
  useProductionPipeline,
  type LocalPipelineTask,
} from '@/composables/useProductionPipeline'
import {
  PIPELINE_STATUS_TO_CODE,
  type PipelineStatusCode,
} from '@/api/productionTasks'

const route = useRoute()
const router = useRouter()
const projectId = computed(() => route.params.id as string)

const pipeline = useProductionPipeline(projectId, { collaborator: true })
const { tasks, loading, scope, refreshAll, patchTaskCollaborator, membersByIds } = pipeline

const PIPELINE_STATUSES = ['待拍摄', '待剪辑', '待发布', '已发布'] as const

const statusEditingId = ref<number | null>(null)
const draftStatus = ref<string>('待拍摄')

function goBack() {
  router.push('/ip-console/hub')
}

function publishParts(publishAt: string): { dateSlash: string; hour: string } {
  const m = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})/.exec(publishAt?.trim() ?? '')
  if (!m) return { dateSlash: '—', hour: '—' }
  return { dateSlash: `${m[1]}/${m[2]}/${m[3]}`, hour: `${m[4]}:${m[5]}` }
}

function openStatusEdit(task: LocalPipelineTask) {
  statusEditingId.value = task.id
  draftStatus.value = task.status
}

async function saveStatus(taskId: number) {
  const code = PIPELINE_STATUS_TO_CODE[draftStatus.value] as PipelineStatusCode | undefined
  if (!code) {
    ElMessage.warning('无效状态')
    return
  }
  try {
    await patchTaskCollaborator(taskId, { pipeline_status: code })
    statusEditingId.value = null
    ElMessage.success('状态已更新')
  } catch (e) {
    ElMessage.error((e as Error)?.message || '更新失败')
  }
}

onMounted(() => {
  scope.value = 'mine'
  void refreshAll(false)
})
</script>

<template>
  <div class="pipeline-collab-page">
    <header class="pipeline-collab-header">
      <button type="button" class="pipeline-collab-back" @click="goBack">
        <ArrowLeft :size="18" :stroke-width="2" aria-hidden="true" />
        返回项目矩阵
      </button>
      <h1 class="pipeline-collab-title">排产跟踪</h1>
      <p class="pipeline-collab-sub">仅显示分配给您的任务</p>
    </header>

    <div v-loading="loading" class="pipeline-collab-body">
      <table v-if="tasks.length" class="pipeline-collab-table">
        <thead>
          <tr>
            <th>标题</th>
            <th>发布时间</th>
            <th>负责人</th>
            <th>状态</th>
            <th>操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="task in tasks" :key="task.id">
            <td class="pipeline-collab-title-cell">{{ task.publishTitle }}</td>
            <td>
              <span>{{ publishParts(task.publishAt).dateSlash }}</span>
              <span class="pipeline-collab-time">{{ publishParts(task.publishAt).hour }}</span>
            </td>
            <td>
              <span
                v-for="m in membersByIds(task.executorIds)"
                :key="m.id"
                class="pipeline-collab-avatar"
                :style="{ backgroundColor: m.color }"
              >
                {{ m.name.slice(0, 1) }}
              </span>
            </td>
            <td>
              <template v-if="statusEditingId === task.id">
                <select v-model="draftStatus" class="pipeline-collab-select">
                  <option v-for="s in PIPELINE_STATUSES" :key="s" :value="s">{{ s }}</option>
                </select>
              </template>
              <span v-else class="pipeline-collab-status">{{ task.status }}</span>
            </td>
            <td>
              <template v-if="statusEditingId === task.id">
                <button type="button" class="pipeline-collab-link" @click="saveStatus(task.id)">保存</button>
                <button type="button" class="pipeline-collab-link muted" @click="statusEditingId = null">取消</button>
              </template>
              <button v-else type="button" class="pipeline-collab-link" @click="openStatusEdit(task)">
                改状态
              </button>
            </td>
          </tr>
        </tbody>
      </table>
      <p v-else class="pipeline-collab-empty">暂无分配给您的排产任务</p>
    </div>
  </div>
</template>

<style scoped>
.pipeline-collab-page {
  min-height: 100%;
  padding: 24px 32px 48px;
  background: var(--el-bg-color-page);
}
.pipeline-collab-header {
  margin-bottom: 20px;
}
.pipeline-collab-back {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  border: none;
  background: none;
  color: var(--el-text-color-secondary);
  cursor: pointer;
  font-size: 13px;
  padding: 0;
  margin-bottom: 8px;
}
.pipeline-collab-title {
  font-size: 20px;
  font-weight: 600;
  margin: 0 0 4px;
}
.pipeline-collab-sub {
  margin: 0;
  font-size: 13px;
  color: var(--el-text-color-secondary);
}
.pipeline-collab-table {
  width: 100%;
  border-collapse: collapse;
  background: var(--el-bg-color);
  border-radius: 12px;
  overflow: hidden;
  font-size: 13px;
}
.pipeline-collab-table th,
.pipeline-collab-table td {
  padding: 12px 14px;
  border-bottom: 1px solid var(--el-border-color-lighter);
  text-align: left;
}
.pipeline-collab-title-cell {
  max-width: 280px;
  font-weight: 500;
}
.pipeline-collab-time {
  display: block;
  font-size: 12px;
  color: var(--el-text-color-secondary);
}
.pipeline-collab-avatar {
  display: inline-flex;
  width: 24px;
  height: 24px;
  border-radius: 50%;
  align-items: center;
  justify-content: center;
  color: #fff;
  font-size: 11px;
  margin-right: 4px;
}
.pipeline-collab-select {
  font-size: 13px;
  padding: 4px 8px;
}
.pipeline-collab-link {
  border: none;
  background: none;
  color: var(--el-color-primary);
  cursor: pointer;
  font-size: 13px;
  margin-right: 8px;
}
.pipeline-collab-link.muted {
  color: var(--el-text-color-secondary);
}
.pipeline-collab-empty {
  text-align: center;
  color: var(--el-text-color-secondary);
  padding: 48px 16px;
}
</style>