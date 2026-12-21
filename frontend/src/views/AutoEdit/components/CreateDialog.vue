<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  CLIP_TYPES,
  DEMO_BADGE,
  DURATION_PRESETS,
  GOAL_OPTIONS,
  MATERIAL_GROUPS,
  NOTE_TAGS,
  PLATFORM_OPTIONS,
  PROJECTS,
  RATIO_OPTIONS,
  SAMPLE_MEDIA,
  emptyDraft,
  isAutoTaskName,
  makeTaskName,
  mediaById,
  previewUrlOf,
  projectById,
  rememberLocalMedia,
} from '../model/library'
import { getTask, persistLocalMedia, saveSettings, submitNewTask, upsertDraft } from '../model/store'
import { DINGMA_CHAPTERS, sampleVideoSrc } from '../model/samplePack'
import type { CreateDraft, MediaGroup, SampleMedia } from '../model/types'

/** public 样片必须动态绑定，静态路径会被 Vite 当成模块导入并报找不到文件 */
const dingmaPoster = DINGMA_CHAPTERS[0]!.thumb
const dingmaVideoSrc = sampleVideoSrc(false)

type MediaKey = 'mains' | 'brolls' | 'scripts' | 'covers' | 'refs' | 'music' | 'brands'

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
const opener = ref<HTMLElement | null>(null)
const previewId = ref('')
const nameInput = ref<HTMLInputElement | null>(null)
const fileInput = ref<HTMLInputElement | null>(null)
const pendingGroup = ref<MediaGroup>('main')
const mediaTick = ref(0)
const fileError = ref('')
const dragMain = ref(false)
const sourceAsk = ref<MediaGroup | null>(null)
const libraryGroup = ref<MediaGroup | null>(null)

const dirty = computed(() => JSON.stringify(draft.value) !== initial.value)
const project = computed(() => projectById(draft.value.projectId))

const step1Error = computed(() => {
  if (!tried.value || step.value !== 1) return { project: '', name: '', platform: '', mains: '' }
  return {
    project: draft.value.projectId ? '' : '请选择所属项目',
    name: draft.value.name.trim() ? '' : '请填写任务名称',
    platform: draft.value.platforms.length > 0 ? '' : '请选择发布平台',
    mains: draft.value.mains.length > 0 ? '' : '至少添加一条主视频',
  }
})

const step2Error = computed(() => {
  if (!tried.value || step.value !== 2) return { audience: '', goal: '' }
  return {
    audience: draft.value.audience.trim() ? '' : '请填写目标受众',
    goal: draft.value.goal.trim() ? '' : '请选择视频目标',
  }
})

const selectedIds = computed(() => {
  void mediaTick.value
  return [
    ...draft.value.mains,
    ...draft.value.brolls,
    ...draft.value.scripts,
    ...draft.value.refs,
    ...draft.value.covers,
    ...draft.value.music,
    ...draft.value.brands,
  ]
})

const previewItem = computed(() => {
  void mediaTick.value
  const id = selectedIds.value.includes(previewId.value) ? previewId.value : (selectedIds.value[0] ?? '')
  return id
})

const libraryItems = computed(() => {
  if (!libraryGroup.value) return []
  return SAMPLE_MEDIA.filter((item) => item.group === libraryGroup.value)
})

function load() {
  step.value = 1
  tried.value = false
  leaveAsk.value = false
  fileError.value = ''
  dragMain.value = false
  sourceAsk.value = null
  libraryGroup.value = null
  const task = props.taskId ? getTask(props.taskId) : null
  if (task) draft.value = normalizeDraft(JSON.parse(JSON.stringify(task.draft)) as CreateDraft)
  else draft.value = emptyDraft(props.presetProjectId || '')
  previewId.value = draft.value.mains[0] ?? ''
  initial.value = JSON.stringify(draft.value)
}

function normalizeDraft(raw: CreateDraft): CreateDraft {
  const base = emptyDraft(raw.projectId)
  const platforms = raw.platforms?.length ? raw.platforms : (raw.platform ? [raw.platform] : base.platforms)
  return {
    ...base,
    ...raw,
    clipType: raw.clipType || base.clipType,
    title: raw.title ?? '',
    topics: raw.topics ?? '',
    platforms,
    platform: platforms[0] ?? raw.platform ?? '',
    durationPreset: raw.durationPreset || raw.durationChoice || base.durationPreset,
    durationMin: raw.durationMin ?? '',
    durationMax: raw.durationMax ?? '',
    ratio: raw.ratio && raw.ratio !== '自动判断' ? raw.ratio : base.ratio,
    feelings: raw.feelings?.length ? raw.feelings : base.feelings,
    editMethod: raw.editMethod || base.editMethod,
    styleSource: raw.styleSource || base.styleSource,
    noteTags: raw.noteTags ?? [],
    referenceFocus: raw.referenceFocus ?? [],
    mains: raw.mains ?? [],
    brolls: raw.brolls ?? [],
    scripts: raw.scripts ?? [],
    covers: raw.covers ?? [],
    refs: raw.refs ?? [],
    music: raw.music ?? [],
    brands: raw.brands ?? [],
  }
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
}, { immediate: true })

function defaultGoal(projectGoal: string): string {
  return projectGoal || 'AI 自动判断'
}

function sameDefaults(current: CreateDraft, projectId: string): boolean {
  const item = projectById(projectId)
  if (!item) return true
  return current.audience === item.audience
    && current.tone === item.tone
    && current.goal === defaultGoal(item.goal)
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
      await ElMessageBox.confirm('受众已经改过。要换成新项目的默认值吗？', '切换项目', {
        confirmButtonText: '应用新默认值',
        cancelButtonText: '保留已填内容',
        distinguishCancelAndClose: true,
      })
      draft.value.audience = next.audience
      draft.value.tone = next.tone
      draft.value.goal = defaultGoal(next.goal)
      draft.value.taboo = next.taboo
    } catch {
      // 保留已填内容
    }
  } else {
    draft.value.audience = next.audience
    draft.value.tone = next.tone
    draft.value.goal = defaultGoal(next.goal)
    draft.value.taboo = next.taboo
  }
  draft.value.projectId = id
  draft.value.mains = draft.value.mains.filter(mediaId => {
    const media = mediaById(mediaId)
    return media?.source === 'local' || !media?.projects.length || media.projects.includes(id)
  })
  if (!draft.value.name.trim() || isAutoTaskName(draft.value.name)) {
    draft.value.name = makeTaskName(id)
  }
}

function listKey(group: MediaGroup): MediaKey {
  if (group === 'main') return 'mains'
  if (group === 'broll') return 'brolls'
  if (group === 'script') return 'scripts'
  if (group === 'ref') return 'refs'
  if (group === 'music') return 'music'
  if (group === 'brand') return 'brands'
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
  return MATERIAL_GROUPS.find((item) => item.id === group)?.label ?? '素材'
}

function sceneLabel(item: SampleMedia | undefined): string {
  if (!item) return '素材'
  return groupLabel(item.group)
}

function acceptOf(group: MediaGroup): string {
  if (group === 'script') return '.txt,.md,text/plain'
  if (group === 'cover' || group === 'brand') return 'image/*'
  if (group === 'music') return 'audio/*'
  return 'video/*'
}

function formatDuration(seconds: number): string {
  if (!Number.isFinite(seconds) || seconds < 0.05) return '本机文件'
  const minutes = Math.floor(seconds / 60)
  const rest = seconds - minutes * 60
  return `${minutes}:${rest.toFixed(2).padStart(5, '0')}`
}

function formatSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

function ratioOf(width: number, height: number): string {
  if (!width || !height) return '—'
  const ratio = width / height
  if (Math.abs(ratio - 9 / 16) < 0.08) return '9:16'
  if (Math.abs(ratio - 3 / 4) < 0.08) return '3:4'
  if (Math.abs(ratio - 16 / 9) < 0.08) return '16:9'
  if (Math.abs(ratio - 1) < 0.08) return '1:1'
  return `${width}×${height}`
}

function fileMatches(file: File, group: MediaGroup): boolean {
  if (group === 'script') return file.type.startsWith('text/') || /\.(txt|md)$/i.test(file.name)
  if (group === 'cover' || group === 'brand') return file.type.startsWith('image/')
  if (group === 'music') return file.type.startsWith('audio/')
  return file.type.startsWith('video/')
}

function probeMedia(url: string, group: MediaGroup): Promise<{ durationLabel: string; ratio: string }> {
  if (group === 'script') return Promise.resolve({ durationLabel: '文本', ratio: '—' })
  if (group === 'cover' || group === 'brand') {
    return new Promise((resolve) => {
      const image = new Image()
      image.onload = () => resolve({ durationLabel: '静帧', ratio: ratioOf(image.naturalWidth, image.naturalHeight) })
      image.onerror = () => resolve({ durationLabel: '静帧', ratio: '—' })
      image.src = url
    })
  }
  return new Promise((resolve) => {
    const media = document.createElement(group === 'music' ? 'audio' : 'video')
    media.preload = 'metadata'
    media.onloadedmetadata = () => {
      const video = media as HTMLVideoElement
      resolve({
        durationLabel: formatDuration(media.duration),
        ratio: group === 'music' ? '—' : ratioOf(video.videoWidth, video.videoHeight),
      })
    }
    media.onerror = () => resolve({ durationLabel: '本机文件', ratio: '—' })
    media.src = url
  })
}

function fillNameFromFile(fileName: string) {
  if (draft.value.name.trim()) return
  draft.value.name = fileName.replace(/\.[^.]+$/, '')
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
      ? await probeMedia(previewUrl, group)
      : { durationLabel: '文本', ratio: '—' }
    rememberLocalMedia({
      id,
      group,
      name: file.name,
      durationLabel: meta.durationLabel,
      ratio: meta.ratio,
      scene: group === 'cover' || group === 'brand' ? 'poster' : group === 'script' || group === 'music' ? 'note' : group === 'broll' ? 'pick' : 'talk',
      projects: [],
      source: 'local',
      mime: file.type,
      sizeLabel: formatSize(file.size),
    }, previewUrl)
    if (!draft.value[key].includes(id)) draft.value[key] = [...draft.value[key], id]
    if (group === 'main') fillNameFromFile(file.name)
  }
  if (!previewId.value && selectedIds.value.length > 0) previewId.value = selectedIds.value[0] ?? ''
  mediaTick.value += 1
  persistLocalMedia()
  sourceAsk.value = null
}

function addLibraryItem(id: string) {
  const item = mediaById(id)
  if (!item) return
  const key = listKey(item.group)
  if (!draft.value[key].includes(id)) draft.value[key] = [...draft.value[key], id]
  if (item.group === 'main') fillNameFromFile(item.name)
  libraryGroup.value = null
  previewId.value = id
  mediaTick.value += 1
}

function openLocalPicker(group: MediaGroup) {
  pendingGroup.value = group
  fileError.value = ''
  sourceAsk.value = null
  const input = fileInput.value
  if (!input) return
  input.accept = acceptOf(group)
  input.value = ''
  input.click()
}

function askSource(group: MediaGroup) {
  sourceAsk.value = group
  libraryGroup.value = null
  fileError.value = ''
}

function openLibrary(group: MediaGroup) {
  libraryGroup.value = group
  sourceAsk.value = null
}

function onFileChange(event: Event) {
  const input = event.target as HTMLInputElement
  if (input.files) void addLocalFiles(pendingGroup.value, input.files)
}

function onMainDrop(event: DragEvent) {
  dragMain.value = false
  if (event.dataTransfer?.files) void addLocalFiles('main', event.dataTransfer.files)
}

function togglePlatform(name: string) {
  const next = draft.value.platforms.includes(name)
    ? draft.value.platforms.filter((item) => item !== name)
    : [...draft.value.platforms, name]
  draft.value.platforms = next
  draft.value.platform = next[0] ?? ''
}

function toggleNoteTag(name: string) {
  draft.value.noteTags = draft.value.noteTags.includes(name)
    ? draft.value.noteTags.filter((item) => item !== name)
    : [...draft.value.noteTags, name]
}

function removeMedia(id: string) {
  const item = mediaOf(id)
  if (!item) return
  const key = listKey(item.group)
  draft.value[key] = draft.value[key].filter((entry) => entry !== id)
  if (previewId.value === id) previewId.value = selectedIds.value[0] ?? ''
}

function goNext() {
  tried.value = true
  if (!draft.value.projectId || !draft.value.name.trim() || draft.value.platforms.length === 0 || draft.value.mains.length === 0) return
  const min = Number(draft.value.durationMin.replace(/秒$/, ''))
  const max = Number(draft.value.durationMax.replace(/秒$/, ''))
  if (draft.value.durationPreset === '自定义' && !(min > 0 && max >= min && Number.isFinite(max))) {
    fileError.value = '请输入正数秒数，最长时长不能小于最短时长'
    return
  }
  step.value = 2
  tried.value = false
}

function submit(mode: 'director' | 'one_click') {
  if (step.value === 1) {
    goNext()
    return
  }
  tried.value = true
  if (step2Error.value.audience || step2Error.value.goal) return
  if (submitting.value) return
  if (props.mode === 'create') draft.value.mode = mode
  draft.value.platform = draft.value.platforms.join('、')
  if (!draft.value.refs.length) draft.value.referenceFocus = []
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

function saveDraftOnly() {
  if (props.mode === 'settings' && props.taskId) {
    const task = getTask(props.taskId)
    if (!draft.value.mains.length || !draft.value.name.trim()) {
      leaveAsk.value = false
      tried.value = true
      return
    }
    if (task) saveSettings(task, draft.value)
  } else {
    upsertDraft(draft.value, props.taskId)
  }
  initial.value = JSON.stringify(draft.value)
  ElMessage.success('已保存到本机')
  emit('close')
}

function requestClose() {
  if (!dirty.value) {
    emit('close')
    return
  }
  leaveAsk.value = true
}

function saveDraftAndClose() {
  saveDraftOnly()
  leaveAsk.value = false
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

function onDialogVisible(open: boolean) {
  if (open) return
  requestClose()
}
</script>

<template>
  <el-dialog
    :model-value="visible"
    width="min(1080px, calc(100vw - 24px))"
    :close-on-click-modal="false"
    :close-on-press-escape="true"
    :before-close="beforeClose"
    class="ae-overlay"
    @update:model-value="onDialogVisible"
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

      <div v-if="leaveAsk" class="ae-leave-ask">
        <p>这份内容有改动。</p>
        <div class="ae-inline">
          <button type="button" class="ae-btn" @click="saveDraftAndClose">保存草稿</button>
          <button type="button" class="ae-btn-ghost" @click="discardAndClose">放弃本次修改</button>
          <button type="button" class="ae-btn-text" @click="leaveAsk = false">继续填写</button>
        </div>
      </div>

      <template v-if="step === 1">
        <div class="ae-create-layout">
          <div class="ae-stack">
            <div class="ae-grid-2">
              <div class="ae-field">
                <label for="ae-project">所属项目</label>
                <select id="ae-project" :disabled="mode === 'settings'" class="ae-input" :value="draft.projectId" @change="onProject(($event.target as HTMLSelectElement).value)">
                  <option value="">请选择</option>
                  <option v-for="item in PROJECTS" :key="item.id" :value="item.id">{{ item.name }}</option>
                </select>
                <p v-if="step1Error.project" class="ae-error">{{ step1Error.project }}</p>
              </div>
              <div class="ae-field">
                <label for="ae-name">任务名称</label>
                <input id="ae-name" ref="nameInput" v-model="draft.name" class="ae-input" placeholder="选择项目后自动生成" />
                <p v-if="step1Error.name" class="ae-error">{{ step1Error.name }}</p>
              </div>
              <div class="ae-field">
                <label for="ae-clip-type">片子类型</label>
                <select id="ae-clip-type" v-model="draft.clipType" class="ae-input">
                  <option v-for="item in CLIP_TYPES" :key="item">{{ item }}</option>
                </select>
              </div>
              <div class="ae-field">
                <label>发布平台</label>
                <div class="ae-inline">
                  <button
                    v-for="item in PLATFORM_OPTIONS"
                    :key="item"
                    type="button"
                    class="ae-chip"
                    :aria-pressed="draft.platforms.includes(item)"
                    @click="togglePlatform(item)"
                  >{{ item }}</button>
                </div>
                <p v-if="step1Error.platform" class="ae-error">{{ step1Error.platform }}</p>
              </div>
              <div class="ae-field">
                <label for="ae-ratio">视频比例</label>
                <select id="ae-ratio" v-model="draft.ratio" class="ae-input">
                  <option v-for="item in RATIO_OPTIONS" :key="item">{{ item }}</option>
                </select>
              </div>
              <div class="ae-field">
                <label>成片时长</label>
                <div class="ae-inline">
                  <button
                    v-for="item in DURATION_PRESETS"
                    :key="item"
                    type="button"
                    class="ae-chip"
                    :aria-pressed="draft.durationPreset === item"
                    @click="draft.durationPreset = item; draft.durationChoice = item"
                  >{{ item }}</button>
                </div>
                <div v-if="draft.durationPreset === '自定义'" class="ae-inline">
                  <input v-model="draft.durationMin" class="ae-input" placeholder="最短，如 30秒" aria-label="最短时长" />
                  <input v-model="draft.durationMax" class="ae-input" placeholder="最长，如 90秒" aria-label="最长时长" />
                </div>
              </div>
            </div>

            <div class="ae-field">
              <label>主视频</label>
              <button
                v-if="draft.mains.length === 0"
                type="button"
                class="ae-drop-square"
                :data-drag="dragMain"
                @click="openLocalPicker('main')"
                @dragover.prevent="dragMain = true"
                @dragleave="dragMain = false"
                @drop.prevent="onMainDrop"
              >
                <span class="ae-drop-title">+ 添加主视频</span>
                <span class="ae-muted">支持拖入多个原始视频。只在当前页面预览，不会上传。</span>
              </button>
              <button
                v-else
                type="button"
                class="ae-btn-ghost"
                :data-drag="dragMain"
                @click="openLocalPicker('main')"
                @dragover.prevent="dragMain = true"
                @dragleave="dragMain = false"
                @drop.prevent="onMainDrop"
              >+ 添加视频</button>
              <button v-if="project && !draft.mains.length" type="button" class="ae-btn-text" @click="addLibraryItem(project.id === 'dingma' ? 'main-dingma' : 'main-breakfast')">使用{{ project.name }}测试素材</button>
              <p v-if="step1Error.mains" class="ae-error">{{ step1Error.mains }}</p>
              <p v-if="fileError" class="ae-error">{{ fileError }}</p>
            </div>

            <div class="ae-inline">
              <button
                v-for="item in MATERIAL_GROUPS.filter((entry) => entry.id !== 'main')"
                :key="item.id"
                type="button"
                class="ae-btn-text"
                @click="askSource(item.id)"
              >+ {{ item.addLabel }}</button>
            </div>

            <div v-if="sourceAsk" class="ae-source-ask">
              <p>添加{{ groupLabel(sourceAsk) }}</p>
              <div class="ae-inline">
                <button type="button" class="ae-btn-ghost" @click="openLocalPicker(sourceAsk)">从本地选择</button>
                <button type="button" class="ae-btn-ghost" @click="openLibrary(sourceAsk)">从项目素材库选择</button>
                <button type="button" class="ae-btn-text" @click="sourceAsk = null">取消</button>
              </div>
            </div>

            <div v-if="libraryGroup" class="ae-stack">
              <p class="ae-section-title">{{ groupLabel(libraryGroup) }} · 项目素材库</p>
              <button
                v-for="item in libraryItems"
                :key="item.id"
                type="button"
                class="ae-choice"
                :aria-pressed="draft[listKey(libraryGroup)].includes(item.id)"
                @click="addLibraryItem(item.id)"
              >
                <span class="ae-card-title">{{ item.name }}</span>
                <span class="ae-muted">{{ item.durationLabel }} · {{ item.ratio }}</span>
              </button>
              <p v-if="libraryItems.length === 0" class="ae-muted">这个分类还没有项目素材。</p>
              <button type="button" class="ae-btn-ghost" @click="libraryGroup = null">选好了</button>
            </div>
          </div>

          <aside class="ae-pick-preview" aria-label="素材预览">
            <p class="ae-section-title">素材预览</p>
            <p v-if="!previewItem" class="ae-muted">还没有选择。选好后会在这里播放画面。</p>
            <div v-else class="ae-pick-stage">
              <video
                v-if="previewItem === 'main-dingma'"
                :poster="dingmaPoster"
                :src="dingmaVideoSrc"
                controls
                playsinline
              />
              <video
                v-else-if="previewOf(previewItem) && mediaOf(previewItem)?.group !== 'cover' && mediaOf(previewItem)?.group !== 'brand' && mediaOf(previewItem)?.group !== 'music' && mediaOf(previewItem)?.group !== 'script'"
                :key="previewItem"
                :src="previewOf(previewItem)"
                controls
                playsinline
              />
              <img v-else-if="previewOf(previewItem) && (mediaOf(previewItem)?.group === 'cover' || mediaOf(previewItem)?.group === 'brand')" :src="previewOf(previewItem)" alt="" />
              <audio v-else-if="previewOf(previewItem) && mediaOf(previewItem)?.group === 'music'" :src="previewOf(previewItem)" controls />
              <span v-else>{{ sceneLabel(mediaOf(previewItem)) }}</span>
            </div>
            <div v-if="previewItem" class="ae-pick-meta">
              <p v-if="mediaOf(previewItem)?.source === 'local' && !previewOf(previewItem) && mediaOf(previewItem)?.group !== 'script'" class="ae-muted">已保留文件名，重新选择文件即可预览。</p>
              <p class="ae-muted">{{ groupLabel(mediaOf(previewItem)?.group || 'main') }} · {{ mediaOf(previewItem)?.durationLabel }} · {{ mediaOf(previewItem)?.ratio }}{{ mediaOf(previewItem)?.sizeLabel ? ` · ${mediaOf(previewItem)?.sizeLabel}` : '' }}</p>
            </div>
            <div v-if="selectedIds.length > 0" class="ae-stack">
              <p class="ae-section-title">已选素材</p>
              <div v-for="id in selectedIds" :key="id" class="ae-media-row">
                <button type="button" class="ae-pick-thumb" @click="previewId = id">
                  <video v-if="previewOf(id) && ['main', 'broll', 'ref'].includes(mediaOf(id)?.group || '')" :src="previewOf(id)" muted playsinline />
                  <img v-else-if="previewOf(id) && (mediaOf(id)?.group === 'cover' || mediaOf(id)?.group === 'brand')" :src="previewOf(id)" alt="" />
                  <span v-else>{{ sceneLabel(mediaOf(id)) }}</span>
                </button>
                <div style="min-width: 0; flex: 1">
                  <p class="ae-card-title">{{ mediaOf(id)?.name || '本机素材' }}</p>
                  <p class="ae-muted">{{ groupLabel(mediaOf(id)?.group || 'main') }}</p>
                </div>
                <button type="button" class="ae-btn-text" @click="removeMedia(id)">移除</button>
              </div>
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
        <p class="ae-muted">节奏、风格和包装由剪辑判断。第一步已加参考视频时，按参考来。</p>
        <div class="ae-field">
          <label for="ae-audience">这条视频是给谁看的？</label>
          <input id="ae-audience" v-model="draft.audience" class="ae-input" />
          <p class="ae-muted">{{ project ? `已从${project.name}项目自动读取，可以修改。` : '选择项目后会自动带出受众。' }}</p>
          <p v-if="step2Error.audience" class="ae-error">{{ step2Error.audience }}</p>
        </div>
        <div class="ae-field">
          <label>你希望观众看完以后做什么？</label>
          <div class="ae-inline">
            <button v-if="project?.goal && !GOAL_OPTIONS.includes(project.goal)" type="button" class="ae-chip" :aria-pressed="draft.goal === project.goal" @click="draft.goal = project.goal">沿用项目 · {{ project.goal }}</button>
            <button
              v-for="item in GOAL_OPTIONS"
              :key="item"
              type="button"
              class="ae-chip"
              :aria-pressed="draft.goal === item"
              @click="draft.goal = item"
            >{{ item }}</button>
          </div>
          <p v-if="step2Error.goal" class="ae-error">{{ step2Error.goal }}</p>
        </div>
        <div class="ae-field">
          <label for="ae-notes">有什么必须保留或避开的？</label>
          <p class="ae-muted">默认不改变原意 · 项目要求 {{ draft.taboo || '无额外禁忌' }}</p>
          <textarea id="ae-notes" v-model="draft.notes" class="ae-area" placeholder="内容边界、隐私、用词、画面或音乐上有没有禁忌。指定标题也可以写在这里。" />
          <div class="ae-inline">
            <button
              v-for="item in NOTE_TAGS.filter(tag => tag !== '不改变原意')"
              :key="item"
              type="button"
              class="ae-chip"
              :aria-pressed="draft.noteTags.includes(item)"
              @click="toggleNoteTag(item)"
            >{{ item }}</button>
          </div>
          <label v-if="draft.noteTags.includes('保留指定原话')">指定原话<input v-model="draft.keepQuote" class="ae-input" placeholder="写下希望保留的句子"></label>
          <label v-if="draft.noteTags.includes('隐藏人物隐私')">隐私范围<input v-model="draft.privateInfo" class="ae-input" placeholder="如姓名、地址、订单号"></label>
          <div v-if="draft.refs.length" class="ae-inline">主要参考
            <label v-for="focus in ['节奏', '构图', '字幕', '声音']" :key="focus"><input v-model="draft.referenceFocus" type="checkbox" :value="focus">{{ focus }}</label>
          </div>
        </div>
        <p class="ae-muted">本轮使用项目测试数据演示。所选视频只供本机预览，不上传、不分析、不扣费。</p>
      </template>
    </div>
    <template #footer>
      <div class="ae-app ae-inline" style="justify-content: flex-end">
        <button v-if="step === 1 && mode === 'create'" type="button" class="ae-btn-text" @click="saveDraftOnly">保存草稿</button>
        <button v-if="step === 2" type="button" class="ae-btn-ghost" @click="step = 1">上一步</button>
        <button v-if="step === 1" type="button" class="ae-btn-text" @click="requestClose">取消</button>
        <button v-if="step === 1" type="button" class="ae-btn" @click="goNext">下一步</button>
        <template v-else>
          <button type="button" class="ae-btn" :disabled="submitting" @click="submit('director')">{{ mode === 'settings' ? '保存设置' : '先看剪辑方案' }}</button>
          <button v-if="mode !== 'settings'" type="button" class="ae-btn-ghost" :disabled="submitting" @click="submit('one_click')">一键剪辑</button>
        </template>
      </div>
    </template>
  </el-dialog>
</template>
