import { createRouter, createWebHistory } from 'vue-router'
import type { RouteRecordRaw } from 'vue-router'
import MainLayout from '@/layouts/MainLayout.vue'
import { useAuth } from '@/composables/useAuth'

const routes: RouteRecordRaw[] = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/Login/index.vue'),
    meta: { public: true },
  },
  {
    path: '/',
    component: MainLayout,
    redirect: '/asset-center',
    children: [
      {
        path: 'ip-console',
        name: 'IPConsole',
        component: () => import('@/views/IPConsole/index.vue'),
        meta: { title: '项目矩阵', section: '核心功能' },
        beforeEnter: async (to, _from, next) => {
          if (to.path === '/ip-console' || to.path === '/ip-console/') {
            try {
              const raw = localStorage.getItem('ip_console_projects')
              const projects = raw ? JSON.parse(raw) : []
              if (projects.length > 0) {
                return next('/ip-console/hub')
              }
              // 全新电脑：localStorage 为空，从服务端预取项目，有数据则直接进 hub，避免 hub 再请求刷新
              const { listProjects } = await import('@/api/projects')
              const res = (await listProjects()) as { projects?: unknown[]; list?: unknown[] }
              const rawList = (res?.projects ?? res?.list ?? (Array.isArray(res) ? res : [])) as Record<string, unknown>[]
              if (rawList.length > 0) {
                sessionStorage.setItem('ip_projects_prefetch', JSON.stringify(rawList))
                return next('/ip-console/hub')
              }
            } catch (_) {}
          }
          next()
        },
        children: [
          {
            path: '',
            name: 'IPConsoleEmpty',
            component: () => import('@/views/IPConsole/EmptyState.vue'),
          },
          {
            path: 'hub',
            name: 'IPConsoleHub',
            component: () => import('@/views/IPConsole/IPConsoleHub.vue'),
            meta: { title: 'IP 资产中心' },
          },
          {
            path: 'init',
            name: 'IPConsoleInit',
            component: () => import('@/views/IPConsole/InitConfig.vue'),
            meta: { title: '初始化 IP 配置' },
          },
          {
            path: 'result',
            name: 'IPConsoleResult',
            component: () => import('@/views/IPConsole/ResultReport.vue'),
            meta: { title: 'IP 数字化双生' },
          },
          {
            path: 'workspace/:id',
            name: 'IPConsoleWorkspace',
            component: () => import('@/views/IPConsole/Workspace.vue'),
            meta: { title: '创作实操实验室' },
          },
        ],
      },
      {
        path: 'operation-tools',
        name: 'OperationTools',
        component: () => import('@/views/OperationTools/index.vue'),
        meta: { title: '运营工具', section: '实验室' },
        redirect: '/operation-tools/link-to-copy',
        children: [
          {
            path: 'link-to-copy',
            name: 'LinkToCopy',
            component: () => import('@/views/OperationTools/LinkToCopy.vue'),
            meta: { title: '链接转文案' },
          },
          {
            path: 'ai-digital-human',
            name: 'AIDigitalHuman',
            component: () => import('@/views/OperationTools/AIDigitalHuman.vue'),
            meta: { title: 'AI 数字人' },
          },
          {
            path: 'voice-clone',
            name: 'VoiceClone',
            component: () => import('@/views/OperationTools/VoiceClone.vue'),
            meta: { title: '声音克隆' },
          },
          {
            path: 'smart-mix',
            name: 'SmartMix',
            component: () => import('@/views/OperationTools/SmartMix.vue'),
            meta: { title: '智能混剪' },
          },
        ],
      },
      {
        path: 'operation-knowledge/:id',
        name: 'ArticleDetail',
        component: () => import('@/views/OperationKnowledge/ArticleDetail.vue'),
        meta: { title: '文章详情', section: '火源社区' },
      },
      {
        path: 'inspiration',
        name: 'Inspiration',
        component: () => import('@/views/Inspiration/index.vue'),
        meta: { title: '思维中枢', section: '核心功能' },
      },
      {
        path: 'auto-edit',
        name: 'AutoEditHome',
        component: () => import('@/views/AutoEdit/index.vue'),
        meta: { title: '自动剪辑', section: '核心功能' },
      },
      {
        path: 'auto-edit/:taskId',
        component: () => import('@/views/AutoEdit/Workspace.vue'),
        meta: { title: '自动剪辑', section: '核心功能', fullBleed: true },
        beforeEnter: async (to) => {
          const step = to.path.split('/').filter(Boolean)[2]
          const known = ['plan', 'processing', 'review', 'cover', 'handoff']
          if (step && known.includes(step)) return true
          const { getTask } = await import('@/views/AutoEdit/model/store')
          const { preferredStep } = await import('@/views/AutoEdit/model/flow')
          const id = String(to.params.taskId ?? '')
          const task = getTask(id)
          if (!task) return { path: '/auto-edit', query: { missing: id } }
          if (task.status === 'draft') return { path: '/auto-edit', query: { draft: id } }
          return { path: `/auto-edit/${id}/${preferredStep(task)}` }
        },
        children: [
          { path: 'plan', name: 'AutoEditPlan', component: () => import('@/views/AutoEdit/PlanView.vue') },
          { path: 'processing', name: 'AutoEditProcessing', component: () => import('@/views/AutoEdit/ProcessingView.vue') },
          { path: 'review', name: 'AutoEditReview', component: () => import('@/views/AutoEdit/ReviewView.vue') },
          { path: 'cover', name: 'AutoEditCover', component: () => import('@/views/AutoEdit/CoverView.vue') },
          { path: 'handoff', name: 'AutoEditHandoff', component: () => import('@/views/AutoEdit/HandoffView.vue') },
        ],
      },
      {
        path: 'inspiration/:id',
        name: 'InspirationDetail',
        component: () => import('@/views/Inspiration/ArticleDetail.vue'),
        meta: { title: '文章详情', section: '核心功能' },
      },
      {
        path: 'test',
        name: 'DesignTest',
        component: () => import('@/views/Test/index.vue'),
        meta: { title: 'Test', section: '核心功能' },
      },
      {
        path: 'test2/:id',
        name: 'DesignTestWorkspace',
        component: () => import('@/views/Test2/index.vue'),
        meta: { title: 'Test 工作区', section: '核心功能' },
      },
      {
        path: 'asset-center',
        name: 'AssetCenter',
        component: () => import('@/views/AssetCenter/index.vue'),
        meta: { title: '资产中心', section: '核心功能' },
      },
      {
        path: 'pricing',
        redirect: { path: '/asset-center', query: { recharge: '1' } },
        meta: { title: '算力充值', section: '核心功能' },
      },
      {
        path: 'operation-knowledge',
        name: 'OperationKnowledge',
        component: () => import('@/views/OperationKnowledge/index.vue'),
        meta: { title: '运营集中营', section: '火源社区' },
      },
    ],
  },
]

// 使用 history 模式需服务器配置 try_files 回退到 index.html，否则刷新会 404
// 若无法配置服务器，可改用 createWebHashHistory()（URL 会带 #）
export const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach((to) => {
  const { isLoggedIn } = useAuth()
  const isPublic = to.meta.public === true
  /** 本地开发：不强制登录，便于联调；生产构建仍走鉴权 */
  const devSkipAuth = import.meta.env.DEV
  if (!isPublic && !isLoggedIn() && !devSkipAuth) {
    return { path: '/login', query: { redirect: to.fullPath } }
  }
  if (isPublic && isLoggedIn() && to.path === '/login') {
    return { path: '/asset-center' }
  }
  return true
})
