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

  it('show Hindi, English, Marathi and Gujarati only', () => {
    expect(PICKER_LANGUAGES.map((l) => l.code)).toEqual(['hi-IN', 'en-IN', 'mr-IN', 'gu-IN'])
  })
  it('keep the six hidden languages in the one list', () => {
    expect(UI_LANGUAGES.filter((l) => !l.inPicker).map((l) => l.code).sort()).toEqual(['bn-IN', 'kn-IN', 'ml-IN', 'pa-IN', 'ta-IN', 'te-IN'])
  })
  it('keep a shown language, turn a hidden one into Hindi, and refuse an unknown code', () => {
    expect(toPickerLanguage('gu-IN')).toBe('gu-IN')
    expect(toPickerLanguage('ta-IN')).toBe('hi-IN')
    expect(toPickerLanguage('fr-FR')).toBeNull()
    expect(toPickerLanguage(null)).toBeNull()
  })
  it('load a saved hidden language as Hindi', () => {
    const saved = (value: string | null) => vi.stubGlobal('window', { localStorage: { getItem: () => value } })
    saved('pa-IN')
    expect(loadSavedLanguage()).toBe('hi-IN')
    saved('mr-IN')
    expect(loadSavedLanguage()).toBe('mr-IN')
    saved(null)
    expect(loadSavedLanguage()).toBeNull()
  })
})
