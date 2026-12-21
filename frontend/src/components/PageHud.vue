<template>
  <div class="page-hud" role="status" aria-live="polite" aria-busy="true">
    <div class="page-hud-card">
      <span class="page-hud-ring" aria-hidden="true" />
      <p class="page-hud-title">正在加载</p>
    </div>
  </div>
</template>

<style scoped>
.page-hud {
  position: absolute;
  inset: 0;
  z-index: 40;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(255, 255, 255, 0.92);
  margin-top: 0;
}

.page-hud-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;
}

.page-hud-ring {
  width: 28px;
  height: 28px;
  border-radius: 50%;
  border: 2px solid #f1f5f9;
  border-top-color: #ff6b3d;
  animation: page-hud-spin 0.8s linear infinite;
}

.page-hud-title {
  margin: 0;
  font-size: 14px;
  font-weight: 500;
  color: #64748b;
}

[data-theme='dark'] .page-hud {
  background: rgba(18, 20, 26, 0.92);
}

[data-theme='dark'] .page-hud-ring {
  border-color: rgba(255, 255, 255, 0.08);
  border-top-color: #ff6b3d;
}

[data-theme='dark'] .page-hud-title {
  color: #94a3b8;
}

@keyframes page-hud-spin {
  to { transform: rotate(360deg); }
}
</style>
