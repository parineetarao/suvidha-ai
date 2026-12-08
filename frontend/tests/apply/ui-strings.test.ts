import { readdirSync, readFileSync } from 'node:fs'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { describe, expect, it } from 'vitest'
import { DOC_LOCATIONS } from '@/lib/apply/doc-locations'
import { readCachedStrings, registryVersion, resolveString, writeCachedStrings } from '@/lib/apply/ui-strings'
import english from '@/lib/apply/ui-strings.en.json'

const root = fileURLToPath(new URL('../..', import.meta.url))
const registry: Record<string, string> = english

function sources(dir: string): string[] {
  return readdirSync(join(root, dir), { withFileTypes: true }).flatMap((entry) => {
    const path = `${dir}/${entry.name}`
    if (entry.isDirectory()) return sources(path)
    return /\.tsx?$/.test(entry.name) ? [path] : []
  })
}
const FILES = ['components/apply', 'lib/apply', 'app/apply'].flatMap(sources)
const code = FILES.map((file) => readFileSync(join(root, file), 'utf8')).join('\n')

describe('registry', () => {
  it('is the same file as the backend registry', () => {
    const backend = JSON.parse(readFileSync(join(root, '../backend/app/services/apply_ui_strings.json'), 'utf8'))
    expect(backend).toEqual(registry)
    expect(Object.keys(backend)).toEqual(Object.keys(registry))
  })

  it('keeps to the limits the endpoint enforces', () => {
    for (const [key, text] of Object.entries(registry)) {
      expect(key).toMatch(/^[a-z][a-z0-9_]*(\.[a-z0-9_]+)+$/)
      expect(key.length).toBeLessThanOrEqual(64)
      expect(text.trim().length).toBeGreaterThan(0)
      expect(text.length).toBeLessThanOrEqual(400)
    }
    expect(Object.keys(registry).length).toBeLessThanOrEqual(400)
  })

  it('never claims a document is verified or genuine, and never claims to submit', () => {
    for (const text of Object.values(registry)) {
      expect(text).not.toMatch(/verif|genuine|authentic/i)
      expect(text).not.toMatch(/\bwe (will )?(submit|apply)\b/i)
    }
    expect(registry['consent.no_authority']).toMatch(/UIDAI/)
    expect(registry['pack.disclaimer']).toMatch(/not an official form/)
  })
})

describe('keys used in code', () => {
  const called = [...code.matchAll(/\bt\(\s*'([^']+)'/g)].map((m) => m[1])
  const literals = [...code.matchAll(/'([a-z][a-z0-9_]*\.[a-z0-9_]+)'/g)].map((m) => m[1])

  it('finds the calls', () => {
    expect(called.length).toBeGreaterThan(100)
  })

  it('every t() key is in the registry', () => {
    expect([...new Set(called)].filter((key) => !(key in registry))).toEqual([])
  })

  it('every key held in a table is in the registry', () => {
    const prefixes = new Set(Object.keys(registry).map((key) => key.split('.')[0]))
    const tableKeys = literals.filter((key) => prefixes.has(key.split('.')[0]) && !/\.(tsx?|json|css)$/.test(key))
    expect([...new Set(tableKeys)].filter((key) => !(key in registry))).toEqual([])
    expect(Object.values(DOC_LOCATIONS).filter((key) => !(key in registry))).toEqual([])
  })

  it('every registry key is used', () => {
    const used = new Set(literals)
    expect(Object.keys(registry).filter((key) => !used.has(key))).toEqual([])
  })

  it('no t() call takes a key built at run time', () => {
    expect([...code.matchAll(/\bt\(\s*[`"]/g)]).toEqual([])
  })
})

describe('resolveString', () => {
  it('uses the translation, then English', () => {
    expect(resolveString({ 'nav.back': 'पीछे' }, 'nav.back')).toBe('पीछे')
    expect(resolveString({}, 'nav.back')).toBe('Back')
    expect(resolveString(undefined, 'nav.back')).toBe('Back')
  })

  it('fills placeholders, and refuses a translation that lost one', () => {
    expect(resolveString(undefined, 'docs.progress', { done: 2, total: 5 })).toBe('2 of 5 documents done')
    expect(resolveString({ 'docs.progress': '{total} में से {done} पूरे' }, 'docs.progress', { done: 2, total: 5 })).toBe('5 में से 2 पूरे')
    expect(resolveString({ 'docs.progress': '{done} पूरे' }, 'docs.progress', { done: 2, total: 5 })).toBe('2 of 5 documents done')
  })

  it('throws for a key that is not in the registry, and never returns the key', () => {
    expect(() => resolveString({ 'no.such_key': 'x' }, 'no.such_key')).toThrow(/no\.such_key/)
    const env = process.env as Record<string, string | undefined>
    const before = env.NODE_ENV
    env.NODE_ENV = 'production'
    try {
      expect(resolveString(undefined, 'no.such_key')).toBe('')
    } finally {
      env.NODE_ENV = before
    }
  })
})

describe('cache', () => {
  const store = () => {
    const map = new Map<string, string>()
    return {
      map,
      get length() { return map.size },
      key: (i: number) => [...map.keys()][i] ?? null,
      getItem: (k: string) => map.get(k) ?? null,
      setItem: (k: string, v: string) => void map.set(k, v),
      removeItem: (k: string) => void map.delete(k),
    }
  }

  it('is keyed by language and version, one version per language', () => {
    const s = store()
    writeCachedStrings(s, 'hi-IN', 'v1', { 'nav.back': 'पीछे' })
    writeCachedStrings(s, 'mr-IN', 'v1', { 'nav.back': 'मागे' })
    expect(readCachedStrings(s, 'hi-IN', 'v1')).toEqual({ 'nav.back': 'पीछे' })
    expect(readCachedStrings(s, 'hi-IN', 'v2')).toBeUndefined()
    writeCachedStrings(s, 'hi-IN', 'v2', { 'nav.back': 'वापस' })
    expect([...s.map.keys()].sort()).toEqual(['suvidha.apply.ui.hi-IN.v2', 'suvidha.apply.ui.mr-IN.v1'])
  })

  it('computes the version the backend reports', async () => {
    expect(await registryVersion()).toMatch(/^[0-9a-f]{16}$/)
  })
})
