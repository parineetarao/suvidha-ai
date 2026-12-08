// Synthetic documents only.
import { describe, expect, it } from 'vitest'
import { analyzeText, correctField, recheckName } from '@/lib/document-readiness/analyze-text'
import { buildDemoResult, DEMO_SCENARIOS, isDemoUrl } from '@/lib/document-readiness/demo-data'
import { mapFieldsToProfile } from '@/lib/document-readiness/profile-fields'
import { bandFor, computeReadinessScore, SCORE_CAPS, SCORE_WEIGHTS } from '@/lib/document-readiness/readiness-score'
import { toStoredResult } from '@/lib/document-readiness/storage'
import type { DocumentType, FieldKey } from '@/lib/document-readiness/types'
import { verhoeffCheckDigit } from '@/lib/document-readiness/validators'
import { toVerifyPayload } from '@/lib/documents'

const NUMBER = `23456789012${verhoeffCheckDigit('23456789012')}`
const AADHAAR = `Government of India
Test Kumar User
DOB: 12/04/1979
Male
${NUMBER.replace(/(\d{4})(?=\d)/g, '$1 ')}
Unique Identification Authority of India
Address: 1 Sample Road, Pune, Maharashtra - 411028`
const PAN = 'INCOME TAX DEPARTMENT\nPermanent Account Number Card\nABCPU1234F\nName\nTEST KUMAR USER'
const PASSBOOK =
  'State Bank of India\nSavings Bank Passbook\nBranch: Hadapsar\nAccount Holder Name: Test K User\nAccount Number: 20394857612\nIFSC: SBIN0001234'
const LAND = '7/12 उतारा\nगाव नमुना सात\nगट क्रमांक : 214/2\nक्षेत्र : 1.20 हेक्टर\nभोगवटादाराचे नाव : टेस्ट पाटील'
const CASTE =
  'CASTE CERTIFICATE\nThis is to certify that Test User belongs to the Mahar caste, recognised as a Scheduled Caste\nSub Divisional Officer'
const DISABILITY = 'Disability Certificate\nName: Test User\nPercentage of disability: 45%\nMedical Board'

const read = (text: string, documentType: DocumentType, name?: string) => analyzeText({ text, documentType, ocrConfidence: 90, profile: { name } })
const income = (daysOld: number) => {
  const d = new Date(Date.now() - daysOld * 864e5)
  const date = [d.getDate(), d.getMonth() + 1, d.getFullYear()].map((n) => String(n).padStart(2, '0')).join('/')
  return `INCOME CERTIFICATE\nName: Test Kumar User\nAnnual Income: Rs. 1,18,000/-\nTehsildar\nDate of Issue: ${date}`
}

describe('analyzeText', () => {
  it('passes a good Aadhaar', () => {
    const r = read(AADHAAR, 'aadhaar', 'Test Kumar User')
    expect(r).toMatchObject({ status: 'ready', level: 'valid', typeMatch: 'match', band: 'ready', score: 100, issues: [] })
    expect(r.checks.every((c) => c.passed)).toBe(true)
    expect(r.fields).toMatchObject({
      full_name: { value: 'Test Kumar User', source: 'aadhaar' },
      date_of_birth: { value: '12/04/1979' },
      state: { value: 'Maharashtra' },
      pincode: { value: '411028' },
    })
  })

  it('names the wrong document and caps its score', () => {
    const r = read(PAN, 'aadhaar')
    expect(r).toMatchObject({
      detectedType: 'pan_card', typeMatch: 'mismatch', status: 'warning', issues: [{ code: 'docTypeMismatch', severity: 'critical' }],
    })
    expect(r.score).toBeLessThanOrEqual(SCORE_CAPS.wrongDocument)
  })

  it('never contains a full ID number', () => {
    for (const r of [read(AADHAAR, 'aadhaar'), read(PAN, 'pan_card'), read(PASSBOOK, 'bank_passbook')]) {
      const json = JSON.stringify(r).replace(/\s/g, '')
      for (const secret of [NUMBER, 'ABCPU1234F', '20394857612']) expect(json).not.toContain(secret)
    }
  })

  it('warns about an old income certificate without failing it', () => {
    expect(read(income(30), 'income_certificate').issues).toEqual([])
    const old = read(income(400), 'income_certificate')
    expect(old.issues).toEqual([{ code: 'certificateOutdated', severity: 'warning' }])
    expect(old.band).not.toBe('fix')
  })

  it('says when nothing was readable', () => {
    expect(read('.. .', 'aadhaar')).toMatchObject({ status: 'unclear', band: 'fix', issues: [{ code: 'textTooShort' }] })
  })

  it('rechecks after the user corrects a name or field', () => {
    const wrong = read(AADHAAR, 'aadhaar', 'Someone Else')
    expect(wrong.issues.map((i) => i.code)).toEqual(['nameMismatch'])
    const fixed = recheckName(wrong, 'Someone Else', 'Someone Else')
    expect(fixed).toMatchObject({ status: 'ready', fields: { full_name: { value: 'Someone Else', confidence: 1 } } })
    expect(fixed.score).toBeGreaterThan(wrong.score)
    expect(correctField(wrong, 'pincode', '411001').fields.pincode).toMatchObject({ value: '411001', confidence: 1 })
    expect(correctField(wrong, 'pincode', '').fields.pincode).toBeUndefined()
  })
})

describe('fields of other documents', () => {
  const CASES: [DocumentType, string, Partial<Record<FieldKey, string>>][] = [
    ['bank_passbook', PASSBOOK, { account_holder_name: 'Test K User', ifsc: 'SBIN0001234', bank_name: 'State Bank of India', branch: 'Hadapsar' }],
    ['income_certificate', income(30), { annual_income: '118000', issuing_authority: 'Tehsildar' }],
    ['land_record', LAND, { survey_number: '214/2', land_area: '1.20 hectare', land_owner_name: 'टेस्ट पाटील' }],
    ['caste_certificate', CASTE, { category: 'SC', issuing_authority: 'Sub Divisional Officer' }],
    ['disability_certificate', DISABILITY, { disability_percentage: '45' }],
  ]
  it.each(CASES)('%s', (type, text, expected) => {
    const { fields } = read(text, type)
    const found = Object.fromEntries(Object.keys(expected).map((key) => [key, fields[key as FieldKey]?.value]))
    expect(found).toEqual(expected)
  })
})

describe('mapFieldsToProfile', () => {
  it('combines documents and prefers identity documents for the name', () => {
    const results = [read(PASSBOOK, 'bank_passbook'), read(LAND, 'land_record'), read(income(30), 'income_certificate'), read(AADHAAR, 'aadhaar')]
    const p = mapFieldsToProfile(results, new Date(2026, 3, 11)) // the day before the 47th birthday
    expect(Object.fromEntries(Object.entries(p).map(([k, f]) => [k, f.value]))).toMatchObject({
      fullName: 'Test Kumar User', age: '46', dateOfBirth: '12/04/1979', gender: 'male', state: 'Maharashtra', pincode: '411028', income: '118000',
      accountHolderName: 'Test K User', bankName: 'State Bank of India', ifscCode: 'SBIN0001234', surveyNumber: '214/2', landArea: '2.97',
      landOwnerName: 'टेस्ट पाटील',
    })
    expect(p.fullName?.source).toBe('aadhaar')
    expect(JSON.stringify(p)).not.toMatch(new RegExp(`${NUMBER}|20394857612`))
  })

  it('maps caste and disability details', () => {
    const p = mapFieldsToProfile([read(CASTE, 'caste_certificate'), read(DISABILITY, 'disability_certificate')])
    expect([p.category?.value, p.disabilityPercentage?.value]).toEqual(['SC', '45'])
  })

  it('keeps a Devanagari name as printed', () => {
    expect(mapFieldsToProfile([read(LAND, 'land_record')]).fullName?.value).toBe('टेस्ट पाटील')
  })

  it('ignores wrong documents, demo samples and empty input', () => {
    expect(mapFieldsToProfile([read(PAN, 'aadhaar')])).toEqual({})
    expect(mapFieldsToProfile([{ ...read(AADHAAR, 'aadhaar'), isDemo: true }])).toEqual({})
    expect(mapFieldsToProfile([])).toEqual({})
  })
})

describe('score', () => {
  it('has weights that add up to 100', () => {
    expect(Object.values(SCORE_WEIGHTS).reduce((a: number, b) => a + b, 0)).toBe(100)
  })

  it('has bands', () => {
    expect([80, 79, 55, 54].map(bandFor)).toEqual(['ready', 'review', 'review', 'fix'])
  })

  it('counts a missing required document as zero', () => {
    const result = read(AADHAAR, 'aadhaar')
    expect(computeReadinessScore([{ required: true, result }, { required: true }])).toMatchObject({
      score: 50, documentsRequired: 2, documentsChecked: 1, documentsReady: 1,
    })
    expect(computeReadinessScore([{ required: true, result }, { required: false }]).score).toBe(100)
  })

  it('never calls an application ready while a document is missing or flagged', () => {
    const good = { required: true, result: read(AADHAAR, 'aadhaar', 'Test Kumar User') }
    const flagged = { required: true, result: read(AADHAAR, 'aadhaar', 'Someone Else') }
    expect(computeReadinessScore([good]).band).toBe('ready')
    expect(computeReadinessScore([flagged])).toMatchObject({ band: 'review', documentsNeedingAttention: 1 })
    const oneMissing = computeReadinessScore([good, good, good, good, good, { required: true }])
    expect(oneMissing).toMatchObject({ score: 83, band: 'review' })
  })

  it('loses points for photo problems', () => {
    expect(analyzeText({ text: AADHAAR, documentType: 'aadhaar', quality: ['glare', 'possibly_blurry'] }).score).toBeLessThan(100)
  })
})

describe('what leaves memory', () => {
  const r = read(AADHAAR, 'aadhaar', 'Test Kumar User')

  it('stores masked ids and scores, no names or fields', () => {
    const stored = toStoredResult(r, 90)
    expect(stored.maskedIds).toEqual({ aadhaar: `XXXX XXXX ${NUMBER.slice(-4)}` })
    expect(JSON.stringify(stored)).not.toMatch(/Test|User|1979|411028/)
  })

  it('sends checks and the last four characters', () => {
    expect(toVerifyPayload(r)).toEqual({
      doc_type: 'aadhaar',
      checks: { readable: true, type: true, format: true, checksum: true, name: true },
      format_valid: true,
      checksum_valid: true,
      masked_id: `••••${NUMBER.slice(-4)}`,
    })
    expect(toVerifyPayload(read(PAN, 'pan_card'))).toMatchObject({ format_valid: true, checksum_valid: null, masked_id: '••••234F' })
    expect(toVerifyPayload(read(income(30), 'income_certificate'))).toMatchObject({ format_valid: null, checksum_valid: null, masked_id: null })
  })

  it('claims nothing for a wrong document', () => {
    expect(toVerifyPayload(read(PAN, 'aadhaar'))).toEqual({
      doc_type: 'aadhaar', checks: { readable: true, type: false }, format_valid: null, checksum_valid: null, masked_id: null,
    })
  })
})

describe('demo samples', () => {
  it('are always labelled', () => {
    for (const s of DEMO_SCENARIOS) expect(buildDemoResult(s).isDemo).toBe(true)
  })

  it('behave as their names say', () => {
    const run = (id: string) => buildDemoResult(DEMO_SCENARIOS.find((s) => s.id === id)!, 'Test User Patil')
    const codes = (id: string) => run(id).issues.map((i) => i.code)
    expect(run('aadhaarReady')).toMatchObject({ status: 'ready', level: 'valid' })
    expect(run('wrongDocument').detectedType).toBe('pan_card')
    expect(run('blurryUnclear').status).toBe('unclear')
    expect(codes('bankMissingIfsc')).toContain('ifscNotFound')
    expect(codes('incomeOutdated')).toEqual(['certificateOutdated'])
    expect(codes('landNameMismatch')).toContain('ownerNameInitials')
  })

  it('need ?demo=1', () => {
    expect(['', '?demo=0', '?demo', '?demo=1'].map(isDemoUrl)).toEqual([false, false, false, true])
  })
})
