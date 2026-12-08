import { afterEach, describe, expect, it, vi } from 'vitest'
import { PICKER_LANGUAGES, UI_LANGUAGES, loadSavedLanguage, toPickerLanguage, toVoiceLanguage } from '@/lib/voice'

describe('toVoiceLanguage', () => {
  it('maps UI languages to the codes the server takes', () => {
    expect(['en-IN', 'hi-IN', 'mr-IN', 'gu-IN'].map(toVoiceLanguage)).toEqual(['en', 'hi', 'mr', 'gu'])
  })
  it('falls back to Hindi for a language the server does not know', () => {
    expect(toVoiceLanguage('fr-FR')).toBe('hi')
  })
})

describe('language pickers', () => {
  afterEach(() => vi.unstubAllGlobals())

  it('show all ten languages', () => {
    expect(PICKER_LANGUAGES.map((l) => l.code).sort()).toEqual(['bn-IN', 'en-IN', 'gu-IN', 'hi-IN', 'kn-IN', 'ml-IN', 'mr-IN', 'pa-IN', 'ta-IN', 'te-IN'])
    expect(UI_LANGUAGES.filter((l) => !l.inPicker)).toEqual([])
  })
  it('keep any shown language, and refuse an unknown code', () => {
    expect(toPickerLanguage('gu-IN')).toBe('gu-IN')
    expect(toPickerLanguage('ta-IN')).toBe('ta-IN')
    expect(toPickerLanguage('fr-FR')).toBeNull()
    expect(toPickerLanguage(null)).toBeNull()
  })
  it('load a saved language', () => {
    const saved = (value: string | null) => vi.stubGlobal('window', { localStorage: { getItem: () => value } })
    saved('pa-IN')
    expect(loadSavedLanguage()).toBe('pa-IN')
    saved('mr-IN')
    expect(loadSavedLanguage()).toBe('mr-IN')
    saved(null)
    expect(loadSavedLanguage()).toBeNull()
  })
})
