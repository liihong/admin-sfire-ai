<script setup lang="ts">
import { onBeforeUnmount, onMounted } from 'vue'
import Workspace from '@/views/IPConsole/Workspace.vue'
import './neo.css'

const BODY_CLASS = 'neo-test2-active'

onMounted(() => {
  document.body.classList.add(BODY_CLASS)
})

onBeforeUnmount(() => {
  document.body.classList.remove(BODY_CLASS)
})
</script>

<template>
  <!-- 复用创作工作区的全部逻辑，只换这一页的外观 -->
  <div class="neo-test2">
    <Workspace />
  </div>
</template>

<style>
/* Hallmark · shape: app screen · genre: modern-minimal · theme: brand · redesign: full
 * paper: #e6edf2 · accent: #ff6b3d · display: Inter · body: Inter
 * nav: the existing sidebar · signature: the workspace thread · states: loading, empty, error
 * axes: light/grotesk-sans/warm · posture: restrained · contrast: pass · v2.0.0 */
/* Hallmark · pre-emit critique: P4 H4 E4 S3 R4 V4 · weakest: S, the workspace could be any chat tool; the thread stays on white and every control stays on the gray rail */
/* Hallmark · copy: verbatim */
@import url('../Test/hallmark/tokens.css');
@import url('../Test/hallmark/base.css');
</style>

<style scoped>
.neo-test2 {
  height: 100%;
  min-height: 0;
  background: var(--color-paper);
}
</style>
