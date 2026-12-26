// In dev, Vite proxies /api → localhost:8000.
// In production, VITE_API_URL is set to the deployed backend base URL.
const BASE = (import.meta.env.VITE_API_URL ?? '') + '/api'
const ROOT = import.meta.env.VITE_API_URL ?? ''

// ── In-memory access token ────────────────────────────────────────────────────
// Never stored in localStorage or cookies — lives only in React module scope.
// XSS cannot read it; gone on tab close (fine — refresh cookie re-hydrates it).
let _accessToken: string | null = null

export function setAccessToken(token: string | null): void {
  _accessToken = token
}

export function getAccessToken(): string | null {
  return _accessToken
}

// ── Silent refresh (deduped) ──────────────────────────────────────────────────
let _refreshPromise: Promise<boolean> | null = null

async function attemptTokenRefresh(): Promise<boolean> {
  if (_refreshPromise) return _refreshPromise
  _refreshPromise = (async () => {
    try {
      const res = await fetch(`${BASE}/auth/refresh`, {
        method: 'POST',
        credentials: 'include', // sends httpOnly refresh cookie automatically
        headers: { 'Content-Type': 'application/json' },
      })
      if (!res.ok) {
        _accessToken = null
        return false
      }
      const data = await res.json()
      _accessToken = data.access_token
      return true
    } catch {
      _accessToken = null
      return false
    } finally {
      _refreshPromise = null
    }
  })()
  return _refreshPromise
}

// ── Core request function ─────────────────────────────────────────────────────
type Method = 'GET' | 'POST' | 'PUT' | 'DELETE' | 'PATCH'

/** FastAPI sends a string for its own errors and a list for validation errors. */
async function errorText(res: Response): Promise<string> {
  const { detail } = await res.json().catch(() => ({ detail: '' }))
  if (Array.isArray(detail)) return String(detail[0]?.msg ?? 'Check the form').replace(/^Value error, /, '')
  if (res.status === 429) return 'Too many tries. Wait a minute and try again.'
  return detail || 'Something went wrong. Try again.'
}

const OFFLINE = 'Could not reach Fincura. Check your connection and try again.'

async function request<T>(method: Method, path: string, body?: unknown): Promise<T> {
  const makeHeaders = (): Record<string, string> => {
    const h: Record<string, string> = { 'Content-Type': 'application/json' }
    if (_accessToken) h['Authorization'] = `Bearer ${_accessToken}`
    return h
  }

  // Only reads are retried: repeating a POST after a lost reply could add the same expense twice
  const retries = method === 'GET' ? 3 : 0
  let refreshed = false

  for (let attempt = 0; attempt <= retries; attempt++) {
    let res: Response
    try {
      res = await fetch(`${BASE}${path}`, {
        method,
        headers: makeHeaders(),
        credentials: 'include', // needed for cookie on refresh path
        body: body !== undefined ? JSON.stringify(body) : undefined,
      })
    } catch {
      if (attempt < retries) {
        await new Promise(r => setTimeout(r, 1000 * Math.pow(2, attempt)))
        continue
      }
      throw new Error(OFFLINE)
    }

    // Expired access token: refresh once and repeat. Sign-in itself also answers 401, for a wrong password.
    if (res.status === 401 && !refreshed && !/^\/auth\/(login|register|refresh)/.test(path)) {
      refreshed = await attemptTokenRefresh()
      if (refreshed) { attempt--; continue }
      window.location.href = '/login'
      throw new Error('Session expired')
    }

    if (!res.ok) {
      if (res.status >= 500 && attempt < retries) {
        await new Promise(r => setTimeout(r, 1000 * Math.pow(2, attempt)))
        continue
      }
      throw new Error(await errorText(res))
    }

    if (res.status === 204 || res.status === 205) return undefined as T
    return res.json() as Promise<T>
  }
  throw new Error('Request failed after retries')
}

// ── Health ping (used on cold-start splash) ───────────────────────────────────
export async function pingBackend(timeoutMs = 60_000): Promise<boolean> {
  const url = `${ROOT}/health`
  const deadline = Date.now() + timeoutMs
  while (Date.now() < deadline) {
    try {
      const res = await fetch(url, { signal: AbortSignal.timeout(8000) })
      if (res.ok) return true
    } catch {
      // still waking up
    }
    await new Promise(r => setTimeout(r, 3000))
  }
  return false
}

/** For bodies and replies that are not JSON. */
async function authorised(path: string, init: RequestInit): Promise<Response> {
  const send = () => fetch(`${BASE}${path}`, {
    ...init, credentials: 'include', headers: { Authorization: `Bearer ${_accessToken ?? ''}` },
  }).catch(() => { throw new Error(OFFLINE) })
  let res = await send()
  if (res.status === 401) {
    if (!(await attemptTokenRefresh())) { window.location.href = '/login'; throw new Error('Session expired') }
    res = await send()
  }
  if (!res.ok) throw new Error(await errorText(res))
  return res
}

export const googleSignInUrl = `${BASE}/auth/google`

export { attemptTokenRefresh }

export const api = {
  get:   <T>(path: string)                  => request<T>('GET', path),
  post:  <T>(path: string, body: unknown)   => request<T>('POST', path, body),
  put:   <T>(path: string, body: unknown)   => request<T>('PUT', path, body),
  patch: <T>(path: string, body: unknown)   => request<T>('PATCH', path, body),
  del:   <T>(path: string)                  => request<T>('DELETE', path),

  /** Upload a FormData payload (e.g. file uploads). Does NOT set Content-Type header. */
  postForm: async <T>(path: string, form: FormData): Promise<T> => {
    const res = await authorised(path, { method: 'POST', body: form })
    return res.json() as Promise<T>
  },

  /** Fetch a file and hand it to the browser to save. */
  download: async (path: string, filename: string): Promise<void> => {
    const res = await authorised(path, {})
    const url = URL.createObjectURL(await res.blob())
    const a = document.createElement('a')
    a.href = url
    a.download = filename
    a.click()
    setTimeout(() => URL.revokeObjectURL(url), 10_000)
  },
}
