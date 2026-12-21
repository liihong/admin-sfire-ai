<template>
  <div class="smart-mix">
    <h2>智能混剪</h2>
    <p>AI 自动卡点去重</p>
  </div>
</template>

<script setup lang="ts">
import { usePageHudHold } from '@/composables/usePageHud'

usePageHudHold(true)
</script>

<style scoped>
.smart-mix {
  padding: 24px;
}
.smart-mix h2 { margin: 0 0 8px; font-size: 20px; }
.smart-mix p { margin: 0; color: #64748b; font-size: 14px; }
</style>
