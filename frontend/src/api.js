const BASE = '/api'

async function request(path, options = {}) {
  let response
  try {
    response = await fetch(BASE + path, options)
  } catch {
    throw new Error('无法连接后端服务，请确认 Flask 已启动（127.0.0.1:5000）')
  }
  const payload = await response.json().catch(() => null)
  if (!response.ok || !payload || payload.ok === false) {
    throw new Error((payload && payload.error) || `请求失败（HTTP ${response.status}）`)
  }
  return payload.data
}

function post(path, body) {
  return request(path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
}

export const api = {
  demo: () => request('/demo'),
  dataset: (text, name) => post('/dataset', { text, name }),
  diffexp: (payload) => post('/diffexp', payload),
  patterns: (payload) => post('/patterns', payload),
  enrich: (payload) => post('/enrich', payload),
}
