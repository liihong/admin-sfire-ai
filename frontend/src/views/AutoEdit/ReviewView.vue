<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { onBeforeRouteLeave, useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { AudioLines, ChevronDown, ChevronRight, Headphones, Images, Info, Play, Repeat2, Replace } from 'lucide-vue-next'
import CutPlayer from './components/CutPlayer.vue'
import FineTunePanel from './components/FineTunePanel.vue'
import StoryFrame from './components/StoryFrame.vue'
import {
  DINGMA_CUES,
  DINGMA_PRICE_CUES,
  chapterAtCutTime, chapterDuration, cutOffset,
  chapterByIndex,
  cutDuration,
  cutTimeOf,
  formatSampleClock,
  formatSampleShort,
  keptChapterIndexes,
  sampleStripSrc,
  sourceTimeOf,
} from './model/samplePack'
import { DINGMA_PEAKS } from './model/samplePeaks'
import { reviewIssues } from './model/demoCut'
import { buildTimeline, clipAt, formatClock } from './model/timeline'
import { mediaById, previewUrlOf, rememberLocalMedia } from './model/library'
import { getTask, setPlayhead, setReviewDecision } from './model/store'

const route = useRoute()
const task = computed(() => getTask(String(route.params.taskId ?? '')))
const sample = computed(() => task.value?.sampleId === 'dingma-cut')
const order = computed(() => task.value?.chapterOrder ?? [0, 1, 2, 3, 4])
const excluded = computed(() => task.value?.chapterExcluded ?? [])
const openingChapter = computed(() => task.value?.openingChapter ?? 0)
const duration = computed(() => cutDuration(order.value, excluded.value, openingChapter.value))
const kept = computed(() => keptChapterIndexes(order.value, excluded.value))

const playhead = ref(0)
const wordsRef = ref<HTMLElement | null>(null)
const playing = ref(false)
const muted = ref(false)
const looping = ref(false)
const clean = ref(false)
const fxOnly = ref(false)
const openIssue = ref(0)
const focusCue = ref(-1)
const fineOpen = ref(false)
const clips = computed(() => task.value ? buildTimeline(task.value) : [])
const proposed = ref<Record<string, string>>({})
const available = computed(() => task.value?.draft.brolls.filter(id => !!previewUrlOf(id)) ?? [])
function clipFor(issueId: string) {
  const id = proposed.value[issueId] || task.value?.clipIds?.[issueId]
  if (!id || !previewUrlOf(id)) return null
  return { id, url: previewUrlOf(id)!, name: mediaById(id)?.name ?? '本地视频' }
}
let raf = 0
let lastTs = 0
let loopRange: [number, number] | null = null

const lines = computed(() => clips.value.map(clip => ({
  start: clip.segment.sourceStartMs / 1000, end: (clip.segment.sourceStartMs + clip.segment.durationMs) / 1000,
  text: clip.segment.originalText, caption: clip.segment.text, cut: clip.startMs / 1000,
})))
const issues = computed(() => task.value ? reviewIssues(task.value) : [])
const priceCues = computed(() => {
  const keywords = clips.value.flatMap(clip => clip.keywords)
  return DINGMA_PRICE_CUES.map(cue => ({ ...cue, text: keywords.find(word => word.id === cue.id)?.text ?? cue.text }))
})
const confirmedCount = computed(() => issues.value.filter((issue) => task.value?.reviewDecisions[issue.id]).length)
const sourceNow = computed(() => sourceTimeOf(order.value, excluded.value, openingChapter.value, playhead.value))
const activeLine = computed(() => lines.value.find((line) => sourceNow.value >= line.start && sourceNow.value < line.end) ?? lines.value[0] ?? null)

function persist() {
  const current = task.value
  if (!current) return
  setPlayhead(current, Math.round(playhead.value * 1000), Math.round(duration.value * 1000))
}

function seek(time: number) {
  playhead.value = Math.min(Math.max(0, time), Math.max(0, duration.value - 0.001))
  persist()
}

function tick(now: number) {
  if (!playing.value) return
  const delta = lastTs ? (now - lastTs) / 1000 : 0
  lastTs = now
  const limit = loopRange?.[1] ?? duration.value
  const next = playhead.value + delta
  if (next >= limit - 0.01) {
    if (loopRange) seek(loopRange[0])
    else {
      playing.value = false
      seek(Math.max(0, duration.value - 0.012))
      return
    }
  } else seek(next)
  raf = requestAnimationFrame(tick)
}

function togglePlay() {
  if (playing.value) {
    playing.value = false
    lastTs = 0
    cancelAnimationFrame(raf)
    return
  }
  if (playhead.value >= duration.value - 0.02) seek(0)
  cancelAnimationFrame(raf)
  playing.value = true
  lastTs = 0
  raf = requestAnimationFrame(tick)
}

function toggleLoop() {
  if (looping.value) {
    loopRange = null
    looping.value = false
    fxOnly.value = false
    return
  }
  const index = chapterAtCutTime(order.value, excluded.value, openingChapter.value, playhead.value)
  const start = cutOffset(order.value, excluded.value, openingChapter.value, index)
  loopRange = [start, start + chapterDuration(index, openingChapter.value)]
  looping.value = true
}

function jump(time: number) {
  cancelAnimationFrame(raf)
  focusCue.value = -1
  playing.value = false
  loopRange = null
  looping.value = false
  fxOnly.value = false
  seek(time)
  const hit = issues.value.findIndex((issue) => sourceNow.value >= issue.start && sourceNow.value < issue.end)
  if (hit >= 0) openIssue.value = hit
}

function openReview(index: number) {
  const issue = issues.value[index]
  if (!issue) return
  openIssue.value = index
  focusCue.value = -1
  jump(cutTimeOf(order.value, excluded.value, openingChapter.value, issue.start))
}

function audition(index: number, sound = false) {
  const issue = issues.value[index]
  if (!issue) return
  openIssue.value = index
  fxOnly.value = sound
  muted.value = false
  clean.value = false
  loopRange = [issue.cutStart, issue.cutEnd]
  looping.value = true
  seek(loopRange[0])
  if (!playing.value) togglePlay()
}

function cueTo(index: number) {
  const cue = DINGMA_PRICE_CUES[index]
  if (!cue) return
  focusCue.value = index
  muted.value = false
  clean.value = false
  const start = Math.max(0, cutTimeOf(order.value, excluded.value, openingChapter.value, cue.start) - 0.1)
  loopRange = [start, Math.min(duration.value, cutTimeOf(order.value, excluded.value, openingChapter.value, cue.end) + 0.1)]
  looping.value = true
  seek(start)
  if (!playing.value) togglePlay()
}

function decide(issueId: string, decision: string) {
  const current = task.value
  if (!current) return
  const clip = clipFor(issueId)
  setReviewDecision(current, issueId, decision)
  if (clip && decision.startsWith('使用实拍')) {
    current.clipIds = { ...current.clipIds, [issueId]: clip.id }
  }
  delete proposed.value[issueId]
  if (playing.value) togglePlay()
  if (looping.value) toggleLoop()
}

function propose(issueId: string, url: string, id: string, file?: File) {
  const issue = issues.value.find(item => item.id === issueId)
  if (!issue) return
  const probe = document.createElement('video')
  probe.preload = 'metadata'
  probe.onloadedmetadata = () => {
    if (!Number.isFinite(probe.duration) || probe.duration < issue.end - issue.start || !probe.videoWidth) {
      if (file) URL.revokeObjectURL(url)
      ElMessage.warning('请选择时长足够的实拍视频')
      return
    }
    if (file) rememberLocalMedia({ id, name: file.name, group: 'broll', durationLabel: probe.duration.toFixed(2) + ' 秒', ratio: '本机', scene: 'talk', projects: [] }, url)
    proposed.value[issueId] = id
    audition(issues.value.findIndex(item => item.id === issueId))
  }
  probe.onerror = () => {
    if (file) URL.revokeObjectURL(url)
    ElMessage.error('视频无法播放，请更换素材')
  }
  probe.src = url
}

function pickClip(issueId: string) {
  const input = document.createElement('input')
  input.type = 'file'
  input.accept = 'video/*'
  input.onchange = () => {
    const file = input.files?.[0]
    if (file) propose(issueId, URL.createObjectURL(file), 'clip-' + crypto.randomUUID(), file)
  }
  input.click()
}

function onTrack(event: MouseEvent) {
  const box = (event.currentTarget as HTMLElement).getBoundingClientRect()
  jump(((event.clientX - box.left) / box.width) * duration.value)
}

const strip = computed(() => Array.from({ length: 32 }, (_, index) => sampleStripSrc(sourceTimeOf(order.value, excluded.value, openingChapter.value, duration.value * index / 32))))
const waves = computed(() => Array.from({ length: 380 }, (_, index) => {
  const source = sourceTimeOf(order.value, excluded.value, openingChapter.value, duration.value * index / 380)
  return DINGMA_PEAKS[Math.floor(source / 59.5 * 500)] ?? 8
}))
const overlayIssue = computed(() => {
  if (clean.value) return null
  const issue = issues.value.find(item => sourceNow.value >= item.start && sourceNow.value < item.end)
  if (!issue) return null
  const clip = clipFor(issue.id)
  if (!clip) return null
  return { url: clip.url, offset: sourceNow.value - issue.start }
})
const fxMarks = computed(() => DINGMA_CUES.filter((cue) => kept.value.some((index) => {
  const chapter = chapterByIndex(index, openingChapter.value)
  return cue.start >= chapter.start && cue.start < chapter.end
})).map((cue) => ({
  ...cue,
  left: (cutTimeOf(order.value, excluded.value, openingChapter.value, cue.start) / duration.value) * 100,
  width: Math.max(0.4, ((cue.end - cue.start) / duration.value) * 100),
})))

watch(() => route.query.t, (value) => {
  if (typeof value !== 'string') return
  const seconds = Number(value)
  if (Number.isFinite(seconds)) jump(seconds)
  const target = issues.value.findIndex(item => item.id === route.query.issue)
  if (target >= 0) openIssue.value = target
}, { immediate: true })

function followLine() {
  const root = wordsRef.value
  const selected = root?.querySelector('.ae-spoken.sel') as HTMLElement | null
  if (!root || !selected) return
  if (selected.offsetTop < root.scrollTop || selected.offsetTop + selected.offsetHeight > root.scrollTop + root.clientHeight) {
    root.scrollTop = selected.offsetTop - 90
  }
}

watch(activeLine, followLine, { flush: 'post' })

function onKey(event: KeyboardEvent) {
  if (event.code !== 'Space' || !sample.value || document.querySelector('.el-overlay:not([style*="display: none"])')) return
  const tag = (event.target as HTMLElement | null)?.tagName
  if (tag && ['BUTTON', 'INPUT', 'TEXTAREA', 'SELECT', 'SUMMARY'].includes(tag)) return
  event.preventDefault()
  togglePlay()
}

onMounted(() => {
  window.addEventListener('keydown', onKey)
  if (typeof route.query.t !== 'string') jump((task.value?.playheadMs ?? 0) / 1000)
  followLine()
})

onBeforeUnmount(() => {
  playing.value = false
  cancelAnimationFrame(raf)
  window.removeEventListener('keydown', onKey)
})

onBeforeRouteLeave(() => {
  playing.value = false
})

</script>

<template>
  <div v-if="task && sample" class="ae-review-page">
    <div class="ae-review-top">
      <div class="ae-words">
        <div class="ae-between">
          <h2>口播原话</h2>
          <small>点击定位</small>
        </div>
        <div ref="wordsRef" class="ae-scroll">
          <button
            v-for="line in lines"
            :key="line.start + line.text"
            type="button"
            class="ae-spoken"
            :class="{ sel: activeLine?.start === line.start }"
            @click="jump(line.cut)"
          >
            <small>{{ formatSampleShort(line.cut) }}</small>{{ line.text }}
            <small v-if="line.caption !== line.text" class="ae-tag">字幕已改</small>
          </button>
        </div>
      </div>
      <CutPlayer
        :order="order"
        :excluded="excluded"
        :opening-chapter="openingChapter"
        :playhead="playhead"
        :playing="playing"
        :muted="muted"
        :looping="looping"
        :clean="clean"
        title="初剪预览"
        :fx-only="fxOnly"
        :overlay-src="overlayIssue?.url ?? null"
        :overlay-offset="overlayIssue?.offset ?? 0"
        :badge="overlayIssue ? '实拍试放 · 静音' : (fxOnly ? '只听花字音效' : (clean ? '无字主轨' : '带字预览'))"
        show-mode-switch
        @seek="jump"
        @toggle="togglePlay"
        @skip-start="jump(0)"
        @toggle-loop="toggleLoop"
        @toggle-mute="muted = !muted"
        @change-clean="clean = $event"
      />
      <div class="ae-inspect">
        <div class="ae-between">
          <h2>重点复核</h2>
          <span class="ae-tag warm">{{ confirmedCount }} / {{ issues.length }} 已确认</span>
        </div>
        <p v-if="!issues.length" class="ae-note">没有待复核项，可以从头看一遍。</p>
        <div v-for="(issue, index) in issues" :key="issue.id" class="ae-issue" :class="{ open: openIssue === index }">
          <button type="button" @click="openReview(index)">
            <AudioLines v-if="issue.id === 'price'" :size="18" />
            <Images v-else :size="18" />
            <div>
              <b>{{ issue.title }}</b><br>
              <small>{{ formatSampleClock(issue.cutStart) }} – {{ formatSampleClock(issue.cutEnd) }}</small>
            </div>
            <span class="ae-cut-space" />
            <span v-if="task.reviewDecisions[issue.id]" class="ae-tag green">已选</span>
            <ChevronDown v-if="openIssue === index" :size="15" />
            <ChevronRight v-else :size="15" />
          </button>
          <div v-if="openIssue === index" class="ae-issue-body">
            <p>{{ issue.detail }}</p>
            <template v-if="issue.id === 'price'">
              <div class="ae-cuebox">
                <small class="ae-cue"><b>花字</b><b>入场音</b><b>退场音</b></small>
                <button
                  v-for="(cue, cueIndex) in priceCues"
                  :key="cue.id"
                  type="button"
                  class="ae-cue"
                  :class="{ active: focusCue === cueIndex }"
                  @click="cueTo(cueIndex)"
                >
                  <b>{{ cue.text }}</b>
                  <small>{{ cutTimeOf(order, excluded, openingChapter, cue.inAt).toFixed(2) }} s</small>
                  <small>{{ cutTimeOf(order, excluded, openingChapter, cue.outAt).toFixed(2) }} s</small>
                </button>
              </div>
              <div class="ae-issue-btns">
                <button type="button" class="ae-btn-ghost" @click="audition(index, true)"><Headphones :size="15" />只听音效</button>
                <button type="button" class="ae-btn-ghost" @click="audition(index)">听混音</button>
                <button type="button" class="ae-btn" @click="decide(issue.id, '已试听确认')">确认效果</button>
              </div>
            </template>
            <template v-else>
              <div class="ae-issue-btns">
                <button type="button" class="ae-btn-ghost" @click="audition(index)"><Repeat2 :size="15" />循环看</button>
                <button type="button" class="ae-btn-ghost" @click="decide(issue.id, '保留本人')">留本人</button>
                <button type="button" class="ae-btn" @click="pickClip(issue.id)"><Replace :size="15" />换实拍</button>
              </div>
              <button v-for="id in available" :key="id" class="ae-mini" @click="propose(issue.id, previewUrlOf(id)!, id)">试放已选素材 · {{ mediaById(id)?.name }}</button>
              <template v-if="proposed[issue.id]">
                <p class="ae-muted">正在试放 {{ clipFor(issue.id)?.name }} · 仅覆盖画面，字幕与花字在剪映叠加。</p>
                <button type="button" class="ae-btn-ghost" @click="decide(issue.id, '使用实拍 ' + clipFor(issue.id)?.name)">确认用这段</button>
                <button type="button" class="ae-mini" @click="delete proposed[issue.id]">取消试放</button>
              </template>
              <p v-else-if="task.reviewDecisions[issue.id]?.startsWith('使用实拍') && !clipFor(issue.id)" class="ae-muted">已保留文件名，刷新后请重新选择文件以预览。</p>
            </template>
            <p v-if="task.reviewDecisions[issue.id]" class="ae-note">{{ task.reviewDecisions[issue.id] }}</p>
          </div>
        </div>
        <p class="ae-note"><Info :size="15" />未确认的补镜默认留本人。确认后仅在本标签页试放，刷新后保留文件名。</p>
        <details class="ae-more-block" :open="fineOpen" @toggle="fineOpen = ($event.target as HTMLDetailsElement).open">
          <summary>细调字幕、声音和人像</summary>
          <FineTunePanel v-if="task" :task="task" :playhead-ms="Math.round(playhead * 1000)" />
        </details>
      </div>
    </div>
    <div class="ae-rail">
      <div class="ae-between">
        <h3>审片时间线 <small>{{ duration.toFixed(2) }} 秒</small></h3>
        <div class="ae-inline">
          <span class="ae-tag">点击轨道定位</span>
          <button type="button" class="ae-mini" @click="jump(0); clean = false; togglePlay()"><Play :size="13" />从头看</button>
        </div>
      </div>
      <div class="ae-trackwrap">
        <div class="ae-tracks">
          <span></span>
          <div class="ae-track tick" @click="onTrack">
            <span v-for="mark in 6" :key="mark" :style="{ left: ((mark - 1) * 100 / 6) + '%' }">{{ formatSampleShort((mark - 1) * duration / 6) }}</span>
          </div>
          <span>口播</span>
          <div class="ae-track strip" @click="onTrack">
            <img v-for="(src, index) in strip" :key="index" :src="src" alt="">
          </div>
          <span>补镜</span>
          <div class="ae-track" @click="onTrack">
            <span
              v-for="issue in issues.filter((item) => item.id !== 'price')"
              :key="issue.id"
              :style="{ left: (cutTimeOf(order, excluded, openingChapter, issue.start) / duration) * 100 + '%', width: ((issue.end - issue.start) / duration) * 100 + '%' }"
            >{{ task.reviewDecisions[issue.id] === '保留本人' ? '本人' : issue.id === 'pack' ? '封箱' : '核单' }}</span>
          </div>
          <span>花字 · 音效</span>
          <div class="ae-track fx" @click="onTrack">
            <span v-for="cue in fxMarks" :key="cue.id" :title="cue.text" :style="{ left: cue.left + '%', width: cue.width + '%' }" />
          </div>
          <span>人声</span>
          <div class="ae-track wave" @click="onTrack">
            <i v-for="(peak, bar) in waves" :key="bar" :style="{ height: peak + '%' }" />
          </div>
        </div>
        <div class="ae-pointer" :style="{ left: 'calc(83px + (100% - 83px) * ' + (duration ? playhead / duration : 0) + ')' }" />
      </div>
    </div>
  </div>
  <div v-else-if="task" class="ae-plan-page">
    <StoryFrame :segment="clipAt(clips, playhead * 1000)?.segment ?? null" />
    <div class="ae-plan-side">
      <h2>图文审片 · 测试数据</h2>
      <button v-for="clip in clips" :key="clip.segment.id" class="ae-spoken" :class="{sel: clipAt(clips, playhead * 1000) === clip}" @click="jump(clip.startMs / 1000)">
        <small>{{ formatClock(clip.startMs) }}</small>{{ clip.segment.text }}
      </button>
      <FineTunePanel :task="task" :playhead-ms="Math.round(playhead * 1000)" />
    </div>
  </div>
</template>
