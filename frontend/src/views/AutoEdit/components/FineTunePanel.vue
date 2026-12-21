<script setup lang="ts">
import { computed, ref } from 'vue'
import {
  BEAUTY_OPTIONS,
  FX_COLORS,
  FX_POSITIONS,
  MOTION_IN,
  MOTION_OUT,
  MUSIC_OPTIONS,
  SFX_OPTIONS,
} from '../model/library'
import { buildTimeline, clipAt } from '../model/timeline'
import { redoEdit, setBeauty, undoEdit, updateAudio, updateSegment } from '../model/store'
import type { KeywordFx, Segment, Task } from '../model/types'

const props = defineProps<{
  task: Task
  playheadMs: number
}>()

const selectedKeywordId = ref<string | null>(null)
const clips = computed(() => buildTimeline(props.task))
const active = computed(() => clipAt(clips.value, props.playheadMs))
const segment = computed(() => active.value?.segment ?? props.task.segments[0] ?? null)
const keyword = computed(() => segment.value?.keywords.find((item) => item.id === selectedKeywordId.value) ?? segment.value?.keywords[0] ?? null)

function patchSegment(recipe: (item: Segment) => void) {
  const current = segment.value
  if (!current) return
  updateSegment(props.task, current.id, recipe, true)
}

function patchKeyword(recipe: (item: KeywordFx) => void) {
  const current = keyword.value
  const owner = segment.value
  if (!current || !owner) return
  updateSegment(props.task, owner.id, (item) => {
    const found = item.keywords.find((entry) => entry.id === current.id)
    if (found) recipe(found)
  }, true)
}
</script>

<template>
  <div class="ae-fine">
    <div class="ae-inline">
      <button type="button" class="ae-btn-ghost" :disabled="!task.undo.length" @click="undoEdit(task)">撤销</button>
      <button type="button" class="ae-btn-ghost" :disabled="!task.redo.length" @click="redoEdit(task)">重做</button>
    </div>
    <p class="ae-muted">原话 · {{ segment?.originalText }}</p>
    <label class="ae-field">字幕
      <textarea class="ae-area" :value="segment?.text ?? ''" @input="patchSegment((item) => { item.text = ($event.target as HTMLTextAreaElement).value })" />
    </label>
    <button type="button" class="ae-btn-ghost" @click="patchSegment((item) => { item.text = item.originalText })">恢复原句</button>
    <p class="ae-muted">补镜在重点复核里单独选择。细调会写入交接清单，预览使用固定样片。</p>
    <p class="ae-section-title">人像</p>
    <div class="ae-inline">
      <button v-for="item in BEAUTY_OPTIONS" :key="item.id" type="button" class="ae-btn-ghost" :aria-pressed="task.beauty === item.id" @click="setBeauty(task, item.id)">{{ item.label }}</button>
    </div>
    <p class="ae-section-title">声音</p>
    <label class="ae-field">人声 {{ task.audio.voice.volume }}
      <input class="ae-input" type="range" min="0" max="100" :value="task.audio.voice.volume" @input="updateAudio(task, (audio) => { audio.voice.volume = Number(($event.target as HTMLInputElement).value) })">
    </label>
    <label class="ae-field">配乐
      <select class="ae-input" :value="task.audio.music.name" @change="updateAudio(task, (audio) => { audio.music.name = ($event.target as HTMLSelectElement).value })">
        <option v-for="item in MUSIC_OPTIONS" :key="item">{{ item }}</option>
      </select>
    </label>
    <input class="ae-input" type="range" min="0" max="100" :value="task.audio.music.volume" @input="updateAudio(task, (audio) => { audio.music.volume = Number(($event.target as HTMLInputElement).value) })">
    <label class="ae-field">音效 {{ task.audio.sfx.volume }}
      <input class="ae-input" type="range" min="0" max="100" :value="task.audio.sfx.volume" @input="updateAudio(task, (audio) => { audio.sfx.volume = Number(($event.target as HTMLInputElement).value) })">
    </label>
    <template v-if="keyword">
      <p class="ae-section-title">花字 {{ keyword.text }}</p>
      <div class="ae-inline">
        <button v-for="item in segment?.keywords ?? []" :key="item.id" type="button" class="ae-btn-ghost" :aria-pressed="keyword.id === item.id" @click="selectedKeywordId = item.id">{{ item.text }}</button>
      </div>
      <label class="ae-field">词组<input class="ae-input" :value="keyword.text" @change="patchKeyword((item) => { item.text = ($event.target as HTMLInputElement).value })"></label>
      <div class="ae-inline">
        <button v-for="color in FX_COLORS" :key="color.id" type="button" class="ae-btn-ghost" @click="patchKeyword((item) => { item.color = color.value })">{{ color.label }}</button>
      </div>
      <div class="ae-inline">
        <button v-for="pos in FX_POSITIONS" :key="pos.id" type="button" class="ae-btn-ghost" @click="patchKeyword((item) => { item.position = pos.id })">{{ pos.label }}</button>
      </div>
      <label class="ae-field">入场动效
        <select class="ae-input" :value="keyword.enter" @change="patchKeyword((item) => { item.enter = ($event.target as HTMLSelectElement).value })">
          <option v-for="item in MOTION_IN" :key="item">{{ item }}</option>
        </select>
      </label>
      <label class="ae-field">退场动效
        <select class="ae-input" :value="keyword.exit" @change="patchKeyword((item) => { item.exit = ($event.target as HTMLSelectElement).value })">
          <option v-for="item in MOTION_OUT" :key="item">{{ item }}</option>
        </select>
      </label>
      <label class="ae-field">入场音效
        <select class="ae-input" :value="keyword.enterSfx" @change="patchKeyword((item) => { item.enterSfx = ($event.target as HTMLSelectElement).value })">
          <option v-for="item in SFX_OPTIONS" :key="item">{{ item }}</option>
        </select>
      </label>
      <label class="ae-field">退场音效
        <select class="ae-input" :value="keyword.exitSfx" @change="patchKeyword((item) => { item.exitSfx = ($event.target as HTMLSelectElement).value })">
          <option v-for="item in SFX_OPTIONS" :key="item">{{ item }}</option>
        </select>
      </label>
    </template>

  </div>
</template>
