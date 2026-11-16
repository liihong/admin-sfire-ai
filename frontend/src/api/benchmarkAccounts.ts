/**
 * 对标账号（benchmark-accounts）C 端接口
 * @see 对接说明：projects/{project_id}/benchmark-accounts
 */
import request from './request'

const API_PREFIX = '/api/v1/client'

/** 作品项（与文档一致） */
export interface BenchmarkVideoItem {
  aweme_id: string
  desc: string
  create_time: number
  cover_url: string
  digg_count: number
  comment_count: number
  share_count: number
  /** 收藏数 */
  collect_count: number
}

export interface BenchmarkVideosPage {
  items: BenchmarkVideoItem[]
  next_cursor: number
  has_more: boolean
}

function normalizeBenchmarkVideoItem(raw: unknown): BenchmarkVideoItem {
  if (!raw || typeof raw !== 'object') {
    return {
      aweme_id: '',
      desc: '',
      create_time: 0,
      cover_url: '',
      digg_count: 0,
      comment_count: 0,
      share_count: 0,
      collect_count: 0,
    }
  }
  const r = raw as Record<string, unknown>
  const tw = [r]
  return {
    aweme_id: String(r.aweme_id ?? r.awemeId ?? r.video_id ?? r.id ?? '').trim(),
    desc: String(r.desc ?? r.title ?? r.caption ?? '').trim(),
    create_time: coalesceNumber(r.create_time ?? r.createTime) ?? 0,
    cover_url: String(r.cover_url ?? r.cover ?? r.coverUrl ?? '').trim(),
    digg_count: firstFiniteNumber(tw, ['digg_count', 'diggCount', 'like_count', 'digg']),
    comment_count: firstFiniteNumber(tw, ['comment_count', 'commentCount', 'comment']),
    share_count: firstFiniteNumber(tw, ['share_count', 'shareCount', 'share']),
    collect_count: firstFiniteNumber(tw, [
      'collect_count',
      'collectCount',
      'collection_count',
      'collects',
      'favorite_count',
      'total_collect',
    ]),
  }
}

/** 列表/添加返回的单条账号（字段名兼容多种后端命名） */
export interface BenchmarkAccountRecord {
  id: number
  nickname: string
  avatar: string
  follower_count: number
  /** 关注数 */
  following_count: number
  /** 总获赞 */
  total_favorited: number
  /** 收藏数 */
  collect_count: number
  sec_uid?: string
  /** 抖音主页等 */
  profile_url?: string
  /** 分享链接，「跳转抖音」优先使用 */
  share_url?: string
}

function pickId(raw: Record<string, unknown>): number {
  const v =
    raw.id ??
    raw.benchmark_account_id ??
    raw.benchmarkAccountId ??
    raw.account_id ??
    raw.benchmark_id ??
    raw.record_id
  const n = Number(v)
  return Number.isFinite(n) ? n : 0
}

function asRecord(v: unknown): Record<string, unknown> | null {
  return v && typeof v === 'object' && !Array.isArray(v) ? (v as Record<string, unknown>) : null
}

/** 顶层 + 常见嵌套（后端可能把指标放在 stats / user 等对象里） */
function statSources(raw: Record<string, unknown>): Record<string, unknown>[] {
  const out: Record<string, unknown>[] = [raw]
  const nestKeys = [
    'stats',
    'statistics',
    'stat',
    'user',
    'profile',
    'account',
    'douyin',
    'detail',
    'info',
    'platform',
    'douyin_profile',
    'user_profile',
    'aweme_user',
    'user_stats',
    'counters',
  ]
  for (const k of nestKeys) {
    const r = asRecord(raw[k])
    if (r) out.push(r)
  }
  return out
}

function coalesceNumber(v: unknown): number | undefined {
  if (v === null || v === undefined) return undefined
  if (typeof v === 'number' && Number.isFinite(v)) return v
  const s = String(v).replace(/,/g, '').trim()
  if (s === '') return undefined
  const n = Number(s)
  return Number.isFinite(n) ? n : undefined
}

function firstFiniteNumber(sources: Record<string, unknown>[], aliases: string[]): number {
  for (const key of aliases) {
    for (const src of sources) {
      if (!(key in src)) continue
      const n = coalesceNumber(src[key])
      if (n !== undefined) return n
    }
  }
  return 0
}

/**
 * profile_url / share 可能是整段口令文案 + 链接，例如：
 * 「长按复制此条消息… https://v.douyin.com/xxx/」——只取出可跳转的 http(s) 地址。
 */
function extractHttpUrlFromText(input: string): string | undefined {
  const t = input.trim()
  if (!t) return undefined
  const m = t.match(/https?:\/\/[^\s"'<>[\]()]+/i)
  if (!m) return undefined
  const u = m[0].replace(/[.,;:!?)*+」'】）…，。]+$/u, '')
  return u || undefined
}

function normalizeUrlishField(raw: unknown): string | undefined {
  if (raw == null) return undefined
  const s = String(raw).trim()
  if (!s) return undefined
  const extracted = extractHttpUrlFromText(s)
  if (extracted) return extracted
  return s
}

function parseShareUrlValue(su: unknown): string | undefined {
  if (su == null) return undefined
  if (typeof su === 'string') {
    const t = su.trim()
    if (!t) return undefined
    return normalizeUrlishField(t)
  }
  if (typeof su === 'object' && su !== null && 'value' in su) {
    const v = (su as { value?: unknown }).value
    if (v == null) return undefined
    return normalizeUrlishField(String(v))
  }
  return undefined
}

/** 支持字符串或 `{ value: string }`，并在嵌套对象中查找 */
function pickShareUrl(raw: Record<string, unknown>): string | undefined {
  const sources = statSources(raw)
  const keys = ['share_url', 'shareUrl', 'share_link', 'shareLink']
  for (const key of keys) {
    for (const src of sources) {
      if (!(key in src)) continue
      const parsed = parseShareUrlValue(src[key])
      if (parsed) return parsed
    }
  }
  return undefined
}

function normalizeAccount(raw: Record<string, unknown>): BenchmarkAccountRecord | null {
  const id = pickId(raw)
  if (!id) return null
  const sources = statSources(raw)
  const nickname = String(raw.nickname ?? raw.name ?? raw.nick_name ?? '未命名账号').trim() || '未命名账号'
  const avatar = String(raw.avatar ?? raw.avatar_url ?? raw.avatarUrl ?? raw.cover ?? '').trim()
  const follower_count = firstFiniteNumber(sources, [
    'follower_count',
    'fans_count',
    'followerCount',
    'fans',
    'fan_count',
    'follower_num',
  ])
  const following_count = firstFiniteNumber(sources, [
    'following_count',
    'followingCount',
    'follow_count',
    'follows_count',
    'following',
    'following_num',
    'follow_count_num',
  ])
  const total_favorited = firstFiniteNumber(sources, [
    'total_favorited',
    'totalFavorited',
    'total_favorited_count',
    'favorited_total',
    'like_count',
    'total_like',
    'total_favorite',
  ])
  const collect_count = firstFiniteNumber(sources, [
    'collect_count',
    'collectCount',
    'collection_count',
    'favorite_count',
    'collects',
    'total_collect',
  ])
  const sec_uid = raw.sec_uid != null ? String(raw.sec_uid) : undefined
  const pu = raw.profile_url ?? raw.profileUrl ?? raw.douyin_url
  const profile_url = pu != null ? normalizeUrlishField(pu) : undefined
  const share_url = pickShareUrl(raw)
  return {
    id,
    nickname,
    avatar,
    follower_count,
    following_count,
    total_favorited,
    collect_count,
    sec_uid,
    profile_url,
    share_url,
  }
}

const ROW_ARRAY_KEYS = ['items', 'list', 'records', 'accounts', 'benchmark_accounts', 'benchmarkAccounts'] as const

function extractRowArray(data: unknown): unknown[] {
  if (Array.isArray(data)) return data
  if (!data || typeof data !== 'object') return []
  const o = data as Record<string, unknown>
  for (const k of ROW_ARRAY_KEYS) {
    const v = o[k]
    if (Array.isArray(v)) return v
  }
  const inner = o.data
  if (Array.isArray(inner)) return inner
  const innerObj = asRecord(inner)
  if (innerObj) {
    for (const k of ROW_ARRAY_KEYS) {
      const v = innerObj[k]
      if (Array.isArray(v)) return v
    }
  }
  return []
}

function unwrapAccountList(data: unknown): BenchmarkAccountRecord[] {
  const rows = extractRowArray(data)
  const out: BenchmarkAccountRecord[] = []
  for (const item of rows) {
    if (!item || typeof item !== 'object') continue
    const n = normalizeAccount(item as Record<string, unknown>)
    if (n) out.push(n)
  }
  return out
}

/** 拉取某项目下对标账号列表 */
export function listBenchmarkAccounts(projectId: string | number) {
  return request.get<unknown>(`${API_PREFIX}/projects/${projectId}/benchmark-accounts`).then(unwrapAccountList)
}

/**
 * 添加对标账号（粘贴抖音主页/分享链接）
 * Body：与现有 tools 口播提取一致使用 `url`；若后端改为 `link` 等字段，只改此处即可。
 */
export function addBenchmarkAccount(projectId: string | number, url: string) {
  return request.post<unknown>(`${API_PREFIX}/projects/${projectId}/benchmark-accounts`, { url: url.trim() })
}

export function deleteBenchmarkAccount(projectId: string | number, accountId: number) {
  return request.delete(`${API_PREFIX}/projects/${projectId}/benchmark-accounts/${accountId}`)
}

/** 触发重新拉取该对标账号的抖音资料（粉丝、关注、获赞等） */
export function refreshBenchmarkAccountProfile(projectId: string | number, accountId: number) {
  return request.post<unknown>(
    `${API_PREFIX}/projects/${projectId}/benchmark-accounts/${accountId}/refresh-profile`,
  )
}

export function listBenchmarkAccountVideos(
  projectId: string | number,
  accountId: number,
  params?: { max_cursor?: number; count?: number },
) {
  return request.get<BenchmarkVideosPage>(
    `${API_PREFIX}/projects/${projectId}/benchmark-accounts/${accountId}/videos`,
    {
      params: {
        max_cursor: params?.max_cursor ?? 0,
        count: Math.min(35, Math.max(1, params?.count ?? 20)),
      },
    },
  ).then((data) => {
    const d = data as Partial<BenchmarkVideosPage> | null
    if (!d || typeof d !== 'object') {
      return { items: [], next_cursor: 0, has_more: false } as BenchmarkVideosPage
    }
    return {
      items: Array.isArray(d.items) ? d.items.map(normalizeBenchmarkVideoItem) : [],
      next_cursor: Number(d.next_cursor) || 0,
      has_more: !!d.has_more,
    }
  })
}
