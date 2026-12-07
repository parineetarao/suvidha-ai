/**
 * Shared fetch wrapper for the citizen-facing backend endpoints
 * (applications, documents, voice, csc, users, auth).
 *
 * Auth model (matches backend/app/api/v1/auth.py):
 * - The short-lived access token lives in memory only (never localStorage).
 * - The refresh token is an httpOnly cookie scoped to /api/v1/auth, so every
 *   request is sent with `credentials: "include"` for the browser to store
 *   and send it.
 * - On a 401 the client calls POST /auth/refresh once, then retries the
 *   original request with the new access token.
 */

/** Single source of truth for the backend URL — import this, don't redeclare it. */
export const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1"

let currentAccessToken: string | null = null

export function setAccessToken(token: string | null) {
  currentAccessToken = token
}

export function getAccessToken(): string | null {
  return currentAccessToken
}

export class ApiError extends Error {
  status: number
  detail: unknown
  constructor(status: number, detail: unknown) {
    super(typeof detail === "string" ? detail : `Request failed with status ${status}`)
    this.status = status
    this.detail = detail
  }
}

export function authHeaders(): Record<string, string> {
  return currentAccessToken ? { Authorization: `Bearer ${currentAccessToken}` } : {}
}

async function parseErrorDetail(res: Response): Promise<unknown> {
  try {
    const body = await res.json()
    return body?.detail ?? body
  } catch {
    return res.statusText
  }
}

export interface RefreshResult {
  /** New access token, or null if none could be obtained. */
  token: string | null
  /**
   * True only when the server rejected the session (401/403): it is really
   * over. False on 5xx / network errors — a server hiccup, so callers
   * should keep the user signed in and try again on the next request.
   */
  sessionExpired: boolean
}

// Concurrent 401s share one refresh call instead of racing (each refresh
// rotates the cookie, so parallel refreshes would invalidate each other).
let refreshInFlight: Promise<RefreshResult> | null = null

/** Exchanges the httpOnly refresh cookie for a new access token. */
export function refreshAccessToken(): Promise<RefreshResult> {
  if (!refreshInFlight) {
    refreshInFlight = (async (): Promise<RefreshResult> => {
      try {
        const res = await fetch(`${API_BASE_URL}/auth/refresh`, {
          method: "POST",
          credentials: "include",
        })
        if (res.status === 401 || res.status === 403) {
          setAccessToken(null)
          return { token: null, sessionExpired: true }
        }
        if (!res.ok) return { token: null, sessionExpired: false }
        const body = (await res.json()) as { access_token: string }
        setAccessToken(body.access_token)
        return { token: body.access_token, sessionExpired: false }
      } catch {
        return { token: null, sessionExpired: false }
      } finally {
        refreshInFlight = null
      }
    })()
  }
  return refreshInFlight
}

// /auth/logout is deliberately NOT here: it requires a valid access token,
// so after the 15-min token expires it must refresh-and-retry, or the
// server never revokes the refresh token.
const NO_REFRESH_PATHS = ["/auth/refresh", "/auth/request-otp", "/auth/verify-otp"]

/**
 * fetch() with auth headers, cookie credentials, one refresh-and-retry on
 * 401, and ApiError on any non-2xx response.
 */
export async function apiFetch(path: string, init: RequestInit = {}): Promise<Response> {
  const send = () =>
    fetch(`${API_BASE_URL}${path}`, {
      ...init,
      credentials: "include",
      headers: { ...(init.headers as Record<string, string> | undefined), ...authHeaders() },
    })

  const hadToken = currentAccessToken !== null
  let res = await send()
  // 401 = token expired/invalid. 403 with no token = FastAPI's HTTPBearer
  // rejecting a missing header, which happens when a page fires requests
  // on load before AuthProvider has restored the session from the cookie.
  const authFailed = res.status === 401 || (res.status === 403 && !hadToken)
  if (authFailed && !NO_REFRESH_PATHS.includes(path) && (await refreshAccessToken()).token) {
    res = await send()
  }
  if (!res.ok) throw new ApiError(res.status, await parseErrorDetail(res))
  return res
}

async function json<T>(res: Response): Promise<T> {
  if (res.status === 204) return undefined as T
  return res.json() as Promise<T>
}

function jsonInit(method: string, body?: unknown): RequestInit {
  return {
    method,
    headers: { "Content-Type": "application/json" },
    body: body !== undefined ? JSON.stringify(body) : undefined,
  }
}

export async function apiGet<T>(path: string): Promise<T> {
  return json<T>(await apiFetch(path))
}

export async function apiPost<T>(path: string, body?: unknown): Promise<T> {
  return json<T>(await apiFetch(path, jsonInit("POST", body)))
}

export async function apiPostForm<T>(path: string, formData: FormData): Promise<T> {
  return json<T>(await apiFetch(path, { method: "POST", body: formData }))
}

export async function apiPatch<T>(path: string, body?: unknown): Promise<T> {
  return json<T>(await apiFetch(path, jsonInit("PATCH", body)))
}

export async function apiPut<T>(path: string, body?: unknown): Promise<T> {
  return json<T>(await apiFetch(path, jsonInit("PUT", body)))
}

export async function apiDelete(path: string): Promise<void> {
  await apiFetch(path, { method: "DELETE" })
}
