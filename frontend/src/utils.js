export function fmtNumber(value, digits = 0) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return '—'
  return Number(value).toLocaleString('zh-CN', {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  })
}

export function fmtSigned(value, digits = 2) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return '—'
  const number = Number(value)
  return `${number > 0 ? '+' : ''}${number.toFixed(digits)}`
}

export function fmtP(value) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return '—'
  const number = Number(value)
  if (number <= 0) return '<1e-300'
  if (number < 0.001) return number.toExponential(1)
  if (number < 0.01) return number.toFixed(4)
  return number.toFixed(3)
}

export function fmtPct(value, digits = 1) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return '—'
  return `${Number(value).toFixed(digits)}%`
}

export function clamp(value, min, max) {
  return Math.min(max, Math.max(min, value))
}

function hexToRgb(hex) {
  const text = hex.replace('#', '')
  const size = text.length === 3 ? 1 : 2
  const parts = []
  for (let index = 0; index < 3; index += 1) {
    const chunk = text.slice(index * size, index * size + size)
    parts.push(parseInt(size === 1 ? chunk + chunk : chunk, 16))
  }
  return parts
}

export function mixColor(from, to, t) {
  const a = hexToRgb(from)
  const b = hexToRgb(to)
  const ratio = clamp(t, 0, 1)
  const rgb = a.map((channel, index) => Math.round(channel + (b[index] - channel) * ratio))
  return `rgb(${rgb[0]}, ${rgb[1]}, ${rgb[2]})`
}

export function heatColor(z) {
  const value = clamp(Number(z) || 0, -2.5, 2.5) / 2.5
  if (value >= 0) return mixColor('#141b29', '#fb7185', value)
  return mixColor('#141b29', '#3b82f6', -value)
}

export function corrColor(value) {
  const t = clamp(((Number(value) || 0) - 0.86) / 0.14, 0, 1)
  return mixColor('#131a27', '#2dd4bf', t)
}

export const GROUP_COLORS = ['#2dd4bf', '#a78bfa', '#fbbf24', '#60a5fa', '#fb7185', '#34d399']

export function groupColor(name, groups = []) {
  const index = groups.indexOf(name)
  return GROUP_COLORS[(index < 0 ? 0 : index) % GROUP_COLORS.length]
}

export function tickValues(max, count = 5) {
  if (!Number.isFinite(max) || max <= 0) return [0]
  return Array.from({ length: count + 1 }, (_, index) => (max / count) * index)
}

export function truncate(text, max = 20) {
  const value = String(text ?? '')
  return value.length > max ? `${value.slice(0, max - 1)}…` : value
}

export function downloadText(filename, text) {
  const blob = new Blob([`\ufeff${text}`], { type: 'text/csv;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
  URL.revokeObjectURL(url)
}
