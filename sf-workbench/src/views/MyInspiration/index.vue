<script setup lang="ts">
import PageHeader from '@/components/PageHeader.vue'
</script>

<template>
  <div class="page">
    <PageHeader
      title="我的灵感"
      subtitle="/ Inspiration"
      desc="收藏与管理您的创作灵感"
    />
    <div class="placeholder-content">
      <p>我的灵感页面 - 待完善</p>
    </div>
  </div>
</template>

<style scoped>
.page {
}

.placeholder-content {
  background: #fff;
  border-radius: 8px;
  padding: 48px;
  text-align: center;
  color: #8b8d90;
}

[data-theme='dark'] .page-header h1 {
  color: #f1f5f9;
}

[data-theme='dark'] .page-header p {
  color: #94a3b8;
}

[data-theme='dark'] .placeholder-content {
  background: rgba(255, 255, 255, 0.04);
  backdrop-filter: blur(20px);
  border: 1px solid rgba(255, 255, 255, 0.08);
  color: #94a3b8;
}
</style>
