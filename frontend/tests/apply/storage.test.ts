import { describe, expect, it } from 'vitest'
import { filterAnalyticsEvent, isPrivatePath } from '@/lib/apply/analytics-filter'
import { clearApplySession, expireIfIdle, IDLE_TTL_MS, msUntilExpiry, readApplySession, touchApplySession, writeApplySession } from '@/lib/apply/session-store'
import { clearTracker, loadTracker, removeTrackerEntry, TRACKER_KEY, TRACKER_LIMIT, upsertTrackerEntry, type TrackerEntry } from '@/lib/apply/tracker'

/** A Storage that is a Map, as the browser's would be. */
function memoryStore(): Storage & { map: Map<string, string> } {
  const map = new Map<string, string>()
  return {
    map,
    get length() { return map.size },
    key: (i: number) => [...map.keys()][i] ?? null,
    getItem: (k: string) => map.get(k) ?? null,
    setItem: (k: string, v: string) => void map.set(k, v),
    removeItem: (k: string) => void map.delete(k),
    clear: () => map.clear(),
  }
}

describe('session store', () => {
  const T0 = 1_800_000_000_000

  it('gives back what was written while the flow is in use', () => {
    const store = memoryStore()
    writeApplySession('common', { facts: { age: '40' } }, store, T0)
    expect(readApplySession('common', store, T0 + IDLE_TTL_MS - 1)).toEqual({ facts: { age: '40' } })
    expect(msUntilExpiry(store, T0 + 60_000)).toBe(IDLE_TTL_MS - 60_000)
  })

  it('wipes everything after 30 idle minutes, on the next read', () => {
    const store = memoryStore()
    store.setItem('suvidha.language', 'hi-IN')
    writeApplySession('common', { a: 1 }, store, T0)
    writeApplySession('scheme.pmkisan', { step: 'documents' }, store, T0)
    expect(IDLE_TTL_MS).toBe(30 * 60 * 1000)
    expect(readApplySession('scheme.pmkisan', store, T0 + IDLE_TTL_MS)).toBeNull()
    expect([...store.map.keys()]).toEqual(['suvidha.language'])
    expect(readApplySession('common', store, T0 + IDLE_TTL_MS + 1)).toBeNull()
  })

  it('counts use of the flow as activity', () => {
    const store = memoryStore()
    writeApplySession('common', { a: 1 }, store, T0)
    touchApplySession(store, T0 + IDLE_TTL_MS - 1000)
    expect(expireIfIdle(store, T0 + IDLE_TTL_MS + 5000)).toBe(false)
    expect(readApplySession('common', store, T0 + IDLE_TTL_MS + 5000)).toEqual({ a: 1 })
    expect(expireIfIdle(store, T0 + 2 * IDLE_TTL_MS)).toBe(true)
    expect(store.map.size).toBe(0)
  })

  it('does not start a session by touching or reading', () => {
    const store = memoryStore()
    touchApplySession(store, T0)
    expect(readApplySession('common', store, T0)).toBeNull()
    expect(store.map.size).toBe(0)
    expect(msUntilExpiry(store, T0)).toBe(0)
  })

  it('"Clear my data" removes every key of the flow and nothing else', () => {
    const store = memoryStore()
    store.setItem('suvidha.language', 'hi-IN')
    for (const name of ['common', 'scheme.a', 'scheme.b', 'search-profile']) writeApplySession(name, { x: 1 }, store, T0)
    clearApplySession(store)
    expect([...store.map.keys()]).toEqual(['suvidha.language'])
  })
})

describe('tracker', () => {
  const entry = (i: number): TrackerEntry => ({ scheme_code: `scheme${i}`, scheme_name: `Scheme ${i}`, date: '2026-01-01', status: 'preparing', reference: '' })

  it('keeps at most 20 entries, newest first', () => {
    const store = memoryStore()
    for (let i = 1; i <= 25; i++) upsertTrackerEntry(entry(i), store)
    const saved = loadTracker(store)
    expect(TRACKER_LIMIT).toBe(20)
    expect(saved).toHaveLength(20)
    expect(saved[0].scheme_code).toBe('scheme25')
    expect(saved.at(-1)!.scheme_code).toBe('scheme6')
  })

  it('replaces the entry of a scheme instead of adding a second one', () => {
    const store = memoryStore()
    upsertTrackerEntry(entry(1), store)
    upsertTrackerEntry(entry(2), store)
    const saved = upsertTrackerEntry({ ...entry(1), status: 'submitted', reference: '  ACK-42  ' }, store)
    expect(saved.map((e) => [e.scheme_code, e.status, e.reference])).toEqual([['scheme1', 'submitted', 'ACK-42'], ['scheme2', 'preparing', '']])
  })

  it('deletes one entry, or all, and leaves no empty key behind', () => {
    const store = memoryStore()
    upsertTrackerEntry(entry(1), store)
    upsertTrackerEntry(entry(2), store)
    expect(removeTrackerEntry('scheme1', store).map((e) => e.scheme_code)).toEqual(['scheme2'])
    clearTracker(store)
    expect(store.getItem(TRACKER_KEY)).toBeNull()
    expect(loadTracker(store)).toEqual([])
  })

  it('holds only the five fields', () => {
    const store = memoryStore()
    upsertTrackerEntry(entry(1), store)
    expect(Object.keys(JSON.parse(store.getItem(TRACKER_KEY)!)[0]).sort()).toEqual(['date', 'reference', 'scheme_code', 'scheme_name', 'status'])
  })
})

describe('analytics filter', () => {
  it('drops every event from the application-preparation pages', () => {
    expect(filterAnalyticsEvent({ type: 'pageview', url: 'https://suvidha.example/apply/pmkisan' })).toBeNull()
    expect(filterAnalyticsEvent({ type: 'event', url: 'https://suvidha.example/apply' })).toBeNull()
    expect(filterAnalyticsEvent({ type: 'pageview', url: '/apply/mmlby?x=1#y' })).toBeNull()
  })

  it('strips the query string and the hash from every other address', () => {
    expect(filterAnalyticsEvent({ type: 'pageview', url: 'https://suvidha.example/full?q=widow+pension+pune&lang=hi-IN#top' })).toEqual({ type: 'pageview', url: 'https://suvidha.example/full' })
    expect(filterAnalyticsEvent({ type: 'event', url: 'https://suvidha.example/simple#name=Test' })).toEqual({ type: 'event', url: 'https://suvidha.example/simple' })
    expect(filterAnalyticsEvent({ type: 'pageview', url: 'https://suvidha.example/' })).toEqual({ type: 'pageview', url: 'https://suvidha.example/' })
  })

  it('knows which pages render no analytics at all', () => {
    expect(['/apply', '/apply/pmkisan'].map(isPrivatePath)).toEqual([true, true])
    expect(['/', '/full', '/applications', null].map(isPrivatePath)).toEqual([false, false, false, false])
  })
})
