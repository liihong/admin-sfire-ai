<script setup lang="ts">
import { useRoute } from 'vue-router'

const route = useRoute()
</script>

<template>
  <div class="ip-console-layout">
    <router-view v-slot="{ Component }">
      <transition name="slide-from-right" mode="out-in">
        <component v-if="Component" :is="Component" :key="route.path" />
      </transition>
    </router-view>
  </div>
</template>

<style scoped>
.ip-console-layout {
  position: relative;
  overflow-y: auto;
  overflow-x: hidden;
  height: 100%;
  min-height: 0;
  min-width: 0;
  scrollbar-width: none;
}

.ip-console-layout::-webkit-scrollbar {
  display: none;
}

/* 从右侧滑入 */
.slide-from-right-enter-active,
.slide-from-right-leave-active {
  transition: transform 0.25s ease-out, opacity 0.25s ease-out;
}

.slide-from-right-enter-from {
  transform: translateX(100%);
  opacity: 0;
}

.slide-from-right-enter-to {
  transform: translateX(0);
  opacity: 1;
}

.slide-from-right-leave-from {
  transform: translateX(0);
  opacity: 1;
}

.slide-from-right-leave-to {
  transform: translateX(-25%);
  opacity: 0.4;
}
</style>
