// Synthetic documents only.
import { describe, expect, it } from 'vitest'
import type { ApplyKit, KitField } from '@/lib/apply/api'
import { checkConsistency } from '@/lib/apply/consistency'
import { buildAnswerSheet } from '@/lib/apply/pack'
import {
  applySuggestion, EMPTY_COMMON, EMPTY_SCHEME, factsFromSearchProfile, isScannable, maskIdNumbers, suggestionsFromScan, toDocState, toReadinessRequest,
  type SchemeState,
} from '@/lib/apply/state'
import { analyzeText } from '@/lib/document-readiness/analyze-text'
import type { DocumentType } from '@/lib/document-readiness/types'
import { verhoeffCheckDigit } from '@/lib/document-readiness/validators'

const NUMBER = `23456789012${verhoeffCheckDigit('23456789012')}`
const SPACED = NUMBER.replace(/(\d{4})(?=\d)/g, '$1 ')
const AADHAAR = `Government of India
Test Kumar User
DOB: 12/04/1979
Female
${SPACED}
Unique Identification Authority of India
Address: 1 Sample Road, Pune, Maharashtra - 411028`
const PASSBOOK =
  'State Bank of India\nSavings Bank Passbook\nBranch: Hadapsar\nAccount Holder Name: Test K User\nAccount Number: 20394857612\nIFSC: SBIN0001234'
const LAND = 'GOVERNMENT OF MAHARASHTRA\nRECORD OF RIGHTS (7/12 EXTRACT)\nSurvey No. : 214/2\nOwner Name : Other Person\nArea : 1.20 Hectare'
const PAN = 'INCOME TAX DEPARTMENT\nPermanent Account Number Card\nABCPU1234F\nName\nTEST KUMAR USER'

const read = (text: string, documentType: DocumentType) => analyzeText({ text, documentType, ocrConfidence: 90 })

const field = (key: string, type: KitField['type'], options: string[] = [], extra: Partial<KitField> = {}): KitField => ({
  key, type, label: key, label_en: key, why: '', why_en: '', sensitivity: 'normal', can_skip: true,
  options: (type === 'yesno' ? ['yes', 'no'] : options).map((value) => ({ value, label: value.toUpperCase(), label_en: value })),
  ...extra,
})

const KIT: ApplyKit = {
  kit_version: 2, scheme_code: 'demo', scheme_id: '00000000-0000-0000-0000-000000000000', name: 'Demo', name_en: 'Demo', language: 'en',
  archetypes: ['farmer_land'],
  needs: ['state', 'age', 'gender', 'is_bpl', 'education_level'],
  documents: [
    { key: 'doc0', label: 'Aadhaar', label_en: 'Aadhaar', doc_type: 'aadhaar', prefills: ['full_name', 'date_of_birth', 'gender', 'state', 'pincode'] },
    { key: 'doc1', label: 'Passbook', label_en: 'Passbook', doc_type: 'bank_passbook', prefills: ['account_holder_name', 'ifsc', 'bank_name', 'branch'] },
    { key: 'doc2', label: 'Land record', label_en: 'Land record', doc_type: 'land_record', prefills: ['survey_number', 'land_area', 'land_owner_name'] },
    { key: 'doc3', label: 'Mobile number', label_en: 'Mobile number', doc_type: 'mobile_linked', prefills: [] },
    { key: 'doc4', label: 'Affidavit', label_en: 'Affidavit', doc_type: 'something_new', prefills: [] },
  ],
  profile_fields: [
    field('state', 'select', ['Maharashtra', 'Gujarat']), field('age', 'number'), field('gender', 'select', ['female', 'male', 'other']),
    field('is_bpl', 'yesno'), field('education_level', 'select', ['secondary', 'undergraduate']),
  ],
  scheme_questions: [field('survey_number', 'text', [], { group: 'farmer_land' }), field('land_area_acres', 'number', [], { group: 'farmer_land' })],
  groups: { farmer_land: 'Farm details' },
  declarations: [{ key: 'decl0', label: 'A condition', label_en: 'A condition' }],
  steps: [], warning: null, rejection_risks: [],
  portal: { url: null, host: null, is_government_domain: false, is_document: false, source_url: null, myscheme_url: 'https://www.myscheme.gov.in/search' },
  portal_form: null,
  privacy: { sent: [], never_sent: [], stored_on_server: false },
}
const TODAY = new Date(2026, 0, 15)

describe('scan -> suggestion -> profile and answer sheet', () => {
  const result = read(AADHAAR, 'aadhaar')
  const suggestions = suggestionsFromScan(KIT, KIT.documents[0], result, TODAY)
  const byId = Object.fromEntries(suggestions.map((s) => [s.id, s.value]))

  it('suggests only the details the kit lists for the document', () => {
    expect(byId).toEqual({
      'detail:full_name': 'Test Kumar User', 'detail:date_of_birth': '12/04/1979', 'detail:pincode': '411028',
      'fact:gender': 'female', 'fact:state': 'Maharashtra', 'fact:age': '46',
    })
  })

  it('never suggests an ID number', () => {
    for (const text of [AADHAAR, PASSBOOK, PAN]) {
      const type = text === AADHAAR ? 'aadhaar' : text === PASSBOOK ? 'bank_passbook' : 'pan_card'
      const doc = { ...KIT.documents[0], doc_type: type, prefills: ['full_name', 'date_of_birth', 'account_holder_name', 'ifsc', 'bank_name', 'branch', 'father_or_spouse_name'] as const }
      const values = suggestionsFromScan(KIT, { ...doc, prefills: [...doc.prefills] }, read(text, type), TODAY).map((s) => s.value).join(' | ')
      expect(values).not.toMatch(/\d{8,}/)
      expect(values).not.toContain('ABCPU1234F')
    }
  })

  it('uses nothing until the user confirms, and then only that suggestion', () => {
    const scanned: SchemeState = { ...EMPTY_SCHEME, docs: { doc0: toDocState(result) } }
    expect(buildAnswerSheet(KIT, EMPTY_COMMON, scanned).every((row) => row.value === '')).toBe(true)

    const name = suggestions.find((s) => s.id === 'detail:full_name')!
    const age = suggestions.find((s) => s.id === 'fact:age')!
    let next = applySuggestion(EMPTY_COMMON, scanned, 'doc0', name)
    next = applySuggestion(next.common, next.scheme, 'doc0', age)
    expect(next.common).toEqual({ facts: { age: '46' }, details: { full_name: 'Test Kumar User' } })
    expect(next.scheme.docs.doc0.decided).toEqual({ 'detail:full_name': 'used', 'fact:age': 'used' })

    const sheet = Object.fromEntries(buildAnswerSheet(KIT, next.common, next.scheme).map((row) => [row.key, row.value]))
    expect(sheet).toMatchObject({ full_name: 'Test Kumar User', age: '46', date_of_birth: '', state: '', gender: '' })
  })

  it('puts a land record into the scheme answers, in acres', () => {
    const land = suggestionsFromScan(KIT, KIT.documents[2], read(LAND, 'land_record'), TODAY)
    expect(Object.fromEntries(land.map((s) => [s.id, s.value]))).toMatchObject({ 'answer:survey_number': '214/2', 'answer:land_area_acres': '2.97' })
    const next = applySuggestion(EMPTY_COMMON, EMPTY_SCHEME, 'doc2', land.find((s) => s.id === 'answer:survey_number')!)
    expect(next.scheme.answers).toEqual({ survey_number: '214/2' })
    expect(next.common).toBe(EMPTY_COMMON)
  })

  it('suggests nothing from the wrong document', () => {
    expect(suggestionsFromScan(KIT, KIT.documents[0], read(PAN, 'aadhaar'), TODAY)).toEqual([])
  })

  it('drops a value the scheme list does not have', () => {
    const kit = { ...KIT, profile_fields: [field('state', 'select', ['Gujarat'])] }
    expect(suggestionsFromScan(kit, KIT.documents[0], result, TODAY).map((s) => s.id)).not.toContain('fact:state')
  })

  it('shows the option label and the official label on the answer sheet', () => {
    const kit: ApplyKit = { ...KIT, portal_form: { portal_name: 'Portal', portal_url: 'https://x.gov.in', host: 'x.gov.in', verified_on: '2026-01-01', steps: [], upload_specs: [], fields: [{ official_label: 'Applicant Name', maps_to: 'full_name' }, { official_label: 'Ignored', maps_to: null }] } }
    const rows = buildAnswerSheet(kit, { facts: { gender: 'female', is_bpl: 'yes' }, details: { full_name: 'Test User' } }, { ...EMPTY_SCHEME, skipped: ['is_bpl'] })
    expect(rows.find((r) => r.key === 'full_name')).toMatchObject({ officialLabel: 'Applicant Name', value: 'Test User' })
    expect(rows.find((r) => r.key === 'gender')!.value).toBe('FEMALE')
    expect(rows.find((r) => r.key === 'is_bpl')!.value).toBe('')
  })
})

describe('masking', () => {
  it('stores no full ID, no text and no field of a checked document', () => {
    for (const [text, type] of [[AADHAAR, 'aadhaar'], [PASSBOOK, 'bank_passbook'], [PAN, 'pan_card']] as const) {
      const stored = JSON.stringify(toDocState(read(text, type)))
      expect(stored).not.toMatch(/\d{8,}/)
      expect(stored).not.toMatch(/\d{4}\s\d{4}\s\d{4}/)
      expect(stored).not.toContain('ABCPU1234F')
      expect(stored).not.toContain('Sample Road')
      expect(stored).not.toContain('extractedText')
    }
    const aadhaar = toDocState(read(AADHAAR, 'aadhaar'))
    expect(aadhaar.scan!.maskedIds.aadhaar).toContain(NUMBER.slice(-4))
    expect(aadhaar.seen).toEqual({ name: 'Test Kumar User', date_of_birth: '12/04/1979', state: 'Maharashtra' })
  })

  it('keeps nothing to compare from a wrong document', () => {
    expect(toDocState(read(PAN, 'aadhaar')).seen).toBeUndefined()
  })

  it('masks ID-like numbers in typed answers and leaves the rest', () => {
    expect(maskIdNumbers(`my number is ${SPACED}`)).toBe(`my number is XXXX${NUMBER.slice(-4)}`)
    expect(maskIdNumbers(NUMBER)).toBe(`XXXX${NUMBER.slice(-4)}`)
    expect(maskIdNumbers('ABCPU1234F')).toBe('XXXXXX234F')
    expect(maskIdNumbers('account 20394857612')).toBe('account XXXX7612')
    for (const fine of ['214/2', '12/04/1979', '12-04-1979', '2026-03-14', '411028', '250000', 'SBIN0001234', 'Sample College, Pune', '2.5']) expect(maskIdNumbers(fine)).toBe(fine)
  })
})

describe('readiness request', () => {
  const common = { facts: { state: 'Maharashtra', age: '46', gender: 'female', is_bpl: 'yes', education_level: 'undergraduate', annual_income: '90000', category: 'SC' }, details: { full_name: 'Test User' } }
  const scheme: SchemeState = {
    ...EMPTY_SCHEME,
    docs: { doc0: toDocState(read(AADHAAR, 'aadhaar')), doc3: { status: 'have', score: 100, decided: {} }, doc4: { status: 'missing', score: 0, decided: {} } },
    answers: { survey_number: '214/2', land_area_acres: ' ' },
    confirmations: { decl0: true },
  }

  it('carries only the needs of the scheme, typed as the server expects', () => {
    const body = toReadinessRequest(KIT, common, scheme, 'hi')
    expect(body.profile).toEqual({ state: 'Maharashtra', age: 46, gender: 'female', is_bpl: true, education_level: 'undergraduate' })
    expect(body.documents).toEqual({ doc0: 100, doc1: 0, doc2: 0, doc3: 100, doc4: 0 })
    expect(body.answered).toEqual(['survey_number'])
    expect(body.confirmations).toEqual({ decl0: true })
    expect(Object.keys(body).sort()).toEqual(['answered', 'confirmations', 'documents', 'language', 'profile'])
    const sent = JSON.stringify(body)
    for (const secret of ['Test', '214/2', '90000', 'SC', '1979', NUMBER.slice(-4)]) expect(sent).not.toContain(secret)
  })

  it('leaves out what the user declined and values the lists do not have', () => {
    const body = toReadinessRequest(KIT, { ...common, facts: { ...common.facts, gender: 'unknown', age: 'old' } }, { ...scheme, skipped: ['state', 'survey_number'] }, 'en')
    expect(body.profile).toEqual({ is_bpl: true, education_level: 'undergraduate' })
    expect(body.answered).toEqual([])
  })

  it('treats unknown and uncheckable document types as a tick', () => {
    expect(KIT.documents.map(isScannable)).toEqual([true, true, true, false, false])
  })
})

describe('search profile', () => {
  it('keeps the eligibility facts and drops everything else', () => {
    expect(factsFromSearchProfile({
      state: 'Maharashtra', age: 34, gender: 'Female', income_annual_inr: 120000, categories: ['OBC'], is_widow: false, is_bpl: true,
      occupation_group: 'farmer', occupation: 'grows cotton', name: 'Test User', query: 'I am a farmer',
    })).toEqual({ state: 'Maharashtra', age: '34', gender: 'female', annual_income: '120000', category: 'OBC', is_widow: 'no', is_bpl: 'yes', occupation_group: 'farmer' })
    expect(factsFromSearchProfile(null)).toEqual({})
  })
})

describe('consistency', () => {
  const docs = (seen: Record<string, { name?: string; date_of_birth?: string; state?: string }>): SchemeState => ({
    ...EMPTY_SCHEME,
    docs: Object.fromEntries(Object.entries(seen).map(([key, s]) => [key, { status: 'scanned' as const, score: 90, decided: {}, seen: s }])),
  })

  it('finds no difference between matching documents', () => {
    const report = checkConsistency(KIT, { facts: { state: 'Maharashtra' }, details: {} }, docs({
      doc0: { name: 'Test Kumar User', date_of_birth: '12/04/1979', state: 'Maharashtra' }, doc1: { name: 'TEST KUMAR USER', date_of_birth: '12/04/1979' },
    }))
    expect(report).toEqual({ compared: { names: 2, dates: 2, states: 1 }, issues: [] })
  })

  it('reports a different name, date of birth and state', () => {
    const report = checkConsistency(KIT, { facts: { state: 'Gujarat' }, details: {} }, docs({
      doc0: { name: 'Test Kumar User', date_of_birth: '12/04/1979', state: 'Maharashtra' },
      doc1: { name: 'Test User', date_of_birth: '13/04/1979' },
      doc2: { name: 'Other Person' },
    }))
    expect(report.issues).toEqual([
      { code: 'name_variation', docKeys: ['doc0', 'doc1'] }, { code: 'name_mismatch', docKeys: ['doc0', 'doc2'] },
      { code: 'dob_mismatch', docKeys: ['doc0', 'doc1'] }, { code: 'state_mismatch', docKeys: ['doc0'] },
    ])
  })
})
