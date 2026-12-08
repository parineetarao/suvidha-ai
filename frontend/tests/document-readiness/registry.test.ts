import { readFileSync } from 'node:fs'
import { describe, expect, it } from 'vitest'
import { classifyLabel, detectDocumentType, DOCUMENT_REGISTRY } from '@/lib/document-readiness/document-registry'
import { CHECK_LABELS, ISSUE_TEXTS, QUALITY_TIPS, RESULT_TEXTS } from '@/lib/document-readiness/issue-texts'
import { documentsRequiredToRefs } from '@/lib/document-readiness/requirements'
import { DR } from '@/lib/document-readiness/translations'
import { DOCUMENT_TYPES } from '@/lib/document-readiness/types'

const LANGS = ['en-IN', 'hi-IN', 'mr-IN', 'ta-IN', 'te-IN', 'kn-IN', 'ml-IN', 'bn-IN', 'gu-IN', 'pa-IN'] as const
const LABELS = [
  'Aadhaar Card', 'Udyog Aadhaar', 'PAN card', 'Bank Passbook copy', 'Bank account linked with Aadhaar', 'Cancelled cheque', 'Income certificate',
  'Caste certificate (if applicable)', 'Domicile certificate', 'Residence proof', 'BPL Ration card', 'Birth certificate', 'Age proof',
  'School leaving certificate', '7/12 land extract', 'UDID card', 'Death certificate of husband', 'Marriage certificate', 'Mark sheet of class 10',
  'Marksheet', 'Bonafide certificate', 'Admission letter', 'Fee receipt', 'Voter ID', 'Driving License', 'Passport', 'Passport size photo',
  'Mobile number', 'MGNREGA Job card', 'e-Shram card', 'Anything',
]

const backend = (file: string) => readFileSync(new URL(`../../../backend/app/${file}`, import.meta.url), 'utf8')

describe('backend alignment', () => {
  const block = backend('api/v1/scheme_kit.py').match(/_DOC_TYPES = \[[\s\S]*?\n\]\]/)![0]
  const rules = [...block.matchAll(/\("(\w+)", r"(.*)"\)/g)].map((m) => [m[1], m[2]])

  it('knows every type id the backend classifier returns', () => {
    expect(rules.length).toBeGreaterThan(15)
    expect(rules.map(([id]) => id).filter((id) => !(id in DOCUMENT_REGISTRY))).toEqual([])
  })

  it('classifies labels as the backend does', () => {
    const python = (label: string) => rules.find(([, re]) => new RegExp(re, 'i').test(label))?.[0] ?? 'other'
    for (const label of LABELS) expect([label, classifyLabel(label)]).toEqual([label, python(label)])
  })

  it('has the same id list', () => {
    const list = backend('services/document_types.py').match(/DOCUMENT_TYPES = \(([\s\S]*?)\n\)/)![1]
    expect([...list.matchAll(/"(\w+)"/g)].map((m) => m[1])).toEqual([...DOCUMENT_TYPES])
  })
})

describe('registry', () => {
  it('has one complete entry per type', () => {
    expect(Object.keys(DOCUMENT_REGISTRY).sort()).toEqual([...DOCUMENT_TYPES].sort())
    for (const type of DOCUMENT_TYPES) for (const lang of LANGS) expect(DOCUMENT_REGISTRY[type].labels[lang], `${type} ${lang}`).toBeTruthy()
  })

  it('keeps Hindi and Marathi keywords as real Devanagari', () => {
    for (const { keywords, negative } of Object.values(DOCUMENT_REGISTRY)) {
      for (const [word] of [...keywords, ...negative]) expect(word).toMatch(/^[\x20-\x7eऀ-ॿ‌‍]+$/)
    }
  })

  const SAMPLES = {
    aadhaar: 'Unique Identification Authority of India\nAadhaar',
    pan_card: 'INCOME TAX DEPARTMENT\nPermanent Account Number Card\nABCPU1234F',
    voter_id: 'Election Commission of India\nElector Photo Identity Card',
    caste_certificate: 'जाति प्रमाण पत्र\nअनुसूचित जाति',
    income_certificate: 'INCOME CERTIFICATE\nannual income from all sources\nTehsildar',
  } as const
  const types = Object.keys(SAMPLES) as (keyof typeof SAMPLES)[]

  it.each(types)('recognises %s, and as a wrong document everywhere else', (type) => {
    for (const expected of types) {
      expect(detectDocumentType(SAMPLES[type], expected)).toMatchObject({ detectedType: type, typeMatch: type === expected ? 'match' : 'mismatch' })
    }
  })

  it('survives a few misread letters', () => {
    expect(detectDocumentType('1NCOME TAX DEPARTMEMT\nPermanemt Account Nurnber', 'aadhaar').detectedType).toBe('pan_card')
  })

  it('accepts any document that proves age', () => {
    expect(detectDocumentType(SAMPLES.pan_card, 'age_proof')).toMatchObject({ detectedType: 'pan_card', typeMatch: 'match' })
  })

  it('does not guess from unrelated text', () => {
    const r = detectDocumentType('Shopping list milk bread rice and sugar', 'aadhaar')
    expect([r.detectedType, r.typeMatch]).toEqual([undefined, 'unknown'])
  })

  it('maps scheme requirements once per type', () => {
    expect(documentsRequiredToRefs(['Aadhaar Card', 'aadhaar of spouse', 'pan_card']).map((r) => r.type)).toEqual(['aadhaar', 'pan_card'])
  })
})

describe('texts', () => {
  it('has fixes, tips, check names and results in all 10 languages', () => {
    const dicts = [
      ...Object.values(ISSUE_TEXTS).map((t) => t.fix), ...Object.values(QUALITY_TIPS), ...Object.values(CHECK_LABELS), ...Object.values(RESULT_TEXTS),
    ]
    // IFSC-style identical strings are fine; a missing one is not.
    for (const dict of dicts) for (const lang of LANGS) expect(dict[lang], `${dict['en-IN']} ${lang}`).toBeTruthy()
  })

  it('never calls a document verified or genuine', () => {
    // purposeStatement is the one text that uses the words, to say the app does not do this.
    const all = JSON.stringify({ ...DR, common: { ...DR.common, purposeStatement: null } })
    expect(all).not.toMatch(/verified|genuine|सत्यापित/i)
  })
})
