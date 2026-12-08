/**
 * The opt-in application tracker. It is the one part of the flow kept in localStorage, because it
 * has to outlive the tab. It holds the scheme, a date, a status and a reference number the user
 * typed; nothing from the profile or the documents. Nothing is written until the user adds an entry.
 */
export const TRACKER_KEY = 'suvidha.apply.tracker'
export const TRACKER_LIMIT = 20

export const TRACKER_STATUSES = ['preparing', 'docs_pending', 'submitted', 'under_review', 'approved', 'rejected'] as const
export type TrackerStatus = (typeof TRACKER_STATUSES)[number]

export interface TrackerEntry {
  scheme_code: string
  scheme_name: string
  /** ISO date (day only). */
  date: string
  status: TrackerStatus
  /** Typed by the user from the portal's acknowledgement. Stays on this device. */
  reference: string
}

type TrackerStore = Pick<Storage, 'getItem' | 'setItem' | 'removeItem'>

function browserStore(): TrackerStore | undefined {
  try {
    return typeof window === 'undefined' ? undefined : window.localStorage
  } catch {
    return undefined
  }
}

export function loadTracker(store = browserStore()): TrackerEntry[] {
  try {
    const parsed = JSON.parse(store?.getItem(TRACKER_KEY) ?? '[]')
    return Array.isArray(parsed) ? parsed.slice(0, TRACKER_LIMIT) : []
  } catch {
    return []
  }
}

function save(entries: TrackerEntry[], store: TrackerStore | undefined): TrackerEntry[] {
  try {
    if (entries.length) store?.setItem(TRACKER_KEY, JSON.stringify(entries))
    else store?.removeItem(TRACKER_KEY)
  } catch {
    // quota or private mode: the list lasts for this page only
  }
  return entries
}

/** Adds or replaces the entry of a scheme. Newest first; the oldest entries beyond the limit are dropped. */
export function upsertTrackerEntry(entry: TrackerEntry, store = browserStore()): TrackerEntry[] {
  const clean = { ...entry, reference: entry.reference.trim().slice(0, 40) }
  const rest = loadTracker(store).filter((e) => e.scheme_code !== entry.scheme_code)
  return save([clean, ...rest].slice(0, TRACKER_LIMIT), store)
}

export function removeTrackerEntry(schemeCode: string, store = browserStore()): TrackerEntry[] {
  return save(loadTracker(store).filter((e) => e.scheme_code !== schemeCode), store)
}

export function clearTracker(store = browserStore()): void {
  save([], store)
}
