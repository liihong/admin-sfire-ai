<script setup lang="ts">
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { brollName, projectById } from './model/library'
import { buildTimeline, formatClock, timelineDuration } from './model/timeline'
import { finishDemo, getTask } from './model/store'

interface HandItem {
  id: string
  name: string
  use: string
  track: string
}

interface HandGroup {
  id: string
  title: string
  items: HandItem[]
}

const route = useRoute()
const router = useRouter()
const openId = ref('')
const drawer = ref(false)
const task = computed(() => getTask(String(route.params.taskId ?? '')))
const duration = computed(() => (task.value ? timelineDuration(buildTimeline(task.value)) : 0))
const cover = computed(() => task.value?.cover.candidates.find((item) => item.id === task.value?.cover.selected) ?? null)

const groups = computed<HandGroup[]>(() => {
  const current = task.value
  const swaps = current
    ? buildTimeline(current).filter((clip) => clip.segment.brollId).map((clip) => `${formatClock(clip.startMs)} ${brollName(clip.segment.brollId)}`).join('；') || '这一版没有换镜'
    : ''
  return [
    {
      id: 'preview',
      title: '预览',
      items: [
        { id: 'p1', name: '带字幕预览', use: '给同事看这一版讲了什么。本轮只在页面里看，不生成文件。', track: '预览' },
        { id: 'p2', name: '审片时间线', use: '对照七条轨道的位置。', track: '时间线' },
        { id: 'p3', name: '换镜建议', use: swaps, track: '自摄补镜' },
      ],
    },
    {
      id: 'build',
      title: '快速搭建',
      items: [
        { id: 'b1', name: '含混音的无字主轨 MP4', use: '主轨和花字都从零秒对齐。', track: '口播主轨' },
        { id: 'b2', name: '透明花字 MOV', use: '透明花字是渲染好的视频，直接改字需要重建文本。', track: '动态花字' },
        { id: 'b3', name: '配套对白字幕 SRT', use: '字幕保留时间码。', track: '对白字幕' },
      ],
    },
    {
      id: 'audio',
      title: '单独调音',
      items: [
        { id: 'a1', name: '人声 WAV', use: '用独立音轨前，先将主轨静音。', track: '人声' },
        { id: 'a2', name: '配乐 WAV', use: '和主轨分开调音量。', track: '背景音乐' },
        { id: 'a3', name: '花字音效 WAV', use: '对应花字的进场和退场标记。', track: '音效' },
      ],
    },
    {
      id: 'text',
      title: '需要改字',
      items: [
        { id: 't1', name: '全文 SRT', use: '改对白时用这份时间码。', track: '对白字幕' },
        { id: 't2', name: '重点词时间码', use: '三个加价数字各自有进出场。', track: '动态花字' },
        { id: 't3', name: '花字进出场清单', use: '每个重点词各有一次入场和一次退场。', track: '音效' },
      ],
    },
    {
      id: 'cover',
      title: '封面',
      items: [
        { id: 'c1', name: cover.value ? `${cover.value.id} ${cover.value.name}` : '尚未选择封面', use: cover.value ? `${cover.value.line1.text} / ${cover.value.line2.text}` : '请先在封面工作台选一版。', track: '封面' },
        { id: 'c2', name: `比例 ${task.value?.cover.ratio ?? ''}`, use: '封面比例以工作台当前选择为准。', track: '封面' },
        { id: 'c3', name: '无字底图与透明标题', use: '底图和标题分开，本轮不导出。', track: '封面' },
      ],
    },
  ]
})

const reminders = computed(() => {
  const current = task.value
  const list: string[] = []
  if (!current) return list
  if (!current.cover.selected) list.push('还没有选封面。')
  for (const segment of current.segments) {
    for (const keyword of segment.keywords) {
      if (!keyword.enterSfx || keyword.enterSfx === '无' || !keyword.exitSfx || keyword.exitSfx === '无') {
        list.push(`花字「${keyword.text}」缺进场或退场声音。`)
      }
    }
  }
  list.push('美颜只是演示参数，没有处理人像。')
  list.push('分轨包不等于剪映原生草稿。')
  return list
})

function finish() {
  const current = task.value
  if (!current) return
  finishDemo(current)
  ElMessage.success('已保存演示结果，未生成文件')
  void router.push('/auto-edit')
}
</script>

<template>
  <div v-if="task" class="ae-handoff">
    <p class="ae-section-title">剪映交接</p>
    <p class="ae-muted">{{ projectById(task.projectId)?.name }} · {{ task.name }} · {{ task.cover.ratio }} · {{ formatClock(duration) }}</p>
    <p class="ae-muted">封面：{{ cover ? cover.line1.text + ' / ' + cover.line2.text : '尚未选择' }}</p>
    <p class="ae-muted">主轨和花字从零秒对齐，补镜放在二者之间，字幕保留时间码。用独立音轨前先将主轨静音。透明花字是渲染好的视频，直接改字需重建文本。分轨包不等于剪映原生草稿。</p>
    <section v-for="group in groups" :key="group.id" class="ae-group">
      <p class="ae-section-title">{{ group.title }}</p>
      <button v-for="item in group.items" :key="item.id" type="button" class="ae-hand-item" @click="openId = openId === item.id ? '' : item.id">
        <span class="ae-card-title">{{ item.name }}</span>
        <span v-if="openId === item.id" class="ae-muted">用途：{{ item.use }} · 轨道：{{ item.track }}</span>
      </button>
    </section>
    <div class="ae-inline">
      <button type="button" class="ae-btn-ghost" @click="drawer = true">预览交接清单</button>
      <button type="button" class="ae-btn" @click="finish">完成演示</button>
    </div>
    <el-drawer v-model="drawer" title="交接清单" size="min(420px, 100%)">
      <div class="ae-app ae-stack">
        <p class="ae-muted">下面是这一版会带走的项目。本轮不生成、不下载文件。</p>
        <p v-for="group in groups" :key="group.id">{{ group.title }}：{{ group.items.map((item) => item.name).join('、') }}</p>
        <p class="ae-section-title">未解决提醒</p>
        <p v-for="item in reminders" :key="item" class="ae-muted">{{ item }}</p>
      </div>
    </el-drawer>
  </div>
</template>
