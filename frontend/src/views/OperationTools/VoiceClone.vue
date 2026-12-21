<template>
  <div class="voice-clone">
    <h2>声音克隆</h2>
    <p>克隆专属 IP 音色</p>
  </div>
</template>

<script setup lang="ts">
import { usePageHudHold } from '@/composables/usePageHud'

usePageHudHold(true)
</script>

<style scoped>
.voice-clone {
  padding: 24px;
}
.voice-clone h2 { margin: 0 0 8px; font-size: 20px; }
.voice-clone p { margin: 0; color: #64748b; font-size: 14px; }
</style>
