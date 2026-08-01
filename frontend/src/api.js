function errorMessage(payload, status) {
  if (typeof payload.detail === 'string') return payload.detail
  if (Array.isArray(payload.detail)) {
    const messages = payload.detail
      .map((item) => item?.msg || item?.message)
      .filter(Boolean)
      .map((message) => message.replace(/^Value error,\s*/i, ''))
    if (messages.length) return [...new Set(messages)].join('；')
  }
  if (typeof payload.message === 'string') return payload.message
  return `请求失败（${status}）`
}

async function request(path, options = {}) {
  const isForm = options.body instanceof FormData
  const response = await fetch(path, {
    headers: isForm ? { ...(options.headers || {}) } : { 'Content-Type': 'application/json', ...(options.headers || {}) },
    ...options,
  })
  if (response.status === 204) return null
  const payload = await response.json().catch(() => ({}))
  if (!response.ok) throw new Error(errorMessage(payload, response.status))
  return payload
}

export const api = {
  get: (path) => request(path),
  post: (path, body) => request(path, { method: 'POST', body: JSON.stringify(body) }),
  put: (path, body) => request(path, { method: 'PUT', body: JSON.stringify(body) }),
  patch: (path, body) => request(path, { method: 'PATCH', body: JSON.stringify(body) }),
  delete: (path) => request(path, { method: 'DELETE' }),
  upload: (path, formData) => request(path, { method: 'POST', body: formData }),
}
