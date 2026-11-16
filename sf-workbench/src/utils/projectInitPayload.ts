/**
 * 问卷激活/创建项目：顶层 name、industry；其余归一进入 persona_settings（与后台字段名一致）
 */
import type { ProjectCreate } from '@/api/types'

export type InitFormShape = {
  ipName?: string
  industry?: string
  ipAge?: string
  ipCity?: string
  ipIdentity?: string
  experienceIntro?: string
  mainProducts?: string
  audienceTarget?: string
  painPoints?: string
  advantages?: string
  customerFeedback?: string
  toneStyle?: string
  catchphrase?: string
}

/** persona_settings 内扁平字段（IP 定位 / 商业 cl_ / 风格 style_） */
export function buildQuestionnairePersonaSettings(form: InitFormShape): Record<string, string> {
  return {
    ip_name: String(form.ipName ?? '').trim(),
    ip_age: String(form.ipAge ?? '').trim(),
    ip_city: String(form.ipCity ?? '').trim(),
    ip_industry: String(form.industry ?? '').trim(),
    ip_identityTag: String(form.ipIdentity ?? '').trim(),
    ip_experience: String(form.experienceIntro ?? '').trim(),
    cl_mainProducts: String(form.mainProducts ?? '').trim(),
    cl_targetPopulation: String(form.audienceTarget ?? '').trim(),
    cl_painPoints: String(form.painPoints ?? '').trim(),
    cl_advantages: String(form.advantages ?? '').trim(),
    cl_feedback: String(form.customerFeedback ?? '').trim(),
    style_tones: String(form.toneStyle ?? '').trim(),
    style_mantra: String(form.catchphrase ?? '').trim(),
  }
}

/**
 * 点击「激活 AI 数字分身」→ generate-ip-report 请求体：
 * { name, industry, persona_settings: { ... } }
 */
export function buildActivateQuestionnairePayload(form: InitFormShape): Record<string, unknown> {
  const ipName = String(form.ipName ?? '').trim()
  return {
    name: ipName,
    industry: String(form.industry ?? '').trim(),
    persona_settings: buildQuestionnairePersonaSettings(form),
  }
}

/** 结果页「确认创建/更新项目」：与问卷提交同一套结构 */
export function buildProjectCreateFromInitForm(form: InitFormShape): ProjectCreate {
  const ipName = String(form.ipName ?? '').trim() || '新 IP'
  return {
    name: ipName,
    industry: String(form.industry ?? '').trim() || null,
    persona_settings: buildQuestionnairePersonaSettings(form),
  }
}
