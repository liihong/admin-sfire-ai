<script setup lang="ts">
import { ref, watch, onMounted, onBeforeUnmount } from 'vue'
import {
  MagicStick,
  Search,
  Aim,
  CircleCheck,
} from '@element-plus/icons-vue'

const props = defineProps<{
  /** 流式首包到达或业务判定数据已就绪时为 true，进度条补满至 100% */
  isDataReady: boolean
}>()

const currentStep = ref(0)
const stepTimers: ReturnType<typeof setTimeout>[] = []

const steps = [
  { label: '正在分析对话内容', icon: Search },
  { label: '正在检索对话逻辑', icon: Aim },
  { label: '结果正在生成中', icon: MagicStick },
]

function clearStepTimers() {
  while (stepTimers.length) {
    const t = stepTimers.pop()
    if (t != null) clearTimeout(t)
  }
}

/** 前两步各 2s 推进；第三步停留至 isDataReady */
function progressSteps() {
  clearStepTimers()
  if (currentStep.value < steps.length - 1) {
    const t = setTimeout(() => {
      currentStep.value++
      progressSteps()
    }, 2000)
    stepTimers.push(t)
  }
}

function resetAndStart() {
  clearStepTimers()
  currentStep.value = 0
  progressSteps()
}

onMounted(() => {
  resetAndStart()
})

watch(
  () => props.isDataReady,
  (ready) => {
    if (ready) {
      currentStep.value = steps.length - 1
    }
  },
)

onBeforeUnmount(() => {
  clearStepTimers()
})

defineExpose({ resetAndStart })
</script>

<template>
  <div class="ai-copywriter-interaction">
    <div class="status-label">
      <span>思考中</span>
      <span v-if="!isDataReady || currentStep < steps.length - 1" class="pulse-text">SourceFire AI Engine满载运行中</span>
      <span v-else class="pulse-text pulse-text--ready">内容即将呈现</span>
    </div>

    <div class="processing-box">
      <div
        v-for="(step, index) in steps"
        :key="index"
        class="step-item"
        :class="{ dimmed: index > currentStep }"
      >
        <div
          class="step-icon-circle"
          :class="{
            done: index < currentStep,
            active: index === currentStep,
            pending: index > currentStep,
          }"
        >
          <el-icon v-if="index < currentStep" :size="16">
            <CircleCheck />
          </el-icon>
          <el-icon v-else :size="16">
            <component :is="step.icon" />
          </el-icon>
        </div>
        <div class="step-info">
          <div class="step-label" :class="{ bold: index === currentStep }">
            {{ step.label }}
            <span
              v-if="index === currentStep && !isDataReady && index === steps.length - 1"
              class="loading-dots"
            >
              <span>.</span><span>.</span><span>.</span>
            </span>
          </div>
          <div
            v-if="index === currentStep && index === steps.length - 1 && !isDataReady"
            class="step-tip"
          >
            正在精炼文字细节，这可能需要一点时间...
          </div>
        </div>
      </div>

      <div class="progress-track">
        <div
          class="progress-bar"
          :class="{
            holding: currentStep === steps.length - 1 && !isDataReady,
          }"
          :style="{
            width: isDataReady
              ? '100%'
              : currentStep < steps.length - 1
                ? `${(currentStep + 1) * 33}%`
                : '92%',
          }"
        />
      </div>
    </div>
  </div>
</template>

<style scoped>
.ai-copywriter-interaction {
  width: 100%;
  min-width: 0;
  font-family:
    var(--font-sans, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif);
}

.status-label {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 10px;
  font-weight: 800;
  color: #94a3b8;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  margin-bottom: 12px;
}

.pulse-text {
  color: #ff6b35;
  font-style: italic;
  font-weight: 700;
  text-transform: none;
  letter-spacing: 0;
  animation: pulse 2s ease-in-out infinite;
}

.pulse-text--ready {
  color: #10b981;
}

.processing-box {
  background: linear-gradient(180deg, #f8fafc 0%, #f1f5f9 100%);
  padding: 20px;
  border-radius: 16px;
  border: 1px solid #e2e8f0;
}

.step-item {
  display: flex;
  gap: 12px;
  margin-bottom: 16px;
  transition: opacity 0.45s ease;
}

.step-item:last-of-type {
  margin-bottom: 12px;
}

.step-item.dimmed {
  opacity: 0.22;
}

.step-icon-circle {
  width: 28px;
  height: 28px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.step-icon-circle.done {
  background-color: #ecfdf5;
  color: #10b981;
}

.step-icon-circle.active {
  background: linear-gradient(135deg, #ff6b35, #ea580c);
  color: #fff;
  animation: bounce 1s ease-in-out infinite;
  box-shadow: 0 4px 14px rgba(255, 107, 53, 0.35);
}

.step-icon-circle.pending {
  background-color: #e2e8f0;
  color: #94a3b8;
}

.step-label {
  font-size: 13px;
  color: #64748b;
  line-height: 1.4;
}

.step-label.bold {
  font-weight: 800;
  color: #1e293b;
}

.step-tip {
  font-size: 11px;
  color: #94a3b8;
  margin-top: 4px;
  line-height: 1.35;
}

.progress-track {
  height: 6px;
  background-color: #e2e8f0;
  border-radius: 10px;
  overflow: hidden;
  margin-top: 4px;
}

.progress-bar {
  height: 100%;
  background: linear-gradient(90deg, #ff6b35, #f97316);
  border-radius: 10px;
  transition: width 0.85s cubic-bezier(0.33, 1, 0.68, 1);
}

.progress-bar.holding {
  animation: progress-breathe 2.2s ease-in-out infinite;
}

.loading-dots span {
  animation: dot-blink 1.4s infinite both;
}

.loading-dots span:nth-child(2) {
  animation-delay: 0.2s;
}

.loading-dots span:nth-child(3) {
  animation-delay: 0.4s;
}

@keyframes pulse {
  0%,
  100% {
    opacity: 1;
  }
  50% {
    opacity: 0.55;
  }
}

@keyframes bounce {
  0%,
  100% {
    transform: translateY(0);
  }
  50% {
    transform: translateY(-3px);
  }
}

@keyframes dot-blink {
  0% {
    opacity: 0;
  }
  50% {
    opacity: 1;
  }
  100% {
    opacity: 0;
  }
}

@keyframes progress-breathe {
  0%,
  100% {
    opacity: 1;
    filter: brightness(1);
  }
  50% {
    opacity: 0.88;
    filter: brightness(1.12);
  }
}
</style>
