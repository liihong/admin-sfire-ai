export function moneyFixed(value) {
  const num = Number(value) || 0
  return num.toLocaleString('en-US', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })
}

export function moneyGrouped(value) {
  const num = Number(value) || 0
  return Math.round(num).toLocaleString('en-US')
}

export function moneyPlain(value) {
  const num = Number(value)
  if (!Number.isFinite(num)) return '0'
  return num.toLocaleString('en-US', { maximumFractionDigits: 2 })
}

export function people(value, withPlus = false) {
  const num = Number(value) || 0
  const body = `${num.toLocaleString('en-US')} 人`
  return withPlus && num > 0 ? `+${body}` : body
}

export function percent(value) {
  const num = Number(value) || 0
  return `${num.toFixed(1)}%`
}
