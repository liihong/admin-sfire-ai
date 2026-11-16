/**
 * 数据字典（C 端）
 */
import request from './request'

const API_PREFIX = '/api/v1/client'

export function getDictItems(
  dictId: number,
  extra?: {
    /** 与接口 `enabled_only=true` 一致，仅返回启用的条目 */
    enabled_only?: boolean
  },
) {
  const params: Record<string, unknown> = { dict_id: dictId }
  if (extra?.enabled_only === true) params.enabled_only = true
  return request.get(`${API_PREFIX}/dict/items`, { params })
}

function pickItemsArray(payload: unknown): unknown[] {
  if (Array.isArray(payload)) return payload
  if (!payload || typeof payload !== 'object') return []
  const o = payload as Record<string, unknown>
  const data = o.data
  if (Array.isArray(data)) return data
  if (data && typeof data === 'object') {
    const d = data as Record<string, unknown>
    const nested = d.items ?? d.list ?? d.records ?? d.entries ?? d.rows
    if (Array.isArray(nested)) return nested
  }
  /** 与 GET /dict/items 解包后 `{ items: [...] }` 对齐，优先取 items */
  const top = o.items ?? o.list ?? o.records ?? o.entries ?? o.rows
  return Array.isArray(top) ? top : []
}

/** 将字典接口响应解析为下拉/展示用选项 */
export function parseDictItemsToOptions(res: unknown): { label: string; value: string }[] {
  const raw = pickItemsArray(res)
  const out: { label: string; value: string }[] = []
  for (const row of raw) {
    if (!row || typeof row !== 'object') continue
    const r = row as Record<string, unknown>
    const label = String(
      r.label ?? r.itemName ?? r.item_label ?? r.name ?? r.dictLabel ?? r.text ?? r.title ?? '',
    ).trim()
    const value = String(
      r.value ?? r.itemValue ?? r.code ?? r.dictValue ?? r.item_code ?? r.dict_code ?? label,
    ).trim()
    if (!label && !value) continue
    out.push({ label: label || value, value: value || label })
  }
  return out
}

/** 语气等仅需展示文案一列时，用 label 作为值 */
export function parseDictItemsToLabels(res: unknown): string[] {
  return parseDictItemsToOptions(res).map((o) => o.label || o.value)
}
