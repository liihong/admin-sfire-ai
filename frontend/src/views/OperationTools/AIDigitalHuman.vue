<template>
  <div class="ai-digital-human">
    <h2>AI 数字人</h2>
    <p>一键生成视频播报</p>
  </div>
</template>

<script setup lang="ts">
import { usePageHudHold } from '@/composables/usePageHud'

usePageHudHold(true)
</script>

<style scoped>
.ai-digital-human {
  padding: 24px;
}
.ai-digital-human h2 { margin: 0 0 8px; font-size: 20px; }
.ai-digital-human p { margin: 0; color: #64748b; font-size: 14px; }
</style>
