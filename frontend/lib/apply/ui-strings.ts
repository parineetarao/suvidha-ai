/**
 * The fixed texts of the application-preparation flow.
 *
 * English is bundled (ui-strings.en.json, the same file as backend/app/services/apply_ui_strings.json).
 * Other languages come from POST /schemes/ui-strings, once per language, and are cached in
 * localStorage under the language and the registry version. The texts are not personal data, and
 * the request carries the language code and nothing else.
 */
import { useEffect, useMemo, useState } from 'react'
import type { Lang } from '@/lib/strings'
import { fetchUiStrings } from './api'
import english from './ui-strings.en.json'

export type UiKey = keyof typeof english
export type UiVars = Record<string, string | number>
export type Translate = (key: UiKey, vars?: UiVars) => string

const EN: Record<string, string> = english
const CACHE_PREFIX = 'suvidha.apply.ui.'
const PLACEHOLDER = /\{(\w+)\}/g

const placeholders = (text: string) => [...text.matchAll(PLACEHOLDER)].map((m) => m[1]).sort().join(',')

/**
 * The text for a key. A translation is used only when it keeps the placeholders of the English
 * text. A key that is not in the registry is a bug: it throws outside production, and in
 * production shows nothing rather than the raw key.
 */
export function resolveString(translated: Record<string, string> | undefined, key: string, vars: UiVars = {}): string {
  const source = EN[key]
  if (source === undefined) {
    if (process.env.NODE_ENV !== 'production') throw new Error(`UI string "${key}" is not in ui-strings.en.json`)
    return ''
  }
  const candidate = translated?.[key]
  const text = candidate && placeholders(candidate) === placeholders(source) ? candidate : source
  return text.replace(PLACEHOLDER, (_, name: string) => String(vars[name] ?? ''))
}

/** The version the backend reports for the same registry: sha256 of the sorted English texts. */
export async function registryVersion(): Promise<string | undefined> {
  if (typeof crypto === 'undefined' || !crypto.subtle) return undefined
  const joined = Object.values(EN).sort((a, b) => (a < b ? -1 : a > b ? 1 : 0)).join('')
  const digest = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(joined))
  return [...new Uint8Array(digest)].map((b) => b.toString(16).padStart(2, '0')).join('').slice(0, 16)
}

type StringStore = Pick<Storage, 'getItem' | 'setItem' | 'removeItem' | 'key' | 'length'>

export function readCachedStrings(store: StringStore, lang: string, version: string): Record<string, string> | undefined {
  try {
    const parsed = JSON.parse(store.getItem(`${CACHE_PREFIX}${lang}.${version}`) ?? 'null')
    return parsed && typeof parsed === 'object' ? parsed : undefined
  } catch {
    return undefined
  }
}

/** Keeps one version per language. */
export function writeCachedStrings(store: StringStore, lang: string, version: string, strings: Record<string, string>): void {
  try {
    const stale: string[] = []
    for (let i = 0; i < store.length; i++) {
      const key = store.key(i)
      if (key?.startsWith(`${CACHE_PREFIX}${lang}.`)) stale.push(key)
    }
    for (const key of stale) store.removeItem(key)
    store.setItem(`${CACHE_PREFIX}${lang}.${version}`, JSON.stringify(strings))
  } catch {
    // quota or private mode: the texts are fetched again next time
  }
}

const inFlight = new Map<Lang, Promise<Record<string, string>>>()

/** One request per language for the life of the page, whatever the number of callers. */
function loadStrings(lang: Lang): Promise<Record<string, string>> {
  let job = inFlight.get(lang)
  if (!job) {
    job = (async () => {
      const version = await registryVersion()
      const cached = version && readCachedStrings(window.localStorage, lang, version)
      if (cached) return cached
      const res = await fetchUiStrings(lang)
      writeCachedStrings(window.localStorage, lang, res.version, res.strings)
      return res.strings
    })()
    inFlight.set(lang, job)
    job.catch(() => inFlight.delete(lang)) // a later visit may try again
  }
  return job
}

/** `t(key, vars)` in the given language. English is shown at once, and stays if the request fails. */
export function useApplyStrings(lang: Lang): Translate {
  const [loaded, setLoaded] = useState<{ lang: Lang; strings: Record<string, string> }>()

  useEffect(() => {
    if (lang === 'en-IN') return
    let current = true
    loadStrings(lang).then(
      (strings) => {
        if (current) setLoaded({ lang, strings })
      },
      () => {}, // English stays
    )
    return () => {
      current = false
    }
  }, [lang])

  return useMemo(() => {
    const strings = loaded?.lang === lang ? loaded.strings : undefined
    return (key, vars) => resolveString(strings, key, vars)
  }, [lang, loaded])
}
