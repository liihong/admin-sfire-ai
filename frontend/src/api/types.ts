/**
 * API 请求/响应类型定义
 * 根据 OpenAPI 文档整理，后续可按实际返回结构调整
 */

// ========== 认证 ==========
export interface AccountLoginRequest {
  phone: string
  password: string
}

// ========== 项目 ==========
export interface ProjectCreate {
  name: string
  industry?: string | null
  /** IP 运营/沉淀时长（初始化问卷） */
  ip_age?: string | null
  ip_constellation?: string | null
  ip_location?: string | null
  ip_personality?: string | null
  ip_identity?: string | null
  ip_current_doing?: string | null
  avatar_letter?: string | null
  avatar_color?: string | null
  persona_settings?: Record<string, unknown> | null
  introduction?: string | null
  tone?: string | null
  target_audience?: string | null
  content_style?: string | null
  catchphrase?: string | null
  keywords?: string[] | null
  taboos?: string[] | null
  benchmark_accounts?: string[] | null
  industry_understanding?: string | null
  unique_views?: string | null
  target_pains?: string | null
}

export interface Project {
  id: number
  name: string
  avatar_letter?: string
  avatar_color?: string
  industry?: string
  [key: string]: unknown
}

// ========== 对话/聊天 ==========
export interface ChatMessage {
  role: 'user' | 'assistant' | 'system'
  content: string
}

export interface ChatRequest {
  conversation_id?: number | null
  project_id?: number | string | null
  agent_type: string
  agent_id?: number | null
  messages: ChatMessage[]
  model_type?: string | null
}

export interface ConversationCreate {
  agent_id?: number | null
  project_id?: number | string | null
  title?: string | null
  model_type?: string | null
}

export interface Conversation {
  id: number
  title?: string
  project_id?: number
  agent_id?: number
  [key: string]: unknown
}

// ========== 灵感 ==========
export interface InspirationCreate {
  content: string
  tags?: string[] | null
  project_id?: number | string | null
}

export interface Inspiration {
  id: number
  content: string
  tags?: string[]
  project_id?: number
  [key: string]: unknown
}

// ========== 通用分页 ==========
export interface PageParams {
  pageNum?: number
  pageSize?: number
}

export interface PageResult<T> {
  list: T[]
  total: number
  pageNum?: number
  pageSize?: number
}
