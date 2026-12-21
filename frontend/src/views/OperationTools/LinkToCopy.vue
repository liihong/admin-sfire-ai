<template>
  <div class="link-to-copy">
    <h2>链接转文案</h2>
    <p>支持抖/快/红/B站链接，一键提取文案</p>
    <el-input v-model="url" placeholder="粘贴视频链接" style="max-width: 400px; margin-top: 16px" />
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { usePageHudHold } from '@/composables/usePageHud'

usePageHudHold(true)
const url = ref('')
</script>

<style scoped>
.link-to-copy {
  padding: 24px;
}
.link-to-copy h2 { margin: 0 0 8px; font-size: 20px; }
.link-to-copy p { margin: 0; color: #64748b; font-size: 14px; }
</style>
