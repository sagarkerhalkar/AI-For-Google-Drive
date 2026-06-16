export const API_BASE = 'http://127.0.0.1:8000/api/v1'

export type User = {
  id: number
  organization_id: number
  email: string
  full_name: string
  role: string
  custom_permissions: string[]
  personal_ai_profile: Record<string, unknown>
  is_active: boolean
  must_change_password: boolean
  created_at: string
}

function authorizedHeaders(options: RequestInit): Headers {
  const token = localStorage.getItem('ai-drive-token')
  const headers = new Headers(options.headers)
  if (options.body) headers.set('Content-Type', 'application/json')
  if (token) headers.set('Authorization', `Bearer ${token}`)
  return headers
}

async function assertResponse(response: Response): Promise<void> {
  if (response.status === 401) {
    localStorage.removeItem('ai-drive-token')
    throw new Error('Your session has expired. Sign in again.')
  }
  if (!response.ok) {
    const body = await response.json().catch(() => ({}))
    throw new Error(body.detail || `Request failed (${response.status})`)
  }
}

export async function api<T>(path: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, { ...options, headers: authorizedHeaders(options) })
  await assertResponse(response)
  return response.json() as Promise<T>
}

export async function downloadApi(path: string, options: RequestInit = {}): Promise<void> {
  const response = await fetch(`${API_BASE}${path}`, { ...options, headers: authorizedHeaders(options) })
  await assertResponse(response)
  const blob = await response.blob()
  const contentDisposition = response.headers.get('Content-Disposition') || ''
  const match = contentDisposition.match(/filename="?([^";]+)"?/i)
  const filename = match?.[1] || 'drive-report'
  const url = URL.createObjectURL(blob)
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = filename
  document.body.appendChild(anchor)
  anchor.click()
  anchor.remove()
  URL.revokeObjectURL(url)
}
