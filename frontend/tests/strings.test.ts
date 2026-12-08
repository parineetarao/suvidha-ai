import { describe, expect, it } from 'vitest'
import { S, g, gf, type Lang } from '@/lib/strings'

const LANGS: Lang[] = ['hi-IN', 'mr-IN', 'en-IN', 'ta-IN', 'te-IN', 'kn-IN', 'ml-IN', 'bn-IN', 'gu-IN', 'pa-IN']

describe('Full mode text', () => {
  it('has every text in all 10 languages', () => {
    const missing: string[] = []
    const check = (path: string, v: any) => {
      if (v['en-IN'] === undefined) return Object.entries(v).forEach(([k, x]) => check(`${path}.${k}`, x))
      for (const l of LANGS) if (!v[l]) missing.push(`${path} ${l}`)
    }
    Object.entries(S.full).forEach(([k, v]) => check(k, v))
    expect(missing).toEqual([])
  })
  it('fills a number into a template in every language', () => {
    for (const l of LANGS) expect(gf(S.full.schemesFound as any, l, 7)).toContain('7')
  })
  it('uses the chosen language, not English', () => {
    for (const l of LANGS.filter((x) => x !== 'en-IN')) expect(g(S.full.loginBtn, l)).not.toBe(g(S.full.loginBtn, 'en-IN'))
  })
})
