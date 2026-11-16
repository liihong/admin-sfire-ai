<template>
  <div ref="mountRef" class="universe-container" />
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted } from 'vue'
import * as THREE from 'three'

const props = withDefaults(
  defineProps<{ contained?: boolean }>(),
  { contained: false }
)

const mountRef = ref<HTMLDivElement | null>(null)
let scene: THREE.Scene
let camera: THREE.PerspectiveCamera
let renderer: THREE.WebGLRenderer
let animationFrameId: number
let points: THREE.Points
let meteors: Array<{ line: THREE.Line; speed: number; active: boolean }> = []
let resizeObserver: ResizeObserver | null = null

function getSize() {
  if (props.contained && mountRef.value) {
    const rect = mountRef.value.getBoundingClientRect()
    return { width: rect.width, height: rect.height }
  }
  return { width: window.innerWidth, height: window.innerHeight }
}

function createCircleTexture(): THREE.CanvasTexture {
  const canvas = document.createElement('canvas')
  canvas.width = 128
  canvas.height = 128
  const ctx = canvas.getContext('2d')!
  const gradient = ctx.createRadialGradient(64, 64, 0, 64, 64, 64)
  gradient.addColorStop(0, 'rgba(255, 255, 255, 1)')
  gradient.addColorStop(0.2, 'rgba(255, 255, 255, 0.8)')
  gradient.addColorStop(0.5, 'rgba(255, 255, 255, 0.2)')
  gradient.addColorStop(1, 'rgba(255, 255, 255, 0)')
  ctx.fillStyle = gradient
  ctx.fillRect(0, 0, 128, 128)
  return new THREE.CanvasTexture(canvas)
}

function initThree() {
  const { width, height } = getSize()
  scene = new THREE.Scene()
  camera = new THREE.PerspectiveCamera(75, width / height, 0.1, 1000)
  renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true })

  renderer.setSize(width, height)
  renderer.setPixelRatio(window.devicePixelRatio)

  if (mountRef.value) {
    mountRef.value.appendChild(renderer.domElement)
  }

  const geometry = new THREE.BufferGeometry()
  const vertices: number[] = []
  const colors: number[] = []
  for (let i = 0; i < 2500; i++) {
    vertices.push(
      (Math.random() - 0.5) * 16,
      (Math.random() - 0.5) * 16,
      (Math.random() - 0.5) * 16
    )
    const c = Math.random() > 0.85 ? new THREE.Color('#FFFFFF') : new THREE.Color('#FF8133')
    colors.push(c.r, c.g, c.b)
  }
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(vertices, 3))
  geometry.setAttribute('color', new THREE.Float32BufferAttribute(colors, 3))

  points = new THREE.Points(
    geometry,
    new THREE.PointsMaterial({
      size: 0.08,
      map: createCircleTexture(),
      vertexColors: true,
      transparent: true,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
    })
  )
  scene.add(points)

  function createMeteor() {
    const g = new THREE.BufferGeometry().setFromPoints([
      new THREE.Vector3(0, 0, 0),
      new THREE.Vector3(0.8, -0.4, 0),
    ])
    const mat = new THREE.LineBasicMaterial({
      color: 0xffa463,
      transparent: true,
      opacity: 0,
    })
    const line = new THREE.Line(g, mat)
    line.position.set(Math.random() * 10 - 5, Math.random() * 6 + 2, (Math.random() - 0.5) * 5)
    scene.add(line)
    return { line, speed: Math.random() * 0.06 + 0.03, active: false }
  }

  meteors = []
  for (let i = 0; i < 5; i++) meteors.push(createMeteor())

  camera.position.z = 5
}

function animate() {
  animationFrameId = requestAnimationFrame(animate)
  if (points) {
    points.rotation.y += 0.0004
  }
  meteors.forEach((m) => {
    if (!m.active && Math.random() > 0.997) m.active = true
    if (m.active) {
      m.line.position.x -= m.speed
      m.line.position.y -= m.speed * 0.5
      ;(m.line.material as THREE.LineBasicMaterial).opacity =
        Math.sin((performance.now() * 0.005) % Math.PI) * 0.8
      if (m.line.position.x < -10) {
        m.line.position.set(Math.random() * 10 + 2, Math.random() * 6 + 2, 0)
        m.active = false
        ;(m.line.material as THREE.LineBasicMaterial).opacity = 0
      }
    }
  })
  renderer.render(scene, camera)
}

function handleResize() {
  if (!camera || !renderer) return
  const { width, height } = getSize()
  camera.aspect = width / height
  camera.updateProjectionMatrix()
  renderer.setSize(width, height)
}

onMounted(() => {
  initThree()
  animate()
  if (props.contained && mountRef.value) {
    resizeObserver = new ResizeObserver(handleResize)
    resizeObserver.observe(mountRef.value)
  } else {
    window.addEventListener('resize', handleResize)
  }
})

onUnmounted(() => {
  if (resizeObserver && mountRef.value) {
    resizeObserver.unobserve(mountRef.value)
    resizeObserver = null
  }
  window.removeEventListener('resize', handleResize)
  cancelAnimationFrame(animationFrameId)
  if (renderer) renderer.dispose()
  if (scene) scene.clear()
})
</script>

<style scoped>
.universe-container {
  position: absolute;
  inset: 0;
  z-index: 0;
  background: #020617;
  overflow: hidden;
}
</style>
