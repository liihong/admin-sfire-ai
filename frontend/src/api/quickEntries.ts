/**
 * 快捷入口 API - 爆款工作流(category) / 快捷指令库(command)
 */
import request from './request'

const API_PREFIX = '/api/v1/client'

export interface QuickEntryCategory {
  id: number | string
  unique_key?: string
  type?: 'category'
  title: string
  instructions?: string
  icon_class?: string
  bg_color?: string
  action_type?: string
  action_value?: string
  [key: string]: unknown
}

export interface QuickEntryCommand {
  id: number | string
  unique_key?: string
  type?: 'command'
  title: string
  subtitle?: string
  icon_class?: string
  bg_color?: string
  action_type?: string
  action_value?: string
  /** 用于展示 HOT/NONE/NEW 等标签，如 03=HOT、02=NONE、01=NEW */
  agent_type?: string
  /** 展示用标签名称，如 SELF-DEV、03 等 */
  agent_type_name?: string
  [key: string]: unknown
}

/** 爆款工作流 - 分类入口 */
export function getQuickEntryCategories() {
  return request.get<QuickEntryCategory[] | { list?: QuickEntryCategory[]; data?: QuickEntryCategory[] }>(
    `${API_PREFIX}/quick-entries`,
    { params: { type: 'category' } }
  )
}

/** 快捷指令库 - 指令列表 */
export function getQuickEntryCommands() {
  return request.get<QuickEntryCommand[] | { list?: QuickEntryCommand[]; data?: QuickEntryCommand[] }>(
    `${API_PREFIX}/quick-entries`,
    { params: { type: 'command' } }
  )
}
