<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue'
import { ElMessageBox } from 'element-plus'
import {
  BEAUTY_OPTIONS,
  DEMO_BADGE,
  PROJECTS,
  SAMPLE_MEDIA,
  TABOO_OPTIONS,
  emptyDraft,
  mediaById,
  previewUrlOf,
  projectById,
  rememberLocalMedia,
} from '../model/library'
import { getTask, persistLocalMedia, saveSettings, submitNewTask, upsertDraft } from '../model/store'
import type { CreateDraft, SampleMedia } from '../model/types'

type MediaGroup = 'main' | 'broll' | 'script' | 'cover'
type MediaKey = 'mains' | 'brolls' | 'scripts' | 'covers'

const props = defineProps<{
  visible: boolean
  taskId: string | null
  mode: 'create' | 'settings'
  presetProjectId?: string
}>()

const emit = defineEmits<{
  close: []
  submitted: [taskId: string]
}>()

const step = ref(1)
const draft = ref<CreateDraft>(emptyDraft())
const initial = ref('')
const tried = ref(false)
const submitting = ref(false)
const leaveAsk = ref(false)
const pickerGroup = ref<MediaGroup | null>(null)
const opener = ref<HTMLElement | null>(null)
const nameInput = ref<HTMLInputElement | null>(null)
const fileInput = ref<HTMLInputElement | null>(null)
const pendingGroup = ref<MediaGroup>('main')
const mediaTick = ref(0)
const fileError = ref('')
const dragGroup = ref<MediaGroup | null>(null)

const dirty = computed(() => JSON.stringify(draft.value) !== initial.value)

const project = computed(() => projectById(draft.value.projectId))

const step1Error = computed(() => {
  if (!tried.value || step.value !== 1) return { project: '', name: '', mains: '' }
  return {
    project: draft.value.projectId ? '' : '请选择所属项目',
    name: draft.value.name.trim() ? '' : '请填写任务名',
    mains: draft.value.mains.length > 0 ? '' : '至少选择一条主片',
  }
})

const step2Error = computed(() => {
  if (!tried.value || step.value !== 2) return { platform: '', audience: '', goal: '', taboo: '' }
  return {
    platform: draft.value.platform.trim() ? '' : '请填写平台',
    audience: draft.value.audience.trim() ? '' : '请填写目标受众',
    goal: draft.value.goal.trim() ? '' : '请填写希望观众看完做什么',
    taboo: draft.value.taboo.trim() ? '' : '请选择或填写禁忌，没有就选「无额外禁忌」',
  }
})

const primaryLabel = computed(() => {
  if (step.value === 1) return '下一步'
  if (props.mode === 'settings') return '保存设置'
  return draft.value.mode === 'director' ? '生成导演方案' : '开始模拟初剪'
})

function load() {
  step.value = 1
  tried.value = false
  leaveAsk.value = false
  pickerGroup.value = null
  fileError.value = ''
  dragGroup.value = null
  const task = props.taskId ? getTask(props.taskId) : null
  if (task) draft.value = JSON.parse(JSON.stringify(task.draft)) as CreateDraft
  else draft.value = emptyDraft(props.presetProjectId || '')
  initial.value = JSON.stringify(draft.value)
}

watch(() => props.visible, async (open) => {
  if (open) {
    opener.value = document.activeElement instanceof HTMLElement ? document.activeElement : null
    load()
    await nextTick()
    nameInput.value?.focus()
  } else {
    opener.value?.focus()
  }
})

function sameDefaults(current: CreateDraft, projectId: string): boolean {
  const item = projectById(projectId)
  if (!item) return true
  return current.audience === item.audience
    && current.tone === item.tone
    && current.platform === item.platform
    && current.goal === item.goal
    && current.taboo === item.taboo
}

async function onProject(id: string) {
  const next = projectById(id)
  if (!next || id === draft.value.projectId) {
    draft.value.projectId = id
    return
  }
  const previous = draft.value.projectId
  const filled = draft.value.audience || draft.value.tone || draft.value.goal
  if (previous && filled && !sameDefaults(draft.value, previous)) {
    try {
      await ElMessageBox.confirm('受众和语言风格已经改过。要换成新项目的默认值吗？', '切换项目', {
        confirmButtonText: '应用新默认值',
        cancelButtonText: '保留已填内容',
        distinguishCancelAndClose: true,
      })
      draft.value.audience = next.audience
      draft.value.tone = next.tone
      draft.value.platform = next.platform
      draft.value.goal = next.goal
      draft.value.taboo = next.taboo
    } catch {
      // 保留已填内容
    }
  } else {
    draft.value.audience = next.audience
    draft.value.tone = next.tone
    draft.value.platform = next.platform
    draft.value.goal = next.goal
    draft.value.taboo = next.taboo
  }
  draft.value.projectId = id
}

function listKey(group: MediaGroup): MediaKey {
  if (group === 'main') return 'mains'
  if (group === 'broll') return 'brolls'
  if (group === 'script') return 'scripts'
  return 'covers'
}

function mediaOf(id: string): SampleMedia | undefined {
  void mediaTick.value
  return mediaById(id)
}

function previewOf(id: string): string | undefined {
  void mediaTick.value
  return previewUrlOf(id)
}

function groupLabel(group: MediaGroup): string {
  if (group === 'main') return '主片'
  if (group === 'broll') return '补镜'
  if (group === 'script') return '文稿'
  return '参考封面'
}

function sceneLabel(item: SampleMedia | undefined): string {
  if (!item) return '素材'
  if (item.source === 'local' && !previewOf(item.id)) return '本机'
  if (item.scene === 'talk') return '口播'
  if (item.scene === 'check') return '核单'
  if (item.scene === 'pick') return '挑款'
  if (item.scene === 'box') return '封箱'
  if (item.scene === 'note') return '文稿'
  if (item.scene === 'poster') return '封面'
  return '素材'
}

function acceptOf(group: MediaGroup): string {
  if (group === 'script') return '.txt,.md,text/plain'
  if (group === 'cover') return 'image/*'
  return 'video/*'
}

function formatDuration(seconds: number): string {
  if (!Number.isFinite(seconds) || seconds < 0.05) return '本机片子'
  const minutes = Math.floor(seconds / 60)
  const rest = seconds - minutes * 60
  return `${minutes}:${rest.toFixed(2).padStart(5, '0')}`
}

function ratioOf(width: number, height: number): string {
  if (!width || !height) return '—'
  const ratio = width / height
  if (Math.abs(ratio - 9 / 16) < 0.08) return '9:16'
  if (Math.abs(ratio - 3 / 4) < 0.08) return '3:4'
  if (Math.abs(ratio - 16 / 9) < 0.08) return '16:9'
  return `${width}×${height}`
}

function fileMatches(file: File, group: MediaGroup): boolean {
  if (group === 'script') return file.type.startsWith('text/') || /\.(txt|md)$/i.test(file.name)
  if (group === 'cover') return file.type.startsWith('image/')
  return file.type.startsWith('video/')
}

function probeMedia(file: File, url: string, group: MediaGroup): Promise<{ durationLabel: string; ratio: string }> {
  if (group === 'script') return Promise.resolve({ durationLabel: '文本', ratio: '—' })
  if (group === 'cover') {
    return new Promise((resolve) => {
      const image = new Image()
      image.onload = () => resolve({ durationLabel: '静帧', ratio: ratioOf(image.naturalWidth, image.naturalHeight) })
      image.onerror = () => resolve({ durationLabel: '静帧', ratio: '—' })
      image.src = url
    })
  }
  return new Promise((resolve) => {
    const video = document.createElement('video')
    video.preload = 'metadata'
    video.onloadedmetadata = () => {
      resolve({
        durationLabel: formatDuration(video.duration),
        ratio: ratioOf(video.videoWidth, video.videoHeight),
      })
    }
    video.onerror = () => resolve({ durationLabel: '本机片子', ratio: '—' })
    video.src = url
  })
}

async function addLocalFiles(group: MediaGroup, files: FileList | File[]) {
  const list = [...files]
  if (list.length === 0) return
  const rejected = list.filter((file) => !fileMatches(file, group))
  const accepted = list.filter((file) => fileMatches(file, group))
  fileError.value = rejected.length > 0 ? `${groupLabel(group)}只能选择对应类型的本机文件` : ''
  const key = listKey(group)
  for (const file of accepted) {
    const id = `local-${group}-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 7)}`
    const previewUrl = group === 'script' ? undefined : URL.createObjectURL(file)
    const meta = previewUrl
      ? await probeMedia(file, previewUrl, group)
      : { durationLabel: '文本', ratio: '—' }
    rememberLocalMedia({
      id,
      group,
      name: file.name,
      durationLabel: meta.durationLabel,
      ratio: meta.ratio,
      scene: group === 'cover' ? 'poster' : group === 'script' ? 'note' : group === 'broll' ? 'pick' : 'talk',
      projects: [],
      source: 'local',
      mime: file.type,
    }, previewUrl)
    if (!draft.value[key].includes(id)) draft.value[key] = [...draft.value[key], id]
  }
  mediaTick.value += 1
  persistLocalMedia()
}

function openLocalPicker(group: MediaGroup) {
  pendingGroup.value = group
  fileError.value = ''
  const input = fileInput.value
  if (!input) return
  input.accept = acceptOf(group)
  input.value = ''
  input.click()
}

function onFileChange(event: Event) {
  const input = event.target as HTMLInputElement
  if (input.files) void addLocalFiles(pendingGroup.value, input.files)
}

function onDrop(group: MediaGroup, event: DragEvent) {
  dragGroup.value = null
  if (event.dataTransfer?.files) void addLocalFiles(group, event.dataTransfer.files)
}

const selectedItems = computed(() => {
  void mediaTick.value
  const rows: { id: string; key: MediaKey; group: MediaGroup }[] = []
  for (const id of draft.value.mains) rows.push({ id, key: 'mains', group: 'main' })
  for (const id of draft.value.brolls) rows.push({ id, key: 'brolls', group: 'broll' })
  for (const id of draft.value.scripts) rows.push({ id, key: 'scripts', group: 'script' })
  for (const id of draft.value.covers) rows.push({ id, key: 'covers', group: 'cover' })
  return rows
})

function toggleMedia(id: string) {
  if (!pickerGroup.value) return
  const key = listKey(pickerGroup.value)
  const list = draft.value[key]
  if (list.includes(id)) draft.value[key] = list.filter((item) => item !== id)
  else draft.value[key] = [...list, id]
}

function moveMedia(key: 'mains' | 'brolls' | 'scripts' | 'covers', index: number, direction: -1 | 1) {
  const target = index + direction
  const list = [...draft.value[key]]
  if (target < 0 || target >= list.length) return
  const [item] = list.splice(index, 1)
  list.splice(target, 0, item)
  draft.value[key] = list
}

function removeMedia(key: 'mains' | 'brolls' | 'scripts' | 'covers', id: string) {
  draft.value[key] = draft.value[key].filter((item) => item !== id)
}

function goNext() {
  tried.value = true
  if (!draft.value.projectId || !draft.value.name.trim() || draft.value.mains.length === 0) return
  step.value = 2
  tried.value = false
}

function submit() {
  if (step.value === 1) {
    goNext()
    return
  }
  tried.value = true
  if (step2Error.value.platform || step2Error.value.audience || step2Error.value.goal || step2Error.value.taboo) return
  if (submitting.value) return
  submitting.value = true
  try {
    if (props.mode === 'settings' && props.taskId) {
      const task = getTask(props.taskId)
      if (task) saveSettings(task, draft.value)
      emit('close')
      return
    }
    const task = submitNewTask(draft.value, props.taskId)
    if (task) emit('submitted', task.id)
  } finally {
    submitting.value = false
  }
}

function requestClose() {
  if (!dirty.value) {
    emit('close')
    return
  }
  leaveAsk.value = true
}

function saveDraftAndClose() {
  if (props.mode === 'settings' && props.taskId) {
    const task = getTask(props.taskId)
    if (task) saveSettings(task, draft.value)
  } else {
    upsertDraft(draft.value, props.taskId)
  }
  leaveAsk.value = false
  emit('close')
}

function discardAndClose() {
  leaveAsk.value = false
  emit('close')
}

function beforeClose(done: () => void) {
  if (!dirty.value) {
    done()
    return
  }
  leaveAsk.value = true
}

const pickerItems = computed(() => SAMPLE_MEDIA.filter((item) => item.group === pickerGroup.value))
</script>

<template>
  <el-dialog
    :model-value="visible"
    width="min(1080px, calc(100vw - 24px))"
    :close-on-click-modal="false"
    :before-close="beforeClose"
    class="ae-overlay"
    @close="emit('close')"
  >
    <template #header>
      <div class="ae-app ae-inline">
        <strong>{{ mode === 'settings' ? '修改设置' : '新建剪辑' }}</strong>
        <span class="ae-demo">{{ DEMO_BADGE }}</span>
      </div>
    </template>
    <div class="ae-app ae-stack">
      <div class="ae-steps">
        <span class="ae-step-chip" :data-on="step === 1">1 项目与素材</span>
        <span class="ae-step-chip" :data-on="step === 2">2 剪辑意图</span>
      </div>

      <template v-if="step === 1">
        <div class="ae-create-layout">
          <div class="ae-stack">
            <div class="ae-field">
              <label for="ae-project">所属项目</label>
              <select id="ae-project" class="ae-input" :value="draft.projectId" @change="onProject(($event.target as HTMLSelectElement).value)">
                <option value="">请选择</option>
                <option v-for="item in PROJECTS" :key="item.id" :value="item.id">{{ item.name }}</option>
              </select>
              <p v-if="step1Error.project" class="ae-error">{{ step1Error.project }}</p>
            </div>
            <div class="ae-field">
              <label for="ae-name">任务名</label>
              <input id="ae-name" ref="nameInput" v-model="draft.name" class="ae-input" />
              <p v-if="step1Error.name" class="ae-error">{{ step1Error.name }}</p>
            </div>
            <div v-if="project" class="ae-grid-2">
              <div class="ae-field">
                <label for="ae-audience-sum">受众摘要</label>
                <input id="ae-audience-sum" v-model="draft.audience" class="ae-input" />
              </div>
              <div class="ae-field">
                <label for="ae-tone-sum">语言风格</label>
                <input id="ae-tone-sum" v-model="draft.tone" class="ae-input" />
              </div>
            </div>

            <div class="ae-field">
              <label>主片</label>
              <button
                type="button"
                class="ae-upload"
                :data-drag="dragGroup === 'main'"
                @click="openLocalPicker('main')"
                @dragover.prevent="dragGroup = 'main'"
                @dragleave="dragGroup = null"
                @drop.prevent="onDrop('main', $event)"
              >
                从本机选择片子，或把视频拖到这里。只在当前页面预览，不会上传。
              </button>
              <div class="ae-inline">
                <button type="button" class="ae-btn-ghost" @click="openLocalPicker('main')">从本机选择</button>
                <button type="button" class="ae-btn-ghost" @click="pickerGroup = 'main'">使用示例素材</button>
              </div>
              <p v-if="step1Error.mains" class="ae-error">{{ step1Error.mains }}</p>
              <p v-if="fileError" class="ae-error">{{ fileError }}</p>
              <div v-for="(id, index) in draft.mains" :key="id" class="ae-media-row">
                <div class="ae-pick-thumb">
                  <video v-if="previewOf(id) && mediaOf(id)?.group !== 'cover'" :src="previewOf(id)" muted playsinline />
                  <span v-else>{{ sceneLabel(mediaOf(id)) }}</span>
                </div>
                <div style="min-width: 0; flex: 1">
                  <p class="ae-card-title">{{ mediaOf(id)?.name || '本机素材' }}</p>
                  <p class="ae-muted">{{ mediaOf(id)?.durationLabel }} · {{ mediaOf(id)?.ratio }}</p>
                </div>
                <button type="button" class="ae-btn-text" @click="moveMedia('mains', index, -1)">上移</button>
                <button type="button" class="ae-btn-text" @click="moveMedia('mains', index, 1)">下移</button>
                <button type="button" class="ae-btn-text" @click="removeMedia('mains', id)">移除</button>
              </div>
            </div>

            <div class="ae-field">
              <label>补镜、文稿、参考封面（可选）</label>
              <div class="ae-inline">
                <button type="button" class="ae-btn-ghost" @click="pickerGroup = 'broll'">选择补镜示例</button>
                <button type="button" class="ae-btn-ghost" @click="openLocalPicker('broll')">上传补镜</button>
                <button type="button" class="ae-btn-ghost" @click="pickerGroup = 'script'">选择文稿示例</button>
                <button type="button" class="ae-btn-ghost" @click="pickerGroup = 'cover'">选择参考封面</button>
                <button type="button" class="ae-btn-ghost" @click="openLocalPicker('cover')">上传封面</button>
              </div>
              <div v-for="id in [...draft.brolls, ...draft.scripts, ...draft.covers]" :key="id" class="ae-media-row">
                <div class="ae-pick-thumb">
                  <img v-if="previewOf(id) && mediaOf(id)?.group === 'cover'" :src="previewOf(id)" alt="" />
                  <video v-else-if="previewOf(id)" :src="previewOf(id)" muted playsinline />
                  <span v-else>{{ sceneLabel(mediaOf(id)) }}</span>
                </div>
                <p class="ae-card-title" style="flex: 1">{{ mediaOf(id)?.name || '本机素材' }}</p>
                <button type="button" class="ae-btn-text" @click="removeMedia(mediaOf(id)?.group === 'broll' ? 'brolls' : mediaOf(id)?.group === 'script' ? 'scripts' : 'covers', id)">移除</button>
              </div>
            </div>
          </div>

          <aside class="ae-pick-preview" aria-label="已选素材展示">
            <p class="ae-section-title">已选素材</p>
            <p v-if="selectedItems.length === 0" class="ae-muted">还没有选择。选好后会在这里显示画面和文件名。</p>
            <div v-for="item in selectedItems" :key="item.id" class="ae-pick-card">
              <div class="ae-pick-thumb ae-pick-thumb-lg">
                <img v-if="previewOf(item.id) && item.group === 'cover'" :src="previewOf(item.id)" alt="" />
                <video v-else-if="previewOf(item.id)" :src="previewOf(item.id)" muted playsinline />
                <span v-else>{{ sceneLabel(mediaOf(item.id)) }}</span>
              </div>
              <div style="min-width: 0">
                <p class="ae-card-title">{{ mediaOf(item.id)?.name || '本机素材' }}</p>
                <p class="ae-muted">{{ groupLabel(item.group) }} · {{ mediaOf(item.id)?.durationLabel }} · {{ mediaOf(item.id)?.ratio }}</p>
              </div>
            </div>

            <div v-if="pickerGroup" class="ae-stack">
              <p class="ae-section-title">{{ groupLabel(pickerGroup) }}示例</p>
              <p class="ae-muted">点选后会出现在上方已选列表。也可以改从本机选择。</p>
              <button
                v-for="item in pickerItems"
                :key="item.id"
                type="button"
                class="ae-choice"
                :aria-pressed="draft[listKey(pickerGroup)].includes(item.id)"
                @click="toggleMedia(item.id)"
              >
                <span class="ae-card-title">{{ item.name }}</span>
                <span class="ae-muted">{{ item.durationLabel }} · {{ item.ratio }}</span>
              </button>
              <button type="button" class="ae-btn-ghost" @click="pickerGroup = null">选好了</button>
            </div>
          </aside>
        </div>
        <input
          ref="fileInput"
          class="ae-file"
          type="file"
          multiple
          tabindex="-1"
          aria-hidden="true"
          @change="onFileChange"
        />
      </template>

      <template v-else>
        <div class="ae-grid-2">
          <div class="ae-field">
            <label for="ae-platform">平台</label>
            <input id="ae-platform" v-model="draft.platform" class="ae-input" />
            <p v-if="step2Error.platform" class="ae-error">{{ step2Error.platform }}</p>
          </div>
          <div class="ae-field">
            <label for="ae-audience">目标受众</label>
            <input id="ae-audience" v-model="draft.audience" class="ae-input" />
            <p v-if="step2Error.audience" class="ae-error">{{ step2Error.audience }}</p>
          </div>
        </div>
        <div class="ae-field">
          <label for="ae-goal">希望观众看完做什么</label>
          <input id="ae-goal" v-model="draft.goal" class="ae-input" />
          <p v-if="step2Error.goal" class="ae-error">{{ step2Error.goal }}</p>
        </div>
        <div class="ae-field">
          <label for="ae-taboo">禁忌</label>
          <select id="ae-taboo" v-model="draft.taboo" class="ae-input">
            <option value="">请选择</option>
            <option v-for="item in TABOO_OPTIONS" :key="item" :value="item">{{ item }}</option>
          </select>
          <p v-if="step2Error.taboo" class="ae-error">{{ step2Error.taboo }}</p>
        </div>
        <details>
          <summary>高级项</summary>
          <div class="ae-stack" style="margin-top: 12px">
            <p class="ae-muted">本轮预览使用固定样片。竖版样片不会因为选择横版或时长而重新生成。</p>
            <div class="ae-grid-2">
              <div class="ae-field">
                <label for="ae-type">视频类型</label>
                <select id="ae-type" v-model="draft.videoType" class="ae-input">
                  <option>自动判断</option>
                  <option>口播</option>
                  <option>教程</option>
                </select>
              </div>
              <div class="ae-field">
                <label for="ae-ratio">比例</label>
                <select id="ae-ratio" v-model="draft.ratio" class="ae-input">
                  <option>自动判断</option>
                  <option>9:16</option>
                  <option>3:4</option>
                  <option>16:9</option>
                </select>
              </div>
              <div class="ae-field">
                <label for="ae-duration">时长</label>
                <select id="ae-duration" v-model="draft.durationChoice" class="ae-input">
                  <option>自动判断</option>
                  <option>30 秒内</option>
                  <option>1 分钟左右</option>
                </select>
              </div>
              <div class="ae-field">
                <label for="ae-style">剪辑风格</label>
                <select id="ae-style" v-model="draft.style" class="ae-input">
                  <option>自动判断</option>
                  <option>干脆</option>
                  <option>留白</option>
                </select>
              </div>
            </div>
            <div class="ae-field">
              <label for="ae-beauty">轻美颜强度</label>
              <select id="ae-beauty" v-model="draft.beauty" class="ae-input">
                <option v-for="item in BEAUTY_OPTIONS" :key="item.id" :value="item.id">{{ item.label }}</option>
              </select>
            </div>
            <div class="ae-field">
              <label for="ae-notes">补充要求</label>
              <textarea id="ae-notes" v-model="draft.notes" class="ae-area" />
            </div>
          </div>
        </details>
        <div class="ae-grid-2">
          <button type="button" class="ae-choice" :aria-pressed="draft.mode === 'director'" @click="draft.mode = 'director'">
            <span class="ae-card-title">导演模式</span>
            <span class="ae-muted">先选开头、确认结构</span>
          </button>
          <button type="button" class="ae-choice" :aria-pressed="draft.mode === 'one_click'" @click="draft.mode = 'one_click'">
            <span class="ae-card-title">一键剪辑</span>
            <span class="ae-muted">直接看模拟初剪</span>
          </button>
        </div>
      </template>

      <div v-if="leaveAsk" class="ae-stack">
        <p>这份内容有改动。</p>
        <div class="ae-inline">
          <button type="button" class="ae-btn" @click="saveDraftAndClose">保存草稿</button>
          <button type="button" class="ae-btn-ghost" @click="discardAndClose">放弃本次修改</button>
          <button type="button" class="ae-btn-text" @click="leaveAsk = false">继续填写</button>
        </div>
      </div>
    </div>
    <template #footer>
      <div class="ae-app ae-inline" style="justify-content: flex-end">
        <button v-if="step === 2" type="button" class="ae-btn-ghost" @click="step = 1">上一步</button>
        <button type="button" class="ae-btn-text" @click="requestClose">关闭</button>
        <button type="button" class="ae-btn" :disabled="submitting" @click="submit">{{ primaryLabel }}</button>
      </div>
    </template>
  </el-dialog>
</template>
