import { inject, nextTick, onBeforeUnmount, onMounted, provide, ref, watch, type InjectionKey, type Ref } from 'vue'
import { onBeforeRouteUpdate, useRoute, type RouteLocationNormalizedLoaded } from 'vue-router'

type PageHudApi = {
  hold: () => number
  release: (token: number) => void
}

const PAGE_HUD_KEY: InjectionKey<PageHudApi> = Symbol('page-hud')

/** 主布局持有首屏 HUD：换页时重新盖上，页面数据就绪后由页面自己收起 */
export function providePageHud(route: RouteLocationNormalizedLoaded): { hudVisible: Ref<boolean> } {
  const hudVisible = ref(true)
  let generation = 0
  let holds = 0
  let shownAt = Date.now()
  let hideTimer = 0
  /** 本地页数据瞬间就绪时，也要让加载层真正画出来 */
  const MIN_VISIBLE_MS = 320

  const clearHideTimer = () => {
    if (!hideTimer) return
    window.clearTimeout(hideTimer)
    hideTimer = 0
  }

  const hideIfIdle = (token: number) => {
    if (token !== generation || holds !== 0) return
    hudVisible.value = false
  }

  watch(() => route.path, () => {
    generation += 1
    holds = 0
    shownAt = Date.now()
    clearHideTimer()
    hudVisible.value = true
  }, { flush: 'sync' })

  provide(PAGE_HUD_KEY, {
    hold: () => {
      holds += 1
      clearHideTimer()
      hudVisible.value = true
      return generation
    },
    release: (token: number) => {
      if (token !== generation) return
      holds = Math.max(0, holds - 1)
      if (holds !== 0) return
      const wait = Math.max(0, MIN_VISIBLE_MS - (Date.now() - shownAt))
      clearHideTimer()
      if (wait === 0) {
        hideIfIdle(token)
        return
      }
      hideTimer = window.setTimeout(() => {
        hideTimer = 0
        hideIfIdle(token)
      }, wait)
    },
  })

  return { hudVisible }
}

/**
 * 页面在 setup 里调用。
 * untilMounted 为 true 时，挂载完成就收起，适合没有首屏请求的页面。
 * 有请求的页面在数据返回后调用返回的 release。
 * 同一组件因路由复用时重新占住 HUD，避免详情页切换后一直盖着。
 */
export function usePageHudHold(untilMounted = false): () => void {
  const hud = inject(PAGE_HUD_KEY, null)
  let token = 0
  let released = true

  const holdNow = () => {
    token = hud?.hold() ?? 0
    released = false
  }

  const release = () => {
    if (released) return
    released = true
    hud?.release(token)
  }

  const releaseAfterPaint = () => {
    void nextTick(() => {
      requestAnimationFrame(() => release())
    })
  }

  holdNow()

  if (untilMounted) {
    const route = useRoute()
    onMounted(releaseAfterPaint)
    // 工作区子路由切换时父组件会复用，主布局会重新盖上 HUD，这里在画面就绪后收起
    watch(() => route.fullPath, () => {
      holdNow()
      releaseAfterPaint()
    })
  } else {
    onBeforeRouteUpdate(() => {
      holdNow()
    })
  }

  onBeforeUnmount(release)
  return release
}
