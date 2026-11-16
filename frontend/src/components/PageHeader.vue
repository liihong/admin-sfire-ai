<script setup lang="ts">
import { User } from '@element-plus/icons-vue'

interface Props {
  title: string
  subtitle?: string
  desc?: string
}

defineProps<Props>()
</script>

<template>
  <header class="page-header-bar">
    <div>
      <h1 class="page-header-title">
        {{ title }}
        <span v-if="subtitle" class="page-header-subtitle">{{ subtitle }}</span>
      </h1>
      <p v-if="desc" class="page-header-desc">
        {{ desc }}
      </p>
    </div>
    <div class="page-header-right">
      <div class="page-header-user-text">
        <p class="page-header-user-label">当前身份</p>
        <p class="page-header-user-name">
          体验用户
          <span class="page-header-user-badge">额度: 85%</span>
        </p>
      </div>
      <div class="page-header-avatar">
        <el-icon :size="24"><User /></el-icon>
      </div>
    </div>
  </header>
</template>

<style scoped>
.page-header-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 20px 24px;
  margin-bottom: 24px;
  background: #ffffff;
  border-radius: 16px;
  border: 1px solid #e5e7eb;
}

.page-header-title {
  font-size: 20px;
  font-weight: 800;
  color: #0f172a;
  letter-spacing: -0.02em;
  margin: 0;
}

.page-header-subtitle {
  color: #94a3b8;
  font-weight: 400;
  font-size: 16px;
  margin-left: 8px;
}

.page-header-desc {
  margin: 6px 0 0;
  font-size: 13px;
  color: #6b7280;
}

.page-header-right {
  display: flex;
  align-items: center;
  gap: 24px;
}

.page-header-user-text {
  text-align: right;
}

.page-header-user-label {
  font-size: 11px;
  font-weight: 700;
  color: #94a3b8;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  margin: 0 0 4px;
}

.page-header-user-name {
  font-size: 13px;
  font-weight: 700;
  color: #1e293b;
  margin: 0;
}

.page-header-user-badge {
  font-size: 10px;
  background: #f1f5f9;
  color: #64748b;
  padding: 2px 6px;
  border-radius: 4px;
  margin-left: 4px;
}

.page-header-avatar {
  width: 44px;
  height: 44px;
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 14px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #94a3b8;
  cursor: pointer;
  transition: border-color 0.2s;
}

.page-header-avatar:hover {
  border-color: #ff6b3d;
}

[data-theme='dark'] .page-header-bar {
  background: rgba(15, 23, 42, 0.9);
  border-color: rgba(148, 163, 184, 0.2);
}

[data-theme='dark'] .page-header-title {
  color: #f1f5f9;
}

[data-theme='dark'] .page-header-subtitle {
  color: #64748b;
}

[data-theme='dark'] .page-header-desc {
  color: #94a3b8;
}

[data-theme='dark'] .page-header-user-label {
  color: #64748b;
}

[data-theme='dark'] .page-header-user-name {
  color: #e2e8f0;
}

[data-theme='dark'] .page-header-user-badge {
  background: rgba(15, 23, 42, 0.8);
  color: #94a3b8;
}

[data-theme='dark'] .page-header-avatar {
  background: rgba(15, 23, 42, 0.9);
  border-color: rgba(148, 163, 184, 0.4);
}
</style>

