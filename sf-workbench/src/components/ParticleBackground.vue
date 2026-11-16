<script setup lang="ts">
import { onMounted, onUnmounted, ref } from 'vue'

const props = withDefaults(
  defineProps<{ particleColor?: string; contained?: boolean }>(),
  { particleColor: '#ff6b35', contained: false }
)

const canvasRef = ref<HTMLCanvasElement | null>(null)
let animationId = 0
let mouseX = 0
let mouseY = 0

const particleCount = 280
const particles: Array<{
  x: number
  y: number
  vx: number
  vy: number
  baseAngle: number
  radius: number
  size: number
  isOrange: boolean
}> = []

function initParticles(width: number, height: number) {
  particles.length = 0
  const maxR = Math.max(width, height) * 0.7
  for (let i = 0; i < particleCount; i++) {
    particles.push({
      x: 0,
      y: 0,
      vx: 0,
      vy: 0,
      baseAngle: Math.random() * Math.PI * 2,
      radius: Math.random() * maxR * 0.4 + maxR * 0.2,
      size: Math.random() * 2.5 + 1.2,
      isOrange: Math.random() > 0.5,
    })
  }
}

function animate(ctx: CanvasRenderingContext2D, width: number, height: number) {
  ctx.fillStyle = 'rgba(10, 12, 18, 0.25)'
  ctx.fillRect(0, 0, width, height)

  const centerX = width / 2
  const centerY = height / 2
  const time = Date.now() * 0.0012
  const maxDist = 220

  particles.forEach((p) => {
    const angle = p.baseAngle + time
    const baseX = centerX + Math.cos(angle) * p.radius
    const baseY = centerY + Math.sin(angle) * p.radius

    const dx = mouseX - baseX
    const dy = mouseY - baseY
    const dist = Math.sqrt(dx * dx + dy * dy)
    const force = dist < maxDist ? (1 - dist / maxDist) * 0.12 : 0

    p.vx += (dx / (dist || 1)) * force
    p.vy += (dy / (dist || 1)) * force
    p.vx *= 0.9
    p.vy *= 0.9

    p.x = baseX + p.vx * 60
    p.y = baseY + p.vy * 60

    const brightness = 0.5 + 0.5 * (1 - Math.min(dist / maxDist, 1))
    ctx.beginPath()
    ctx.arc(p.x, p.y, p.size, 0, Math.PI * 2)
    if (p.isOrange) {
      const r = 255
      const g = 107
      const b = 53
      const alpha = 0.5 + 0.5 * brightness
      ctx.shadowColor = `rgba(${r}, ${g}, ${b}, 0.9)`
      ctx.shadowBlur = 10
      ctx.fillStyle = `rgba(${r}, ${g}, ${b}, ${alpha})`
      ctx.fill()
    } else {
      const alpha = 0.6 + 0.4 * brightness
      ctx.shadowColor = 'rgba(255, 255, 255, 0.95)'
      ctx.shadowBlur = 8
      ctx.fillStyle = `rgba(255, 255, 255, ${alpha})`
      ctx.fill()
    }
  })
  ctx.shadowBlur = 0

  particles.forEach((p1, i) => {
    particles.slice(i + 1).forEach((p2) => {
      const dx = p1.x - p2.x
      const dy = p1.y - p2.y
      const dist = Math.sqrt(dx * dx + dy * dy)
      if (dist < 100) {
        const color = p1.isOrange ? '255, 107, 53' : '255, 255, 255'
        ctx.beginPath()
        ctx.strokeStyle = `rgba(${color}, ${0.2 * (1 - dist / 100)})`
        ctx.lineWidth = 0.8
        ctx.moveTo(p1.x, p1.y)
        ctx.lineTo(p2.x, p2.y)
        ctx.stroke()
      }
    })
  })

  animationId = requestAnimationFrame(() => animate(ctx, width, height))
}

function handleResize(canvas: HTMLCanvasElement) {
  const parent = canvas.parentElement
  const width = parent ? parent.clientWidth : window.innerWidth
  const height = parent ? parent.clientHeight : window.innerHeight
  canvas.width = width
  canvas.height = height
  initParticles(width, height)
}

function handleMouseMove(e: MouseEvent) {
  const canvas = canvasRef.value
  if (!canvas || !props.contained) {
    mouseX = e.clientX
    mouseY = e.clientY
    return
  }
  const rect = canvas.getBoundingClientRect()
  mouseX = e.clientX - rect.left
  mouseY = e.clientY - rect.top
}

let resizeHandler: () => void

onMounted(() => {
  const canvas = canvasRef.value
  if (!canvas) return

  handleResize(canvas)
  const ctx = canvas.getContext('2d')
  if (!ctx) return

  resizeHandler = () => handleResize(canvas)
  window.addEventListener('resize', resizeHandler)
  window.addEventListener('mousemove', handleMouseMove)

  animate(ctx, canvas.width, canvas.height)
})

onUnmounted(() => {
  cancelAnimationFrame(animationId)
  if (resizeHandler) window.removeEventListener('resize', resizeHandler)
  window.removeEventListener('mousemove', handleMouseMove)
})
</script>

<template>
  <canvas ref="canvasRef" class="particle-canvas" :class="{ contained }" />
</template>

<style scoped>
.particle-canvas {
  position: fixed;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  z-index: 0;
  background: linear-gradient(135deg, #0c0e14 0%, #11141c 50%, #0d1018 100%);
}

.particle-canvas.contained {
  position: absolute;
}
</style>
