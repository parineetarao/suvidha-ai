/**
 * Where the application-preparation flow keeps its state: sessionStorage only, so it ends with the
 * tab, and with an idle limit of 30 minutes. Everything is under one prefix, so one call wipes it.
 *
 * Nothing here ever holds an image, document text or a full ID number (see toDocState in state.ts).
 */
export const IDLE_TTL_MS = 30 * 60 * 1000
export const SESSION_PREFIX = 'suvidha.apply.'
const ACTIVE_KEY = `${SESSION_PREFIX}active`

export type KeyValueStore = Pick<Storage, 'getItem' | 'setItem' | 'removeItem' | 'key' | 'length'>

function browserStore(): KeyValueStore | undefined {
  try {
    return typeof window === 'undefined' ? undefined : window.sessionStorage
  } catch {
    return undefined // storage blocked: the flow then works from memory only
  }
}

/** Removes everything the flow stored. */
export function clearApplySession(store = browserStore()): void {
  if (!store) return
  try {
    const keys: string[] = []
    for (let i = 0; i < store.length; i++) {
      const key = store.key(i)
      if (key?.startsWith(SESSION_PREFIX)) keys.push(key)
    }
    for (const key of keys) store.removeItem(key)
  } catch {
    // nothing to clear when storage is unavailable
  }
}

/** Milliseconds until the stored state expires; 0 when it already has, or when there is none. */
export function msUntilExpiry(store = browserStore(), now = Date.now()): number {
  try {
    const last = Number(store?.getItem(ACTIVE_KEY))
    return last > 0 ? Math.max(0, last + IDLE_TTL_MS - now) : 0
  } catch {
    return 0
  }
}

/** Wipes the state if it has been idle too long. Returns true when it was wiped. */
export function expireIfIdle(store = browserStore(), now = Date.now()): boolean {
  if (!store) return false
  try {
    if (store.getItem(ACTIVE_KEY) === null || msUntilExpiry(store, now) > 0) return false
  } catch {
    return false
  }
  clearApplySession(store)
  return true
}

/** Marks the flow as in use now. Does nothing when there is no state to keep alive. */
export function touchApplySession(store = browserStore(), now = Date.now()): void {
  try {
    if (store && store.getItem(ACTIVE_KEY) !== null && !expireIfIdle(store, now)) store.setItem(ACTIVE_KEY, String(now))
  } catch {
    // ignore
  }
}

export function readApplySession<T>(name: string, store = browserStore(), now = Date.now()): T | null {
  if (!store || expireIfIdle(store, now)) return null
  try {
    const raw = store.getItem(SESSION_PREFIX + name)
    return raw === null ? null : (JSON.parse(raw) as T)
  } catch {
    return null
  }
}

export function writeApplySession(name: string, value: unknown, store = browserStore(), now = Date.now()): void {
  if (!store) return
  try {
    expireIfIdle(store, now)
    store.setItem(SESSION_PREFIX + name, JSON.stringify(value))
    store.setItem(ACTIVE_KEY, String(now))
  } catch {
    // quota or private mode: the flow keeps working from memory
  }
}
