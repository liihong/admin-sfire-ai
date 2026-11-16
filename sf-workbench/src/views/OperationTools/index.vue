<template>
  <div class="operation-tools">
    <div class="tools-nav">
      <button
        v-for="t in tools"
        :key="t.path"
        :class="['tool-tab', { active: currentPath === t.path }]"
        @click="goTo(t.path)"
      >
        <el-icon><component :is="t.icon" /></el-icon>
        <span>{{ t.title }}</span>
      </button>
    </div>
    <div class="tools-content">
      <router-view />
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Link, VideoCamera, Microphone, Scissor } from '@element-plus/icons-vue'

const route = useRoute()
const router = useRouter()

const tools = [
  { path: 'link-to-copy', title: '链接转文案', desc: '支持抖/快/红/B站链接', icon: Link },
  { path: 'ai-digital-human', title: 'AI 数字人', desc: '一键生成视频播报', icon: VideoCamera },
  { path: 'voice-clone', title: '声音克隆', desc: '克隆专属 IP 音色', icon: Microphone },
  { path: 'smart-mix', title: '智能混剪', desc: 'AI 自动卡点去重', icon: Scissor },
]

const currentPath = computed(() => {
  const m = route.path.match(/\/operation-tools\/([^/]+)/)
  return m ? m[1] : 'link-to-copy'
})

function goTo(path: string) {
  router.push(`/operation-tools/${path}`)
}
</script>

<style scoped>
.operation-tools {
  padding: 0;
}
.tools-nav {
  display: flex;
  gap: 8px;
  margin-bottom: 24px;
  flex-wrap: wrap;
}
.tool-tab {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 20px;
  border: none;
  border-radius: 10px;
  background: #f1f5f9;
  color: #64748b;
  font-size: 14px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s;
}
.tool-tab:hover {
  background: #e2e8f0;
  color: #475569;
}
.tool-tab.active {
  background: #ff6b3d;
  color: #fff;
}
.tools-content {
  background: #fff;
  border-radius: 16px;
  border: 1px solid #e2e8f0;
  min-height: 300px;
}
</style>
