<script setup lang="ts">
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { ArrowRight, Captions, Film, Info, Layers } from 'lucide-vue-next'
import CoverCanvas from './components/CoverCanvas.vue'
import { formatSampleClock, DINGMA_CUES } from './model/samplePack'
import { BEAUTY_OPTIONS, previewUrlOf } from './model/library'
import { buildTimeline, timelineDuration } from './model/timeline'
import { reviewIssues } from './model/demoCut'
import { finishDemo, getTask, setSplitAudio } from './model/store'

const route = useRoute()
const router = useRouter()
const task = computed(() => getTask(String(route.params.taskId ?? '')))
const split = computed(() => !!task.value?.splitAudio)
const clips = computed(() => task.value ? buildTimeline(task.value) : [])
const duration = computed(() => timelineDuration(clips.value) / 1000)
const count = computed(() => task.value?.sampleId ? task.value.chapterOrder.length - task.value.chapterExcluded.length : clips.value.length)
const cover = computed(() => task.value?.cover.candidates.find(item => item.id === task.value?.cover.selected))
const issues = computed(() => task.value ? reviewIssues(task.value) : [])
const cues = computed(() => clips.value.flatMap(clip => clip.keywords.map(word => {
  const cue = DINGMA_CUES.find(item => item.id === word.id)
  const out = cue ? word.startMs / 1000 + (cue.outAt - cue.start) : word.endMs / 1000
  return { ...word, out }
})))
const warnings = computed(() => {
  const current = task.value
  if (!current) return []
  const list: string[] = []
  if (current.sampleId) list.push('当前为压缩预览，交付前请用原片核对清晰度、文字边缘和肤色')
  const pending = issues.value.filter(item => !current.reviewDecisions[item.id])
  if (pending.length) list.push('待复核 · ' + pending.map(item => item.title).join('、'))
  for (const issue of issues.value) {
    if (current.reviewDecisions[issue.id]?.startsWith('使用实拍') && !previewUrlOf(current.clipIds?.[issue.id] ?? '')) {
      list.push(issue.title + ' · 请在剪映重新关联实拍文件')
    }
  }
  if (clips.value.some(clip => !clip.segment.text.trim())) list.push('有空白字幕，请回到审片核对')
  if (cues.value.length && !current.audio.sfx.volume) list.push('花字音效音量为零，请检查进出音效')
  if (!current.audio.voice.volume) list.push('人声音量为零，请检查混音')
  if (!cover.value) list.push('未选封面，可在剪映中完成')
  if (current.draft.noteTags.includes('隐藏人物隐私')) list.push('请逐帧检查隐私遮挡 · ' + (current.draft.privateInfo || '范围待确认'))
  if (current.draft.noteTags.includes('保留指定原话')) list.push('请核对指定原话 · ' + (current.draft.keepQuote || '内容待确认'))
  if (current.sampleId && current.draft.ratio !== '9:16') list.push('测试样片为 9:16，目标比例为 ' + current.draft.ratio)
  for (const cue of cues.value) {
    if (!cue.text.trim() || !cue.enter || !cue.exit || [cue.enterSfx, cue.exitSfx].some(sound => !sound || sound === '无')) list.push((cue.text || '空花字') + ' · 请补全花字与进出动效、音效')
  }
  return list
})

function jump(issueId: string) {
  const current = task.value
  const issue = issues.value.find(item => item.id === issueId)
  if (!current || !issue) return
  void router.push({ path: `/auto-edit/${current.id}/review`, query: { t: issue.cutStart.toFixed(3), issue: issueId } })
}

function exportNotes() {
  const current = task.value
  if (!current) return
  const draft = current.draft
  const rows = [
    '火源 AI · 本次剪映交接清单（样片演示）',
    current.name,
    `${duration.value.toFixed(2)} 秒 · ${current.sampleId ? '9:16 测试样片' : '图文测试'} · 目标 ${draft.ratio}`,
    [draft.audience, draft.goal, draft.platforms.join('、')].join(' · '),
    [draft.taboo, ...draft.noteTags, draft.notes, draft.referenceFocus?.length ? '参考 ' + draft.referenceFocus.join('、') : ''].filter(Boolean).join(' · '),
    '修改意见 · ' + (current.planFeedback || '无'),
    '模拟质检 · 仅核对设置和时间表，未检测实际画质、声音或隐私',
    ...warnings.value,
    '',
    split.value ? '独立调音，静音主轨，三条 WAV 均对齐 0 秒。' : '快速搭建，保留主轨混音。',
    '口播主轨和透明花字从 0 秒开始。对白字幕按时间码导入。补镜静音放两者之间。',
    '',
    '复核记录',
    ...issues.value.map(issue => [formatSampleClock(issue.cutStart) + ' – ' + formatSampleClock(issue.cutEnd), issue.title,
      current.reviewDecisions[issue.id] || (issue.id === 'price' ? '待试听' : '暂留本人，待复核'), issue.detail].join('  ')),
    '',
    '人像 · ' + BEAUTY_OPTIONS.find(item => item.id === current.beauty)?.label,
    `人声 ${current.audio.voice.volume} · 配乐 ${current.audio.music.name} ${current.audio.music.volume} · 音效 ${current.audio.sfx.volume}`,
    '花字与音效 · 按成片时间',
    ...cues.value.map(cue => `${cue.text} · ${cue.position} ${cue.color} · ${formatSampleClock(cue.startMs / 1000)} ${cue.enter} / ${cue.enterSfx} → ${formatSampleClock(cue.out)} ${cue.exit} / ${cue.exitSfx}`),
    '对白字幕',
    ...clips.value.map(clip => formatSampleClock(clip.startMs / 1000) + '  ' + clip.segment.text),
    '',
    ...(cover.value ? [`封面 ${current.cover.ratio} · 方向 ${current.cover.selected}`, cover.value.line1.text, cover.value.line2.text] : ['封面未选']),
  ]
  const blob = new Blob(['\ufeff' + rows.join('\n')], { type: 'text/plain;charset=utf-8' })
  const link = document.createElement('a')
  link.download = '口播剪辑-交接清单.txt'
  link.href = URL.createObjectURL(blob)
  link.click()
  URL.revokeObjectURL(link.href)
}

function finish() {
  const current = task.value
  if (!current) return
  finishDemo(current)
  ElMessage.success('已保存演示结果')
  void router.push('/auto-edit')
}

defineExpose({ exportNotes })
</script>

<template>
  <div v-if="task" class="ae-handoff-page">
    <div class="ae-package">
      <div class="ae-final-cover">
        <button v-if="!cover" class="ae-btn-ghost" @click="router.push(`/auto-edit/${task.id}/cover`)">未选封面 · 去设计</button>
        <CoverCanvas v-else :photo-id="task.cover.photoId" :placeholder="!task.sampleId" :candidate="cover" :ratio="task.cover.ratio" :scale="task.cover.scale" :y="task.cover.ratio === '9:16' ? task.cover.y916 : task.cover.y34" />
      </div>
      <div>
        <div class="ae-between">
          <h2>剪映轨道顺序</h2>
          <small>从上到下</small>
        </div>
        <div class="ae-layers">
          <div class="ae-layer"><b>对白字幕</b><span>按原时间码导入</span></div>
          <div class="ae-layer"><b>透明花字</b><span>从 0 秒开始</span></div>
          <div class="ae-layer"><b>自摄补镜</b><span>只放在需要的地方，静音</span></div>
          <div class="ae-layer"><b>口播主轨</b><span>{{ split ? '静音主轨混音' : '保留混音' }}</span></div>
          <div v-if="split" class="ae-layer"><b>人声 / 配乐 / 音效</b><span>分别对齐 0 秒</span></div>
        </div>
      </div>
    </div>
    <div class="ae-handoff-side">
      <div>
        <p class="ae-overline"><Layers :size="16" />剪映交接</p>
        <h1>把最后的调整留在剪映</h1>
        <p class="ae-intro">{{ duration.toFixed(2) }} 秒 · {{ task.sampleId ? '9:16 测试样片' : '图文演示' }} · {{ count }} 段口播 · {{ cover ? '封面 ' + task.cover.ratio : '未选封面' }}</p>
      </div>
      <div>
        <div class="ae-seg">
          <button type="button" :class="{ on: !split }" @click="setSplitAudio(task, false)">快速搭建</button>
          <button type="button" :class="{ on: split }" @click="setSplitAudio(task, true)">独立调音</button>
        </div>
        <div class="ae-handoff-file"><Film :size="19" /><div><b>口播主轨 · MP4</b><small>{{ split ? '主轨静音，避免和独立音轨重叠。' : '无字、无补镜，保留人声、音乐与音效的混音。' }}</small></div></div>
        <div class="ae-handoff-file"><Layers :size="19" /><div><b>动态花字 · 透明 MOV</b><small>可在剪映中移动或缩放。改字时需重做花字并同步进出音效。</small></div></div>
        <div class="ae-handoff-file"><Captions :size="19" /><div><b>配套对白 · SRT</b><small>按时间码导入，保留花字的位置，避免重复字幕。</small></div></div>
        <div v-if="split" class="ae-handoff-file"><Layers :size="19" /><div><b>人声、音乐、音效 · 三条 WAV</b><small>三条音轨分别对齐零点，可独立调节。</small></div></div>
      </div>
      <div>
        <div class="ae-between">
          <h2>交接备注</h2>
          <button type="button" class="ae-mini" @click="router.push(`/auto-edit/${task.id}/review`)">返回审片 <ArrowRight :size="14" /></button>
        </div>
        <button v-for="issue in issues" :key="issue.id" type="button" class="ae-hand-jump" @click="jump(issue.id)">
          <span>{{ formatSampleClock(issue.cutStart) }} – {{ formatSampleClock(issue.cutEnd) }}　{{ issue.title }}</span>
          <span class="ae-tag" :class="{ green: !!task.reviewDecisions[issue.id] }">{{ task.reviewDecisions[issue.id] || '待复核' }}</span>
        </button>
      </div>
      <p v-if="task.planFeedback" class="ae-note">修改意见 · {{ task.planFeedback }}</p>
      <details class="ae-proof ae-checks" open>
        <summary>模拟质检 · {{ warnings.length ? warnings.length + ' 项提醒' : '未发现配置缺项' }}</summary>
        <p class="ae-muted">{{ clips.length }} 句字幕 · {{ cues.length }} 组花字 · 只核对设置与时间表，画质、声音和隐私需人工复看。</p>
        <p v-for="item in warnings" :key="item" class="ae-note">{{ item }}</p>
      </details>
      <p class="ae-note"><Info :size="15" />演示可下载本次交接清单和封面图片。这里展示分轨搭建方法，不生成视频或剪映原生草稿。</p>
      <button type="button" class="ae-btn-ghost" @click="finish">完成演示</button>
    </div>
  </div>
</template>
