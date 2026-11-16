/**
 * 将 GET /projects/{id} 等项目详情转为 ResultReport 使用的 session 结构
 */

export interface ProjectReportData {
  name?: string
  persona_tags?: string[]
  core_archetype?: string
  one_line_intro?: string
  content_moat?: { insight?: string; emotional_hook?: string }
  language_fingerprint?: { tone_modeling?: string; atmosphere?: string }
  business_potential?: { viral_potential?: string; red_lines?: string }
  expert_message?: string
}

export interface ProjectStoredResult {
  report?: ProjectReportData
  score?: number
  score_reason?: string
}

function isReportDataShape(obj: unknown): obj is ProjectReportData {
  if (!obj || typeof obj !== 'object') return false
  const o = obj as Record<string, unknown>
  return (
    o.name != null ||
    Array.isArray(o.persona_tags) ||
    o.core_archetype != null ||
    o.one_line_intro != null ||
    (o.content_moat != null && typeof o.content_moat === 'object') ||
    (o.language_fingerprint != null && typeof o.language_fingerprint === 'object')
  )
}

export function buildStoredResultFromProjectDetail(p: Record<string, unknown>): ProjectStoredResult {
  const direct = p.report
  if (direct && typeof direct === 'object' && isReportDataShape(direct)) {
    return {
      report: direct as ProjectReportData,
      score: Number(p.score ?? p.report_score ?? 0) || 0,
      score_reason: String(p.score_reason ?? p.scoreReason ?? ''),
    }
  }
  for (const key of ['ip_report', 'asset_report'] as const) {
    const alt = p[key]
    if (!alt || typeof alt !== 'object') continue
    const altObj = alt as Record<string, unknown>
    const inner =
      altObj.report && typeof altObj.report === 'object' ? (altObj.report as Record<string, unknown>) : altObj
    if (isReportDataShape(inner)) {
      return {
        report: inner as ProjectReportData,
        score: Number(p.score ?? altObj.score ?? p.report_score ?? 0) || 0,
        score_reason: String(p.score_reason ?? altObj.score_reason ?? p.scoreReason ?? ''),
      }
    }
  }

  const persona = (p.persona_settings as Record<string, unknown>) || {}
  const keywords = (p.keywords as string[]) ?? (persona.keywords as string[]) ?? []
  const name = String(p.name || '未命名')
  const intro = String(p.introduction ?? persona.introduction ?? p.catchphrase ?? '')
  const tone = String(p.tone ?? persona.tone ?? '')
  const indUnd = String(p.industry_understanding ?? persona.industry_understanding ?? '')
  const uniq = String(p.unique_views ?? persona.unique_views ?? '')
  const pains = String(p.target_pains ?? persona.target_pains ?? '')
  const ipPers = String(p.ip_personality ?? persona.ip_personality ?? '')
  const report: ProjectReportData = {
    name,
    persona_tags: keywords.length ? keywords : undefined,
    core_archetype: String(p.core_archetype ?? persona.core_archetype ?? '—') || '—',
    one_line_intro: intro || name,
    content_moat: {
      insight: indUnd || '—',
      emotional_hook: [uniq, pains].filter(Boolean).join('；') || '—',
    },
    language_fingerprint: {
      tone_modeling: [tone, ipPers].filter(Boolean).join(' · ') || '—',
      atmosphere: tone || '—',
    },
    business_potential: {
      viral_potential: '—',
      red_lines: '—',
    },
    expert_message: '',
  }
  const score = Number(p.score ?? p.ip_score ?? p.progress ?? 80) || 80
  const scoreReason = String(p.score_reason ?? p.scoreReason ?? '')
  return { report, score, score_reason: scoreReason }
}
