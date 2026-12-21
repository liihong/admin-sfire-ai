<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { onBeforeRouteLeave, useRoute } from 'vue-router'
import StoryFrame from './components/StoryFrame.vue'
import {
  BEAUTY_OPTIONS,
  BROLL_OPTIONS,
  FX_COLORS,
  FX_POSITIONS,
  MOTION_IN,
  MOTION_OUT,
  MUSIC_OPTIONS,
  SFX_OPTIONS,
  brollName,
} from './model/library'
import { buildTimeline, clipAt, formatClock, sfxMarks, timelineDuration } from './model/timeline'
import {
  getTask,
  redoEdit,
  setBeauty,
  setPlayhead,
  undoEdit,
  updateAudio,
  updateSegment,
} from './model/store'
import type { KeywordFx, Segment } from './model/types'

type TrackId = 'fx' | 'caption' | 'broll' | 'voiceover' | 'voice' | 'music' | 'sfx'

const route = useRoute()
const task = computed(() => getTask(String(route.params.taskId ?? '')))
const clips = computed(() => (task.value ? buildTimeline(task.value) : []))
const durationMs = computed(() => timelineDuration(clips.value))
const playhead = computed(() => task.value?.playheadMs ?? 0)
const activeClip = computed(() => clipAt(clips.value, playhead.value))
const marks = computed(() => sfxMarks(clips.value))

const selectedSegmentId = ref<string | null>(null)
const selectedTrack = ref<TrackId | null>(null)
const selectedKeywordId = ref<string | null>(null)
const captionMode = ref<'text' | 'plain'>('text')
const mainOnly = ref(false)
const looping = ref(false)
const playing = ref(false)
const pxPerSec = ref(48)
const pickerOpen = ref(false)
const phoneTab = ref<'script' | 'media' | 'adjust' | 'timeline'>('script')
const mediumDrawer = ref<'left' | 'right' | null>(null)
const phoneLayout = ref(false)
const mediumLayout = ref(false)

function syncLayout() {
  phoneLayout.value = window.innerWidth < 768
  mediumLayout.value = window.innerWidth >= 768 && window.innerWidth < 1100
}
const historyArmed = ref(false)

let raf = 0
let lastTs = 0

const selectedSegment = computed(() => {
  const id = selectedSegmentId.value ?? activeClip.value?.segment.id ?? null
  return task.value?.segments.find((segment) => segment.id === id) ?? null
})

const selectedKeyword = computed(() => {
  const segment = selectedSegment.value
  if (!segment || !selectedKeywordId.value) return null
  return segment.keywords.find((item) => item.id === selectedKeywordId.value) ?? null
})

const showCaption = computed(() => !mainOnly.value && captionMode.value === 'text')
const showFx = computed(() => !mainOnly.value && captionMode.value === 'text')

function seek(ms: number) {
  const current = task.value
  if (!current) return
  setPlayhead(current, ms, durationMs.value)
  const clip = clipAt(clips.value, current.playheadMs)
  if (clip) selectedSegmentId.value = clip.segment.id
}

function selectSegment(segment: Segment, track: TrackId = 'caption') {
  selectedSegmentId.value = segment.id
  selectedTrack.value = track
  selectedKeywordId.value = null
  const clip = clips.value.find((item) => item.segment.id === segment.id)
  if (clip) seek(clip.startMs)
  requestAnimationFrame(() => {
    document.getElementById(`ae-line-${segment.id}`)?.scrollIntoView({ block: 'nearest' })
  })
}

function selectKeyword(segmentId: string, keywordId: string, timeMs: number) {
  selectedSegmentId.value = segmentId
  selectedKeywordId.value = keywordId
  selectedTrack.value = 'fx'
  seek(timeMs)
}

function tick(now: number) {
  const current = task.value
  if (!playing.value || !current) return
  const delta = lastTs ? now - lastTs : 0
  lastTs = now
  let next = current.playheadMs + delta
  const clip = clipAt(clips.value, current.playheadMs)
  if (looping.value && clip) {
    if (next >= clip.endMs) next = clip.startMs
  } else if (next >= durationMs.value) {
    next = durationMs.value
    playing.value = false
  }
  setPlayhead(current, next, durationMs.value)
  const following = clipAt(clips.value, current.playheadMs)
  if (following) selectedSegmentId.value = following.segment.id
  if (playing.value) raf = requestAnimationFrame(tick)
}

function togglePlay() {
  if (playing.value) {
    playing.value = false
    lastTs = 0
    cancelAnimationFrame(raf)
    return
  }
  if (playhead.value >= durationMs.value) seek(0)
  playing.value = true
  lastTs = 0
  raf = requestAnimationFrame(tick)
}

function pause() {
  playing.value = false
  lastTs = 0
  cancelAnimationFrame(raf)
}

function stepSentence(direction: -1 | 1) {
  const index = clips.value.findIndex((clip) => clip.segment.id === (activeClip.value?.segment.id ?? ''))
  const next = clips.value[index + direction]
  if (next) selectSegment(next.segment)
}

function onKey(event: KeyboardEvent) {
  const target = event.target as HTMLElement
  if (target.tagName === 'INPUT' || target.tagName === 'TEXTAREA' || target.tagName === 'SELECT' || target.isContentEditable) return
  if (event.code === 'Space') {
    event.preventDefault()
    togglePlay()
  }
}

function onRuler(event: PointerEvent) {
  const body = event.currentTarget as HTMLElement
  const rect = body.getBoundingClientRect()
  const x = event.clientX - rect.left
  seek(Math.round((x / pxPerSec.value) * 1000))
}

function patchSegment(recipe: (segment: Segment) => void, record: boolean) {
  const current = task.value
  const segment = selectedSegment.value
  if (!current || !segment) return
  updateSegment(current, segment.id, recipe, record)
}

function onSubtitle(event: Event) {
  const value = (event.target as HTMLTextAreaElement).value
  patchSegment((segment) => {
    segment.text = value
  }, !historyArmed.value)
  historyArmed.value = true
}

function restoreLine() {
  patchSegment((segment) => {
    segment.text = segment.originalText
  }, true)
}

function setBroll(id: string | null) {
  patchSegment((segment) => {
    segment.brollId = id
  }, true)
  pickerOpen.value = false
  selectedTrack.value = 'broll'
}

function patchKeyword(recipe: (keyword: KeywordFx) => void) {
  const keywordId = selectedKeywordId.value
  if (!keywordId) return
  patchSegment((segment) => {
    const keyword = segment.keywords.find((item) => item.id === keywordId)
    if (keyword) recipe(keyword)
  }, true)
}

function applyPushIn() {
  patchSegment((segment) => {
    segment.shot = '推近'
  }, true)
}

const missingSfx = computed(() => {
  const keyword = selectedKeyword.value
  if (!keyword) return ''
  if (!keyword.enterSfx || keyword.enterSfx === '无' || !keyword.exitSfx || keyword.exitSfx === '无') {
    return '这个花字还缺进场或退场声音。普通对白不需要音效。'
  }
  return ''
})

watch(() => route.query.t, (value) => {
  if (typeof value !== 'string' || !task.value) return
  const seconds = Number(value)
  if (Number.isFinite(seconds)) seek(Math.round(seconds * 1000))
}, { immediate: true })

watch(playhead, () => {
  const clip = activeClip.value
  if (!clip) return
  requestAnimationFrame(() => {
    document.getElementById(`ae-line-${clip.segment.id}`)?.scrollIntoView({ block: 'nearest' })
  })
})

onMounted(() => {
  syncLayout()
  window.addEventListener('resize', syncLayout)
  window.addEventListener('keydown', onKey)
  if (task.value && !selectedSegmentId.value) {
    const clip = clipAt(clips.value, task.value.playheadMs)
    if (clip) selectedSegmentId.value = clip.segment.id
  }
})

onBeforeUnmount(() => {
  pause()
  window.removeEventListener('keydown', onKey)
  window.removeEventListener('resize', syncLayout)
})

onBeforeRouteLeave(() => {
  pause()
})

const laneWidth = computed(() => Math.max(640, (durationMs.value / 1000) * pxPerSec.value))
</script>

<template>
  <div v-if="task" class="ae-review">
    <aside class="ae-col" :data-show="(phoneLayout && (phoneTab === 'script' || phoneTab === 'media')) || (mediumLayout && mediumDrawer === 'left')">
      <p class="ae-section-title">原话</p>
      <button
        v-for="clip in clips"
        :id="`ae-line-${clip.segment.id}`"
        :key="clip.segment.id"
        type="button"
        class="ae-line"
        :aria-current="activeClip?.segment.id === clip.segment.id ? 'true' : undefined"
        @click="selectSegment(clip.segment, 'caption')"
      >
        <span class="ae-muted">{{ formatClock(clip.startMs) }}</span>
        <span>{{ clip.segment.text }}</span>
      </button>
      <p class="ae-section-title">自摄补镜示例</p>
      <button
        v-for="item in BROLL_OPTIONS"
        :key="item.id"
        type="button"
        class="ae-choice"
        @click="selectedTrack = 'broll'; pickerOpen = true"
      >
        <span class="ae-card-title">{{ item.name }}</span>
        <span class="ae-muted">{{ item.hint }}</span>
      </button>
    </aside>

    <section class="ae-stage-wrap">
      <div class="ae-inline">
        <button type="button" class="ae-btn-ghost" @click="mediumDrawer = mediumDrawer === 'left' ? null : 'left'">台词 / 素材</button>
        <button type="button" class="ae-btn-ghost" @click="mediumDrawer = mediumDrawer === 'right' ? null : 'right'">调整</button>
      </div>
      <div class="ae-stage-frame">
        <StoryFrame
          :segment="activeClip?.segment ?? null"
          :playhead-ms="playhead"
          :clip-start-ms="activeClip?.startMs ?? 0"
          :show-caption="showCaption"
          :show-fx="showFx"
          :main-only="mainOnly"
          :keywords="activeClip?.keywords ?? []"
        />
      </div>
      <p class="ae-muted">{{ formatClock(playhead) }} / {{ formatClock(durationMs) }} · 示例画面，没有真实播放</p>
      <div class="ae-inline">
        <button type="button" class="ae-btn" @click="togglePlay">{{ playing ? '暂停' : '播放' }}</button>
        <button type="button" class="ae-btn-ghost" @click="stepSentence(-1)">前一句</button>
        <button type="button" class="ae-btn-ghost" @click="stepSentence(1)">后一句</button>
        <button type="button" class="ae-btn-ghost" :aria-pressed="looping" @click="looping = !looping">循环本段</button>
      </div>
      <div class="ae-inline">
        <button type="button" class="ae-btn-ghost" :aria-pressed="captionMode === 'text'" @click="captionMode = 'text'">带字</button>
        <button type="button" class="ae-btn-ghost" :aria-pressed="captionMode === 'plain'" @click="captionMode = 'plain'">无字</button>
        <button type="button" class="ae-btn-ghost" :aria-pressed="mainOnly" @click="mainOnly = !mainOnly">只看主轨</button>
      </div>
    </section>

    <aside class="ae-col ae-col-right" :data-show="(phoneLayout && phoneTab === 'adjust') || (mediumLayout && mediumDrawer === 'right')">
      <p class="ae-section-title">当前片段</p>
      <p v-if="selectedSegment">{{ selectedSegment.text }}</p>
      <p class="ae-muted">镜头 {{ selectedSegment?.shot }} · 补镜 {{ brollName(selectedSegment?.brollId ?? null) }}</p>

      <template v-if="selectedTrack === 'broll' || pickerOpen">
        <p class="ae-section-title">补镜</p>
        <p class="ae-muted">{{ selectedSegment?.brollHint }}</p>
        <button v-for="item in BROLL_OPTIONS" :key="item.id" type="button" class="ae-choice" @click="setBroll(item.id)">
          <span class="ae-card-title">{{ item.name }}</span>
          <span class="ae-muted">{{ item.hint }}</span>
        </button>
        <button type="button" class="ae-btn-ghost" @click="setBroll(null)">移除补镜，露出本人</button>
      </template>

      <template v-else-if="selectedTrack === 'fx' && selectedKeyword">
        <p class="ae-section-title">花字 {{ selectedKeyword.text }}</p>
        <label class="ae-field">词组<input class="ae-input" :value="selectedKeyword.text" @change="patchKeyword((keyword) => { keyword.text = ($event.target as HTMLInputElement).value })" /></label>
        <div class="ae-inline">
          <button v-for="color in FX_COLORS" :key="color.id" type="button" class="ae-btn-ghost" @click="patchKeyword((keyword) => { keyword.color = color.value })">{{ color.label }}</button>
        </div>
        <div class="ae-inline">
          <button v-for="pos in FX_POSITIONS" :key="pos.id" type="button" class="ae-btn-ghost" @click="patchKeyword((keyword) => { keyword.position = pos.id })">{{ pos.label }}</button>
        </div>
        <label class="ae-field">入场动效
          <select class="ae-input" :value="selectedKeyword.enter" @change="patchKeyword((keyword) => { keyword.enter = ($event.target as HTMLSelectElement).value })">
            <option v-for="item in MOTION_IN" :key="item">{{ item }}</option>
          </select>
        </label>
        <label class="ae-field">退场动效
          <select class="ae-input" :value="selectedKeyword.exit" @change="patchKeyword((keyword) => { keyword.exit = ($event.target as HTMLSelectElement).value })">
            <option v-for="item in MOTION_OUT" :key="item">{{ item }}</option>
          </select>
        </label>
        <label class="ae-field">入场音效
          <select class="ae-input" :value="selectedKeyword.enterSfx" @change="patchKeyword((keyword) => { keyword.enterSfx = ($event.target as HTMLSelectElement).value })">
            <option v-for="item in SFX_OPTIONS" :key="item">{{ item }}</option>
          </select>
        </label>
        <label class="ae-field">退场音效
          <select class="ae-input" :value="selectedKeyword.exitSfx" @change="patchKeyword((keyword) => { keyword.exitSfx = ($event.target as HTMLSelectElement).value })">
            <option v-for="item in SFX_OPTIONS" :key="item">{{ item }}</option>
          </select>
        </label>
        <p v-if="missingSfx" class="ae-error">{{ missingSfx }}</p>
        <p class="ae-muted">这里只改演示标记，不会合成声音。</p>
      </template>

      <template v-else-if="selectedTrack === 'voice' || selectedTrack === 'music' || selectedTrack === 'sfx'">
        <p class="ae-section-title">声音</p>
        <template v-if="selectedTrack === 'voice'">
          <label class="ae-field">人声 {{ task.audio.voice.name }}
            <input class="ae-input" type="range" min="0" max="100" :value="task.audio.voice.volume" @input="updateAudio(task, (audio) => { audio.voice.volume = Number(($event.target as HTMLInputElement).value) })" />
          </label>
          <button type="button" class="ae-btn-ghost" @click="updateAudio(task, (audio) => { audio.voice.muted = !audio.voice.muted })">{{ task.audio.voice.muted ? '取消静音' : '静音' }}</button>
        </template>
        <template v-else-if="selectedTrack === 'music'">
          <label class="ae-field">曲目
            <select class="ae-input" :value="task.audio.music.name" @change="updateAudio(task, (audio) => { audio.music.name = ($event.target as HTMLSelectElement).value })">
              <option v-for="item in MUSIC_OPTIONS" :key="item">{{ item }}</option>
            </select>
          </label>
          <input class="ae-input" type="range" min="0" max="100" :value="task.audio.music.volume" @input="updateAudio(task, (audio) => { audio.music.volume = Number(($event.target as HTMLInputElement).value) })" />
          <button type="button" class="ae-btn-ghost" @click="updateAudio(task, (audio) => { audio.music.muted = !audio.music.muted })">{{ task.audio.music.muted ? '取消静音' : '静音' }}</button>
        </template>
        <template v-else>
          <p>音效轨：{{ task.audio.sfx.name }}</p>
          <input class="ae-input" type="range" min="0" max="100" :value="task.audio.sfx.volume" @input="updateAudio(task, (audio) => { audio.sfx.volume = Number(($event.target as HTMLInputElement).value) })" />
          <button type="button" class="ae-btn-ghost" @click="updateAudio(task, (audio) => { audio.sfx.muted = !audio.sfx.muted })">{{ task.audio.sfx.muted ? '取消静音' : '静音' }}</button>
        </template>
        <p class="ae-muted">只改模拟参数，不调用音频服务。</p>
      </template>

      <template v-else-if="selectedTrack === 'voiceover'">
        <p class="ae-section-title">口播主轨</p>
        <div class="ae-inline">
          <button v-for="item in BEAUTY_OPTIONS" :key="item.id" type="button" class="ae-btn-ghost" :aria-pressed="task.beauty === item.id" @click="setBeauty(task, item.id)">{{ item.label }}</button>
        </div>
        <p class="ae-muted">仅演示参数，未处理人像。五官和真实肤质都还在。</p>
      </template>

      <template v-else>
        <p class="ae-section-title">字幕</p>
        <textarea class="ae-area" :value="selectedSegment?.text ?? ''" @input="onSubtitle" @blur="historyArmed = false" />
        <button type="button" class="ae-btn-ghost" @click="restoreLine">恢复原句</button>
        <button type="button" class="ae-btn-ghost" @click="pickerOpen = true; selectedTrack = 'broll'">添加补镜</button>
        <p class="ae-muted">普通对白无需音效。</p>
        <label class="ae-field">修改意见
          <textarea class="ae-area" :value="selectedSegment?.note ?? ''" @input="patchSegment((segment) => { segment.note = ($event.target as HTMLTextAreaElement).value }, false)" />
        </label>
        <p class="ae-muted">作用范围：当前句。自由文本只保存备注，不会假装理解。</p>
        <button type="button" class="ae-btn-ghost" @click="applyPushIn">把这一句推近一点</button>
        <p v-if="selectedSegment?.shot === '推近'" class="ae-muted">建议摘要：这一句的镜头已标成推近。</p>
      </template>
    </aside>

    <div class="ae-tabs">
      <button type="button" class="ae-btn-ghost" :aria-pressed="phoneTab === 'script'" @click="phoneTab = 'script'">台词</button>
      <button type="button" class="ae-btn-ghost" :aria-pressed="phoneTab === 'media'" @click="phoneTab = 'media'">素材</button>
      <button type="button" class="ae-btn-ghost" :aria-pressed="phoneTab === 'adjust'" @click="phoneTab = 'adjust'">调整</button>
      <button type="button" class="ae-btn-ghost" :aria-pressed="phoneTab === 'timeline'" @click="phoneTab = 'timeline'">时间线</button>
    </div>

    <footer class="ae-timeline" :data-show="phoneTab === 'timeline'">
      <div class="ae-tl-tools">
        <button type="button" class="ae-btn-ghost" @click="pxPerSec = Math.max(24, pxPerSec - 12)">缩小</button>
        <button type="button" class="ae-btn-ghost" @click="pxPerSec = Math.min(120, pxPerSec + 12)">放大</button>
        <button type="button" class="ae-btn-ghost" :disabled="!task.undo.length" @click="undoEdit(task)">撤销</button>
        <button type="button" class="ae-btn-ghost" :disabled="!task.redo.length" @click="redoEdit(task)">重做</button>
      </div>
      <div class="ae-tl-scroll">
        <div class="ae-tl-inner" :style="{ width: 92 + laneWidth + 'px' }">
          <div class="ae-playhead" :style="{ left: 92 + (playhead / 1000) * pxPerSec + 'px' }" />
          <div class="ae-lane">
            <div class="ae-lane-name">时间</div>
            <div class="ae-lane-body ae-ruler" :style="{ width: laneWidth + 'px' }" @pointerdown="onRuler" />
          </div>
          <div class="ae-lane">
            <div class="ae-lane-name">动态花字</div>
            <div class="ae-lane-body" :style="{ width: laneWidth + 'px' }">
              <button
                v-for="keyword in clips.flatMap((clip) => clip.keywords)"
                :key="keyword.id"
                type="button"
                class="ae-block"
                :data-on="selectedKeywordId === keyword.id"
                :style="{ left: (keyword.startMs / 1000) * pxPerSec + 'px', width: Math.max(28, ((keyword.endMs - keyword.startMs) / 1000) * pxPerSec) + 'px' }"
                @click="selectKeyword(keyword.segmentId, keyword.id, keyword.startMs)"
              >{{ keyword.text }}</button>
            </div>
          </div>
          <div class="ae-lane">
            <div class="ae-lane-name">对白字幕</div>
            <div class="ae-lane-body" :style="{ width: laneWidth + 'px' }">
              <button
                v-for="clip in clips"
                :key="clip.segment.id"
                type="button"
                class="ae-block"
                :data-on="selectedSegmentId === clip.segment.id && selectedTrack === 'caption'"
                :style="{ left: (clip.startMs / 1000) * pxPerSec + 'px', width: Math.max(24, ((clip.endMs - clip.startMs) / 1000) * pxPerSec) + 'px' }"
                @click="selectSegment(clip.segment, 'caption')"
              >{{ clip.segment.text }}</button>
            </div>
          </div>
          <div class="ae-lane">
            <div class="ae-lane-name">自摄补镜</div>
            <div class="ae-lane-body" :style="{ width: laneWidth + 'px' }">
              <button
                v-for="clip in clips.filter((item) => item.segment.brollId)"
                :key="clip.segment.id"
                type="button"
                class="ae-block"
                :data-on="selectedSegmentId === clip.segment.id && selectedTrack === 'broll'"
                :style="{ left: (clip.startMs / 1000) * pxPerSec + 'px', width: Math.max(24, ((clip.endMs - clip.startMs) / 1000) * pxPerSec) + 'px' }"
                @click="selectSegment(clip.segment, 'broll')"
              >{{ brollName(clip.segment.brollId) }}</button>
            </div>
          </div>
          <div class="ae-lane">
            <div class="ae-lane-name">口播主轨</div>
            <div class="ae-lane-body" :style="{ width: laneWidth + 'px' }" @click="selectedTrack = 'voiceover'">
              <button
                v-for="clip in clips"
                :key="clip.segment.id"
                type="button"
                class="ae-block"
                :style="{ left: (clip.startMs / 1000) * pxPerSec + 'px', width: Math.max(24, ((clip.endMs - clip.startMs) / 1000) * pxPerSec) + 'px' }"
                @click.stop="selectSegment(clip.segment, 'voiceover')"
              >{{ clip.segment.shot }}</button>
            </div>
          </div>
          <div class="ae-lane" :data-muted="task.audio.voice.muted">
            <div class="ae-lane-name">人声</div>
            <div class="ae-lane-body" :style="{ width: laneWidth + 'px' }">
              <button type="button" class="ae-block" :style="{ left: '0px', width: laneWidth + 'px' }" @click="selectedTrack = 'voice'">{{ task.audio.voice.muted ? '已静音' : task.audio.voice.name }}</button>
            </div>
          </div>
          <div class="ae-lane" :data-muted="task.audio.music.muted">
            <div class="ae-lane-name">背景音乐</div>
            <div class="ae-lane-body" :style="{ width: laneWidth + 'px' }">
              <button type="button" class="ae-block" :style="{ left: '0px', width: laneWidth + 'px' }" @click="selectedTrack = 'music'">{{ task.audio.music.muted ? '已静音' : task.audio.music.name }}</button>
            </div>
          </div>
          <div class="ae-lane" :data-muted="task.audio.sfx.muted">
            <div class="ae-lane-name">音效</div>
            <div class="ae-lane-body" :style="{ width: laneWidth + 'px' }">
              <button
                v-for="mark in marks"
                :key="mark.id"
                type="button"
                class="ae-mark"
                :data-missing="mark.missing"
                :title="mark.kind === 'enter' ? '入场 ' + mark.name : '退场 ' + mark.name"
                :style="{ left: (mark.timeMs / 1000) * pxPerSec + 'px' }"
                @click="selectKeyword(mark.segmentId, mark.keywordId, mark.timeMs); selectedTrack = 'sfx'"
              />
            </div>
          </div>
        </div>
      </div>
    </footer>
  </div>
</template>
