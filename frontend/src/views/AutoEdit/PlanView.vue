<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { AudioLines, Circle, CircleCheck, Play, RotateCcw, Sparkles, ArrowDown, ArrowUp } from 'lucide-vue-next'
import CutPlayer from './components/CutPlayer.vue'
import StoryFrame from './components/StoryFrame.vue'
import { DINGMA_PLAN_TEXT, parsePlanBackfill } from './model/planBackfill'
import { chapterByIndex, chapterAtCutTime, chapterDuration, cutDuration, cutOffset, formatSampleShort, keptChapterIndexes } from './model/samplePack'
import { applyPlanBackfill, chooseSampleOpening, getTask, moveSampleChapter, resetSamplePlan, toggleSampleChapter, setOpening, toggleKeep, movePlan, savePlanFeedback } from './model/store'

const route = useRoute()
const task = computed(() => getTask(String(route.params.taskId ?? '')))
const sample = computed(() => task.value?.sampleId === 'dingma-cut')
const rawText = ref(task.value?.planBackfill?.raw || DINGMA_PLAN_TEXT)
const backfillError = ref('')
const feedback = ref(task.value?.planFeedback ?? '')
const playhead = ref(0)
const playing = ref(false)
const muted = ref(false)
const looping = ref(false)
const preview = ref<number | null>(null)
let raf = 0
let lastTs = 0
let until: number | null = null
const order = computed(() => task.value?.chapterOrder ?? [])
const excluded = computed(() => task.value?.chapterExcluded ?? [])
const openingChapter = computed(() => task.value?.openingChapter ?? 0)
const duration = computed(() => cutDuration(order.value, excluded.value, openingChapter.value))
const kept = computed(() => keptChapterIndexes(order.value, excluded.value))
const focus = computed(() => chapterAtCutTime(order.value, excluded.value, openingChapter.value, playhead.value))
const options = [
  { chapter: 0, name: 'A　订单反差', text: '越问的人，其实越不买，\n买的人直接转账。', source: '07:14.8' },
  { chapter: 2, name: 'B　加价对比', text: '加个20，加个30，\n她们直接加100。', source: '00:47.6' },
]
const why = computed(() => (
  openingChapter.value === 0
    ? '接「你看我的订单都是」，马上举例。保留“我的”，让观众知道这是她的经验。'
    : '数字容易引起注意。紧接路费和挑款成本，交代她为什么这样定价。'
))

function pause() {
  playing.value = false
  cancelAnimationFrame(raf)
  lastTs = 0
}

function reset(time = 0) {
  pause()
  preview.value = null
  looping.value = false
  until = null
  playhead.value = time
}

function tick(now: number) {
  if (!playing.value) return
  const next = playhead.value + (lastTs ? (now - lastTs) / 1000 : 0)
  lastTs = now
  const start = cutOffset(order.value, excluded.value, openingChapter.value, focus.value)
  const end = until ?? (looping.value ? start + chapterDuration(focus.value, openingChapter.value) : duration.value)
  if (next >= end) {
    if (preview.value !== null) return reset()
    if (!looping.value) return reset(end - 0.001)
    playhead.value = start
  } else playhead.value = next
  raf = requestAnimationFrame(tick)
}

function togglePlay() {
  if (playing.value) return pause()
  if (playhead.value >= duration.value - 0.02) playhead.value = 0
  playing.value = true
  raf = requestAnimationFrame(tick)
}

function hear(index: number) {
  reset(cutOffset(order.value, excluded.value, openingChapter.value, index))
  until = playhead.value + chapterDuration(index, openingChapter.value)
  togglePlay()
}

function listenOpening(index: number) {
  reset()
  preview.value = index
  muted.value = false
  until = index === 2 ? 5.394 : 7.182
  togglePlay()
}

function submitBackfill() {
  if (!task.value) return
  backfillError.value = ''
  try {
    applyPlanBackfill(task.value, { ...parsePlanBackfill(rawText.value), raw: rawText.value })
    ElMessage.success('已保存到本机，样片顺序保持不变')
  } catch (error) {
    backfillError.value = error instanceof Error ? error.message : '回填内容无法识别'
  }
}

watch(() => [order.value.join(), excluded.value.join()], () => reset())
onBeforeUnmount(pause)
</script>

<template>
  <div v-if="task && sample" class="ae-plan-page">
    <CutPlayer
      :order="preview === null ? order : [preview]"
      :excluded="preview === null ? excluded : []"
      :opening-chapter="preview ?? openingChapter"
      :playhead="playhead"
      :playing="playing"
      :muted="muted"
      :looping="looping"
      title="方案预演"
      tag="轻美颜样片 · 9:16"
      :badge="preview === null ? ('已选 ' + (openingChapter === 0 ? 'A' : 'B')) : ('试听 ' + (preview === 0 ? 'A' : 'B') + ' · 未更改方案')"
      @seek="reset"
      @toggle="togglePlay"
      @skip-start="reset()"
      @toggle-loop="if (preview !== null) reset(); until = null; looping = !looping"
      @toggle-mute="muted = !muted"
    />
    <div class="ae-plan-side">
      <div>
        <p class="ae-overline"><Sparkles :size="16" /> 导演建议</p>
        <h1>从一笔订单，讲到做生意的分寸</h1>
        <p class="ae-intro">给{{ task.draft.audience }}看 · {{ task.draft.goal }}</p>
        <p v-if="task.draft.notes || task.draft.noteTags.length" class="ae-note">{{ [...task.draft.noteTags, task.draft.notes].filter(Boolean).join(' · ') }}</p>
      </div>
      <div>
        <div class="ae-between">
          <h2>哪一句放在最前面？</h2>
          <small>点原话选用 · 试听不会改变选择</small>
        </div>
        <div class="ae-pair">
          <div v-for="option in options" :key="option.chapter" class="ae-candidate" :class="{ chosen: openingChapter === option.chapter }">
            <button type="button" class="ae-choose" :aria-pressed="openingChapter === option.chapter" @click="reset(); chooseSampleOpening(task, option.chapter)">
              <span class="ae-between">
                <b>{{ option.name }} <span v-if="!option.chapter" class="ae-tag warm">推荐</span></b>
                <CircleCheck v-if="openingChapter === option.chapter" :size="17" /><Circle v-else :size="17" />
              </span>
              <p>{{ option.text }}</p>
            </button>
            <div class="ae-between">
              <button type="button" class="ae-listen" @click="listenOpening(option.chapter)"><Play :size="13" />试听开头</button>
              <small>原片 {{ option.source }}</small>
            </div>
          </div>
        </div>
        <p class="ae-note"><AudioLines :size="16" /> {{ why }}</p>
      </div>
      <div>
        <div class="ae-between">
          <h2>成片顺序 <small>· {{ kept.length }} 段 / {{ duration.toFixed(2) }} 秒</small></h2>
          <button type="button" class="ae-mini" @click="resetSamplePlan(task); reset()"><RotateCcw :size="14" />恢复推荐</button>
        </div>
        <div
          v-for="(index, orderIndex) in order"
          :key="index"
          class="ae-chapter"
          :class="{ sel: focus === index, off: excluded.includes(index) }"
        >
          <button type="button" :disabled="excluded.includes(index)" @click="hear(index)">
            <img :src="chapterByIndex(index, openingChapter).thumb" alt="">
            <div>
              <b>{{ chapterByIndex(index, openingChapter).title }}</b>
              <small>{{ excluded.includes(index) ? '已略过' : formatSampleShort(cutOffset(order, excluded, openingChapter, index)) }} · 原片 {{ chapterByIndex(index, openingChapter).sourceLabel }}</small>
              <p>{{ chapterByIndex(index, openingChapter).note }}</p>
            </div>
          </button>
          <div class="ae-chapter-ops">
            <span v-if="orderIndex === 0" class="ae-tag warm">开头</span>
            <template v-else>
              <button type="button" title="上移" :disabled="orderIndex <= 1" @click="moveSampleChapter(task, orderIndex, -1)"><ArrowUp :size="15" /></button>
              <button type="button" title="下移" :disabled="orderIndex === order.length - 1" @click="moveSampleChapter(task, orderIndex, 1)"><ArrowDown :size="15" /></button>
              <button type="button" @click="toggleSampleChapter(task, index)">{{ excluded.includes(index) ? '恢复' : '去掉' }}</button>
            </template>
          </div>
        </div>
      </div>
      <p v-if="excluded.length" class="ae-note">已略过 {{ excluded.map(i => chapterByIndex(i, openingChapter).title).join('、') }}。请复核段落衔接与标题依据。</p>
      <details class="ae-more-block" :open="!!task.planFeedback">
        <summary>给剪辑师的修改意见{{ task.planFeedback ? ' · 已记录' : '' }}</summary>
        <textarea v-model="feedback" class="ae-area" rows="2" placeholder="例如，开头保留停顿，配乐再轻一点" @input="savePlanFeedback(task, ($event.target as HTMLTextAreaElement).value)" />
        <p class="ae-muted">自动写入交接清单，测试样片不会重新渲染。</p>
      </details>
      <details class="ae-more-block">
        <summary>回填、限定和缺失素材</summary>
        <p class="ae-muted">回填方案和样片剪法分开保存，不会改写上面的成片顺序。</p>
        <textarea v-model="rawText" class="ae-area ae-plan-backfill" rows="6" />
        <p v-if="backfillError" class="ae-error">{{ backfillError }}</p>
        <button type="button" class="ae-btn-ghost" @click="submitBackfill">保存回填记录</button>
        <p v-if="task.planBackfill" class="ae-muted">已记下：{{ task.planBackfill.title }} · {{ task.planBackfill.topic }}</p>
        <p class="ae-muted">{{ task.understood.limit }}</p>
        <p v-for="item in task.understood.gaps" :key="item" class="ae-muted">{{ item }}</p>
      </details>
    </div>
  </div>
  <div v-else-if="task" class="ae-plan-page">
    <div class="ae-cut-player">
      <div class="ae-cut-screen" style="min-height: 420px">
        <StoryFrame :segment="task.segments.find(seg => seg.id === task?.openingId) ?? null" />
      </div>
      <p class="ae-muted">图文测试素材 · 选择开头后可预览对应原话。</p>
    </div>
    <div class="ae-plan-side">
      <h1>{{ task.name }}</h1>
      <p class="ae-intro">{{ task.understood.before }}</p>
      <p>{{ task.understood.after }}</p>
      <h2>选择开头</h2>
      <div class="ae-pair">
        <button v-for="item in task.openings" :key="item.id" class="ae-candidate" :class="{chosen: item.segmentId === task.openingId}" @click="setOpening(task, item.segmentId)">{{ item.title }}</button>
      </div>
      <div v-for="(row, i) in task.plan" :key="row.segmentId" class="ae-between">
        <span>{{ task.segments.find(item => item.id === row.segmentId)?.text }}</span>
        <div class="ae-chapter-ops">
          <button :disabled="!i" @click="movePlan(task, row.segmentId, -1)">上移</button>
          <button :disabled="i === task.plan.length - 1" @click="movePlan(task, row.segmentId, 1)">下移</button>
          <button @click="toggleKeep(task, row.segmentId)">{{ row.keep ? '去掉' : '恢复' }}</button>
        </div>
      </div>
      <details class="ae-more-block" :open="!!task.planFeedback">
        <summary>给剪辑师的修改意见{{ task.planFeedback ? ' · 已记录' : '' }}</summary>
        <textarea v-model="feedback" class="ae-area" rows="2" placeholder="例如，开头保留停顿，配乐再轻一点" @input="savePlanFeedback(task, ($event.target as HTMLTextAreaElement).value)" />
        <p class="ae-muted">自动写入交接清单，测试样片不会重新渲染。</p>
      </details>

    </div>
  </div>
</template>
