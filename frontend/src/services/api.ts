// VITE_API_URL overrides the API location (for example a deployed backend).
// Otherwise requests go to /api: the Vite dev proxy forwards them to the
// backend in development, and a host rewrite (vercel.json) forwards them in
// production.
function resolveApiBase(): string {
  const raw = String(import.meta.env.VITE_API_URL || '').trim().replace(/\/+$/, '')
  if (!raw) return '/api'
  // Accept a bare host such as https://api.example.com and add the /api prefix.
  try {
    const url = new URL(raw)
    if (url.pathname === '' || url.pathname === '/') return `${url.origin}/api`
    return raw
  } catch {
    return raw
  }
}

const API_BASE = resolveApiBase()

function getToken(): string | null {
  return localStorage.getItem('specwise_token')
}

function setToken(token: string): void {
  localStorage.setItem('specwise_token', token)
}

function clearToken(): void {
  localStorage.removeItem('specwise_token')
}

async function request<T>(
  endpoint: string,
  options: RequestInit & { params?: Record<string, string | number | boolean | undefined> } = {}
): Promise<T> {
  const token = getToken()
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...((options.headers as Record<string, string>) || {}),
  }
  if (token) {
    headers['Authorization'] = `Bearer ${token}`
  }

  let url = `${API_BASE}${endpoint}`
  if (options.params) {
    const usp = new URLSearchParams()
    for (const [k, v] of Object.entries(options.params)) {
      if (v !== undefined && v !== null && v !== '') {
        usp.append(k, String(v))
      }
    }
    const qs = usp.toString()
    if (qs) {
      url += (url.includes('?') ? '&' : '?') + qs
    }
  }

    let response: Response
  try {
    response = await fetch(url, { ...options, headers })
  } catch {
    throw new Error(
      `Cannot reach the API at ${url}. Check that the backend is running and that VITE_API_URL is correct.`
    )
  }

  if (response.status === 401) {
    clearToken()
    window.location.href = '/login'
    throw new Error('Unauthorized')
  }

  if (!response.ok) {
    const text = await response.text()
    let error: any = {}
    try {
      error = text ? JSON.parse(text) : {}
    } catch {
      // Not JSON: usually an HTML error page from the host, not from the API.
      if (response.status === 404) {
        throw new Error(
          `API endpoint not found at ${url}. The backend URL is wrong or the server is not running.`
        )
      }
      throw new Error(`The server returned ${response.status}. Please try again.`)
    }
    const detail = Array.isArray(error.detail)
      ? error.detail.map((d: any) => d.msg || String(d)).join(', ')
      : error.detail
    throw new Error(detail || `HTTP ${response.status}`)
  }

  if (response.status === 204) {
    return undefined as T
  }

  return response.json()
}

// Auth
export const authAPI = {
  register: (data: { email: string; password: string; full_name?: string }) =>
    request<{ access_token: string; user: any }>('/auth/register', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  login: (data: { email: string; password: string }) =>
    request<{ access_token: string; user: any }>('/auth/login', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  getMe: () => request<any>('/auth/me'),
  updateProfile: (data: { full_name?: string }) =>
    request<any>('/auth/me', { method: 'PUT', body: JSON.stringify(data) }),
  changePassword: (data: { current_password: string; new_password: string }) =>
    request<any>('/auth/password', { method: 'PUT', body: JSON.stringify(data) }),
}

// Dashboard
export const dashboardAPI = {
  getStats: () => request<any>('/dashboard'),
}

// Projects
export const projectsAPI = {
  list: (skip = 0, limit = 50) =>
    request<any[]>('/projects', { params: { skip, limit } }),
  get: (id: number) => request<any>(`/projects/${id}`),
  create: (data: { name: string; description?: string }) =>
    request<any>('/projects', { method: 'POST', body: JSON.stringify(data) }),
  update: (id: number, data: { name?: string; description?: string }) =>
    request<any>(`/projects/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
  delete: (id: number) => request<void>(`/projects/${id}`, { method: 'DELETE' }),
  getStats: (id: number) => request<any>(`/projects/${id}/stats`),
}

// Documents
export const documentsAPI = {
  list: (projectId: number) => request<any[]>(`/projects/${projectId}/documents`),
  upload: async (projectId: number, file: File) => {
    const token = getToken()
    const formData = new FormData()
    formData.append('file', file)
    const response = await fetch(`${API_BASE}/projects/${projectId}/documents`, {
      method: 'POST',
      headers: token ? { Authorization: `Bearer ${token}` } : {},
      body: formData,
    })
    if (!response.ok) {
      const error = await response.json().catch(() => ({}))
      throw new Error(error.detail || 'Upload failed')
    }
    return response.json()
  },
  get: (projectId: number, docId: number) =>
    request<any>(`/projects/${projectId}/documents/${docId}`),
  getText: (projectId: number, docId: number) =>
    request<any>(`/projects/${projectId}/documents/${docId}/text`),
  reprocess: (projectId: number, docId: number) =>
    request<any>(`/projects/${projectId}/documents/${docId}/reprocess`, { method: 'POST' }),
  delete: (projectId: number, docId: number) =>
    request<void>(`/projects/${projectId}/documents/${docId}`, { method: 'DELETE' }),
}

// Analysis
export const analysisAPI = {
  run: (projectId: number) =>
    request<any>(`/projects/${projectId}/analyze`, { method: 'POST' }),
  getLatest: (projectId: number) =>
    request<any>(`/projects/${projectId}/analysis/latest`),
  getSessions: (projectId: number) =>
    request<any[]>(`/projects/${projectId}/analysis/sessions`),
  compare: (projectId: number, fromSession?: number, toSession?: number) =>
    request<any>(`/projects/${projectId}/analysis/compare`, {
      params: { from_session: fromSession, to_session: toSession },
    }),
  getGraph: (projectId: number) => request<any>(`/projects/${projectId}/graph`),
  chat: (projectId: number, message: string) =>
    request<any>(`/projects/${projectId}/chat`, {
      method: 'POST',
      body: JSON.stringify({ message }),
    }),
  getChatHistory: (projectId: number) =>
    request<any[]>(`/projects/${projectId}/chat/history`),
  getAIStatus: (projectId: number) =>
    request<any>(`/projects/${projectId}/ai-status`),
}

// Requirements
export const requirementsAPI = {
  list: (
    projectId: number,
    params: {
      category?: string
      priority?: string
      status?: string
      search?: string
      min_quality?: number
      max_quality?: number
      sort?: string
      limit?: number
    } = {}
  ) => request<any[]>(`/projects/${projectId}/requirements`, { params }),
  get: (projectId: number, id: number) =>
    request<any>(`/projects/${projectId}/requirements/${id}`),
  impact: (projectId: number, id: number) =>
    request<any>(`/projects/${projectId}/requirements/${id}/impact`),
  relationships: (projectId: number, id: number) =>
    request<any[]>(`/projects/${projectId}/requirements/${id}/relationships`),
  update: (
    projectId: number,
    id: number,
    data: {
      statement?: string
      category?: string
      priority?: string
      status?: string
      user_notes?: string
    }
  ) =>
    request<any>(`/projects/${projectId}/requirements/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),
  delete: (projectId: number, id: number) =>
    request<void>(`/projects/${projectId}/requirements/${id}`, { method: 'DELETE' }),
}

// Findings
export const findingsAPI = {
  list: (
    projectId: number,
    params: {
      finding_type?: string
      severity?: string
      status?: string
      subtype?: string
      search?: string
    } = {}
  ) => request<any[]>(`/projects/${projectId}/findings`, { params }),
  get: (projectId: number, id: number) =>
    request<any>(`/projects/${projectId}/findings/${id}`),
  update: (
    projectId: number,
    id: number,
    data: {
      status?: string
      priority?: string
      user_notes?: string
      resolution_reason?: string
    }
  ) =>
    request<any>(`/projects/${projectId}/findings/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),
  history: (projectId: number, id: number) =>
    request<any[]>(`/projects/${projectId}/findings/${id}/history`),
  getSummary: (projectId: number) =>
    request<any>(`/projects/${projectId}/findings/summary`),
}

// Risks
export const risksAPI = {
  list: (
    projectId: number,
    params: { severity?: string; category?: string; resolution_status?: string } = {}
  ) => request<any[]>(`/projects/${projectId}/risks`, { params }),
  get: (projectId: number, id: number) =>
    request<any>(`/projects/${projectId}/risks/${id}`),
  update: (
    projectId: number,
    id: number,
    data: { resolution_status?: string; priority?: string; user_notes?: string }
  ) =>
    request<any>(`/projects/${projectId}/risks/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),
  getMatrix: (projectId: number) => request<any>(`/projects/${projectId}/risks/matrix`),
  getSummary: (projectId: number) => request<any>(`/projects/${projectId}/risks/summary`),
}

// Relationships
export const relationshipsAPI = {
  list: (projectId: number, params: { rel_type?: string; status?: string } = {}) =>
    request<any[]>(`/projects/${projectId}/relationships`, { params }),
  summary: (projectId: number) =>
    request<any>(`/projects/${projectId}/relationships/summary`),
  update: (projectId: number, id: number, data: { status?: string; rel_type?: string }) =>
    request<any>(`/projects/${projectId}/relationships/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),
}

// Quality
export const qualityAPI = {
  get: (projectId: number) => request<any>(`/projects/${projectId}/quality`),
  history: (projectId: number) => request<any[]>(`/projects/${projectId}/quality/history`),
}

// Reports
export const reportsAPI = {
  list: (projectId: number) => request<any[]>(`/projects/${projectId}/reports`),
  generate: (projectId: number, reportType = 'full') =>
    request<any>(`/projects/${projectId}/reports?report_type=${reportType}`, {
      method: 'POST',
    }),
  download: (projectId: number, reportId: number) => {
    const token = getToken()
    return fetch(`${API_BASE}/projects/${projectId}/reports/${reportId}/download`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    }).then((res) => {
      if (!res.ok) throw new Error('Download failed')
      return res.blob()
    })
  },
}

export { getToken, setToken, clearToken }
