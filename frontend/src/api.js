// All calls to the backend live here. Other files import these functions, never fetch directly.

// Backend address. Empty = same origin (Vite dev proxy, or app served by the same server).
const API_BASE = (import.meta.env.VITE_API_BASE_URL || '').replace(/\/+$/, '')

// Full URL for a server file path such as a worker's photo_url ("/uploads/abc.jpg").
export function fileUrl(path) {
  if (!path) return ''
  if (/^(https?:|data:|blob:)/i.test(path)) return path
  return API_BASE + (path.startsWith('/') ? path : `/${path}`)
}

const NETWORK_ERROR = 'Network problem. Please try again / నెట్‌వర్క్ సమస్య. మళ్ళీ ప్రయత్నించండి'
const INVALID_ERROR = 'Please check the details and try again / వివరాలు సరిచూసి మళ్ళీ ప్రయత్నించండి'
const GENERIC_ERROR = 'Something went wrong. Please try again / ఏదో పొరపాటు జరిగింది. మళ్ళీ ప్రయత్నించండి'

function makeError(message, status) {
  const err = new Error(message)
  err.status = status
  return err
}

// Turn FastAPI's `detail` (string, or a 422 list of {msg}) into one readable message.
function detailToMessage(detail, status) {
  if (typeof detail === 'string' && detail.trim()) return detail
  if (Array.isArray(detail)) {
    const msgs = detail.map((d) => (d && typeof d.msg === 'string' ? d.msg : '')).filter(Boolean)
    return msgs.length ? `${INVALID_ERROR} (${msgs.join('; ')})` : INVALID_ERROR
  }
  return status === 422 ? INVALID_ERROR : GENERIC_ERROR
}

async function request(path, { method = 'GET', body, headers = {} } = {}) {
  const opts = { method, headers: { ...headers } }
  if (body instanceof FormData) {
    opts.body = body // browser sets the multipart boundary itself
  } else if (body !== undefined) {
    opts.headers['Content-Type'] = 'application/json'
    opts.body = JSON.stringify(body)
  }

  let res
  try {
    res = await fetch(API_BASE + path, opts)
  } catch {
    throw makeError(NETWORK_ERROR, 0)
  }

  if (res.status === 204) return null

  let data = null
  try {
    data = await res.json()
  } catch {
    data = null
  }

  if (!res.ok) {
    // Server down or proxy error pages are not JSON: show the network message, not "something went wrong".
    if (!data && res.status >= 500) throw makeError(NETWORK_ERROR, res.status)
    throw makeError(detailToMessage(data && data.detail, res.status), res.status)
  }
  return data
}

function query(params) {
  const qs = new URLSearchParams()
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null && String(value).trim() !== '') {
      qs.set(key, String(value).trim())
    }
  }
  const s = qs.toString()
  return s ? `?${s}` : ''
}

// ---------- Public ----------

export function getCategories() {
  return request('/api/categories')
}

export function getVillages() {
  return request('/api/villages')
}

export function getWorkers({ category, village, q } = {}) {
  return request(`/api/workers${query({ category, village, q })}`)
}

export function getWorker(id) {
  return request(`/api/workers/${encodeURIComponent(id)}`)
}

export function createWorker(formData) {
  return request('/api/workers', { method: 'POST', body: formData })
}

export function getReviews(workerId) {
  return request(`/api/workers/${encodeURIComponent(workerId)}/reviews`)
}

export function createReview(workerId, { rating, comment = '', customer_name = '' }) {
  return request(`/api/workers/${encodeURIComponent(workerId)}/reviews`, {
    method: 'POST',
    body: { rating, comment, customer_name, device_id: getDeviceId() },
  })
}

function randomId() {
  if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') {
    return crypto.randomUUID()
  }
  // Fallback for older browsers / non-secure contexts.
  return 'dev-' + Date.now().toString(36) + '-' + Math.random().toString(36).slice(2, 12)
}

let memoryDeviceId = null

export function getDeviceId() {
  const KEY = 'mana_device_id'
  try {
    let id = localStorage.getItem(KEY)
    if (!id || id.length < 8) {
      id = randomId()
      localStorage.setItem(KEY, id)
    }
    return id
  } catch {
    if (!memoryDeviceId) memoryDeviceId = randomId()
    return memoryDeviceId
  }
}

// ---------- Admin (HTTP Basic auth; creds = {username, password}) ----------

// UTF-8 safe base64 (btoa alone fails on non-Latin characters).
function base64Utf8(text) {
  const bytes = new TextEncoder().encode(text)
  let binary = ''
  for (const b of bytes) binary += String.fromCharCode(b)
  return btoa(binary)
}

function authHeader(creds) {
  const username = (creds && creds.username) || ''
  const password = (creds && creds.password) || ''
  return { Authorization: `Basic ${base64Utf8(`${username}:${password}`)}` }
}

export function adminCheck(creds) {
  return request('/api/admin/check', { method: 'POST', headers: authHeader(creds) })
}

// status: optional 'pending' | 'approved' | 'rejected'
export function adminGetWorkers(creds, status) {
  return request(`/api/admin/workers${query({ status })}`, { headers: authHeader(creds) })
}

// fields: any of {name, phone, category_slug, village, experience_years, approval_status}
export function adminUpdateWorker(creds, id, fields) {
  return request(`/api/admin/workers/${encodeURIComponent(id)}`, {
    method: 'PATCH',
    headers: authHeader(creds),
    body: fields,
  })
}

export function adminDeleteWorker(creds, id) {
  return request(`/api/admin/workers/${encodeURIComponent(id)}`, {
    method: 'DELETE',
    headers: authHeader(creds),
  })
}

export function adminChangePassword(creds, newPassword) {
  return request('/api/admin/password', {
    method: 'POST',
    headers: authHeader(creds),
    body: { current_password: (creds && creds.password) || '', new_password: newPassword },
  })
}

export function adminGetReviews(creds) {
  return request('/api/admin/reviews', { headers: authHeader(creds) })
}

export function adminDeleteReview(creds, id) {
  return request(`/api/admin/reviews/${encodeURIComponent(id)}`, {
    method: 'DELETE',
    headers: authHeader(creds),
  })
}
