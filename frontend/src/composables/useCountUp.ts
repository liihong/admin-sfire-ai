import { type Ref, ref, watch } from 'vue'

/**
 * 数字滚动动画：从当前值平滑过渡到目标值
 * @param target 目标数值 ref
 * @param options duration 动画时长(ms)，decimals 小数位数
 */
export function useCountUp(
  target: Ref<number | null>,
  options: { duration?: number; decimals?: number } = {}
) {
  const { duration = 800, decimals = 0 } = options
  const displayValue = ref<number | null>(null)
  let rafId = 0

  function easeOutQuart(t: number): number {
    return 1 - Math.pow(1 - t, 4)
  }

  function animate(from: number, to: number) {
    const startTime = performance.now()
    const diff = to - from

    const tick = (now: number) => {
      const elapsed = now - startTime
      const progress = Math.min(elapsed / duration, 1)
      const eased = easeOutQuart(progress)
      const current = from + diff * eased
      displayValue.value = decimals > 0 ? Number(current.toFixed(decimals)) : Math.round(current)
      if (progress < 1) {
        rafId = requestAnimationFrame(tick)
      } else {
        displayValue.value = to
      }
    }

    rafId = requestAnimationFrame(tick)
  }

  watch(
    target,
    (val) => {
      if (val == null) {
        displayValue.value = null
        if (rafId) cancelAnimationFrame(rafId)
        return
      }
      const from = displayValue.value ?? 0
      if (from === val) {
        displayValue.value = val
        return
      }
      if (rafId) cancelAnimationFrame(rafId)
      animate(from, val)
    },
    { immediate: true }
  )

  return displayValue
}
