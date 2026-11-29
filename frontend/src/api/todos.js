const BASE_URL = '/api/todos'

async function request(path = '', options = {}) {
  let response
  try {
    response = await fetch(`${BASE_URL}${path}`, {
      headers: { 'Content-Type': 'application/json' },
      ...options,
    })
  } catch {
    throw new Error('无法连接服务器，请确认后端服务已启动。')
  }

  if (response.status === 204) return null

  const payload = await response.json().catch(() => null)
  if (!response.ok) {
    let message = payload?.detail
    if (Array.isArray(message)) {
      message = message.map((item) => item.msg ?? String(item)).join('；')
    }
    throw new Error(message || `请求失败（${response.status}）`)
  }
  return payload
}

export function listTodos({ status = 'all', q = '', page = 1, pageSize = 5 } = {}) {
  const params = new URLSearchParams()
  if (status !== 'all') params.set('status', status)
  if (q) params.set('q', q)
  params.set('page', String(page))
  params.set('page_size', String(pageSize))
  return request(`?${params.toString()}`)
}

export function createTodo(title) {
  return request('', { method: 'POST', body: JSON.stringify({ title }) })
}

export function updateTodo(id, changes) {
  return request(`/${id}`, { method: 'PATCH', body: JSON.stringify(changes) })
}

export function deleteTodo(id) {
  return request(`/${id}`, { method: 'DELETE' })
}

export function clearCompleted() {
  return request('/clear-completed', { method: 'POST' })
}

export function getStats() {
  return request('/stats')
}
